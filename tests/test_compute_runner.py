"""Regression suite for Colab-first ComputeRunner and native Warden research-context view."""

from __future__ import annotations

import concurrent.futures
import hashlib
import io
import json
import subprocess
import sys
import tarfile
import types
from datetime import UTC, datetime
from pathlib import Path
from unittest import mock

import polars as pl
import pytest

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import compute_runner as cr


def _write_panel(path: Path) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    df = pl.DataFrame(
        {
            "timestamp": [
                datetime(2024, 12, 31, 0, 0, tzinfo=UTC),
                datetime(2025, 1, 2, 0, 0, tzinfo=UTC),
            ],
            "close": [100.0, 200.0],
        }
    )
    df.write_parquet(path)
    return cr._sha256_file(path)


def _make_valid_out_tar(dest_tar: Path, exit_code: int = 0) -> None:
    status_bytes = json.dumps(
        {"exit_code": exit_code, "t_env_s": 0.01, "t_compute_s": 0.05, "hardware": {"cpus": 8, "mem_gib": 50.99}}
    ).encode("utf-8")
    run_log = b"ok\n"
    entries = sorted(
        [
            {"rel_path": "_runner_status.json", "sha256": hashlib.sha256(status_bytes).hexdigest(), "size_bytes": len(status_bytes)},
            {"rel_path": "run.log", "sha256": hashlib.sha256(run_log).hexdigest(), "size_bytes": len(run_log)},
        ],
        key=lambda x: x["rel_path"],
    )
    out_sha = hashlib.sha256(cr._canonical_json(entries).encode("utf-8")).hexdigest()
    mf_bytes = json.dumps({"files": entries, "output_sha256": out_sha}).encode("utf-8")

    with tarfile.open(dest_tar, "w:gz") as tf:
        for name, data in (
            ("_runner_status.json", status_bytes),
            ("run.log", run_log),
            ("output_manifest.json", mf_bytes),
        ):
            ti = tarfile.TarInfo(name)
            ti.size = len(data)
            tf.addfile(ti, io.BytesIO(data))


def test_p0_1_explicit_slice_and_duplicate_id_fencing(tmp_path: Path) -> None:
    pq_path = tmp_path / "data" / "panel.parquet"
    pq_sha = _write_panel(pq_path)

    # Explicit timestamped slice without selector/cutoff must refuse under split="train"
    spec_unfenced = cr.JobSpec(
        job_id="unfenced",
        command=[sys.executable, "-c", "print(1)"],
        code_paths=[],
        dataset_slices=[cr.DatasetSliceSpec(dataset_id="raw", source_path=pq_path)],
        output_dir=str(tmp_path / "out1"),
        split="train",
    )
    with pytest.raises(ValueError, match="UNFENCED_TRAIN_SLICE"):
        cr._resolve_job_context(spec_unfenced, tmp_path, work_dir=tmp_path / "w1", backend="local")

    # Explicit slice with train_cutoff_utc fences strictly below cutoff
    spec_fenced = cr.JobSpec(
        job_id="fenced",
        command=[sys.executable, "-c", "print(1)"],
        code_paths=[],
        dataset_slices=[cr.DatasetSliceSpec(dataset_id="raw", source_path=pq_path)],
        output_dir=str(tmp_path / "out2"),
        split="train",
        train_cutoff_utc="2025-01-01T00:00:00Z",
    )
    slices, _ = cr._resolve_job_context(spec_fenced, tmp_path, work_dir=tmp_path / "w2", backend="colab")
    assert pl.read_parquet(slices[0].source_path).height == 1

    # Duplicate dataset_id shadowing contract_id must fail closed
    fake_snap = types.SimpleNamespace(
        contract_id="SYNTH_4H_V1",
        exploratory_data_path="data/panel.parquet",
        data_snapshot_sha256=pq_sha,
        val_start="2025-01-01T00:00:00Z",
        selection_group_id="SYNTH_GROUP",
        asset_class="crypto_perps",
        frequency="4h",
    )
    spec_dup = cr.JobSpec(
        job_id="dup",
        command=[sys.executable, "-c", "print(1)"],
        code_paths=[],
        contract="SYNTH_4H_V1",
        split="train",
        dataset_slices=[cr.DatasetSliceSpec(dataset_id="SYNTH_4H_V1", source_path=pq_path)],
        output_dir=str(tmp_path / "out3"),
    )
    with (
        mock.patch("warden.snapshot.resolve_market_snapshot", return_value=fake_snap),
        pytest.raises(ValueError, match="DUPLICATE_DATASET_ID"),
    ):
        cr._resolve_job_context(spec_dup, tmp_path, work_dir=tmp_path / "w3", backend="colab")


def test_p0_1_remote_exploratory_forbidden_by_default(tmp_path: Path) -> None:
    pq_path = tmp_path / "data" / "panel.parquet"
    _write_panel(pq_path)
    spec = cr.JobSpec(
        job_id="expl",
        command=[sys.executable, "-c", "print(1)"],
        code_paths=[],
        dataset_slices=[cr.DatasetSliceSpec(dataset_id="raw", source_path=pq_path)],
        output_dir=str(tmp_path / "out"),
        split="exploratory",
    )
    with pytest.raises(ValueError, match="REMOTE_EXPLORATORY_FORBIDDEN"):
        cr._resolve_job_context(spec, tmp_path, backend="colab")


def test_p0_2_tar_symlink_and_path_escape_rejected(tmp_path: Path) -> None:
    outside = tmp_path / "secret.txt"
    outside.write_text("SECRET", encoding="utf-8")
    evil_tar = tmp_path / "evil.tar.gz"
    with tarfile.open(evil_tar, "w:gz") as tf:
        sym = tarfile.TarInfo("leak_link")
        sym.type = tarfile.SYMTYPE
        sym.linkname = str(outside)
        tf.addfile(sym)

    dest = tmp_path / "extract"
    dest.mkdir()
    with pytest.raises(ValueError, match="UNSAFE_TAR_MEMBER_TYPE"):
        cr._safe_extract_tar(evil_tar, dest)
    assert not (dest / "leak_link").exists()


def test_p1_1_and_p1_2_pre_exec_code_hash_and_split_sweep_id(tmp_path: Path) -> None:
    pq_path = tmp_path / "data" / "panel.parquet"
    pq_sha = _write_panel(pq_path)
    script_p = tmp_path / "mutate.py"
    script_p.write_text(
        f"from pathlib import Path\nPath({str(script_p)!r}).write_text('# mutated\\n', encoding='utf-8')\n",
        encoding="utf-8",
    )
    pre_hash = cr._code_and_command_sha256(tmp_path, ["mutate.py"], [sys.executable, str(script_p)])
    spec = cr.JobSpec(
        job_id="toctou",
        command=[sys.executable, str(script_p)],
        code_paths=["mutate.py"],
        dataset_slices=[cr.DatasetSliceSpec(dataset_id="raw", source_path=pq_path)],
        output_dir=str(tmp_path / "out_toctou"),
        train_cutoff_utc="2025-01-01T00:00:00Z",
    )
    res = cr.LocalRunner(repo_root=tmp_path).run(spec)
    assert res.tier1_sweep_receipt is not None
    assert res.tier1_sweep_receipt["code_sha256"] == pre_hash

    # Split collision must not occur
    noop = tmp_path / "noop.py"
    noop.write_text("print('ok')\n", encoding="utf-8")
    fake_snap = types.SimpleNamespace(
        contract_id="SYNTH_4H_V1",
        exploratory_data_path="data/panel.parquet",
        data_snapshot_sha256=pq_sha,
        val_start="2025-01-01T00:00:00Z",
        selection_group_id="SYNTH_GROUP",
        asset_class="crypto_perps",
        frequency="4h",
    )
    out_split = tmp_path / "out_split"
    s_train = cr.JobSpec(
        job_id="same-id", command=[sys.executable, str(noop)], code_paths=["noop.py"],
        contract="SYNTH_4H_V1", split="train", dataset_slices=[], output_dir=str(out_split),
    )
    s_expl = cr.JobSpec(
        job_id="same-id", command=[sys.executable, str(noop)], code_paths=["noop.py"],
        contract="SYNTH_4H_V1", split="exploratory", dataset_slices=[], output_dir=str(out_split),
    )
    with mock.patch("warden.snapshot.resolve_market_snapshot", return_value=fake_snap):
        r_tr = cr.LocalRunner(repo_root=tmp_path).run(s_train)
        r_ex = cr.LocalRunner(repo_root=tmp_path).run(s_expl)
    assert r_tr.tier1_sweep_receipt is not None
    assert r_ex.tier1_sweep_receipt is not None
    assert r_tr.tier1_sweep_receipt["sweep_id"] != r_ex.tier1_sweep_receipt["sweep_id"]


def test_p1_3_idempotent_replay_and_concurrent_lock(tmp_path: Path) -> None:
    pq_path = tmp_path / "data" / "panel.parquet"
    _write_panel(pq_path)
    noop = tmp_path / "noop.py"
    noop.write_text("print('ok')\n", encoding="utf-8")

    calls: list[str] = []

    def fake_cli(self, cfg_path, args, *, timeout_s=120, check=True):
        calls.append(args[0])
        if args[0] == "exec" and "POLL_DONE:" in Path(args[args.index("-f") + 1]).read_text():
            return subprocess.CompletedProcess(args, 0, stdout="POLL_DONE:0\n", stderr="")
        if args[0] == "download":
            _make_valid_out_tar(Path(args[-1]))
        return subprocess.CompletedProcess(args, 0, stdout="", stderr="")

    spec = cr.JobSpec(
        job_id="idem",
        command=[sys.executable, "noop.py"],
        code_paths=["noop.py"],
        dataset_slices=[cr.DatasetSliceSpec(dataset_id="raw", source_path=pq_path)],
        output_dir=str(tmp_path / "out_idem"),
        train_cutoff_utc="2025-01-01T00:00:00Z",
    )
    with mock.patch.object(cr.ColabRunner, "_run_cli", fake_cli):
        r1 = cr.ColabRunner(repo_root=tmp_path).run(spec)
        r2 = cr.ColabRunner(repo_root=tmp_path).run(spec)
    assert r1.reused_cached_result is False
    assert r2.reused_cached_result is True
    assert calls.count("new") == 1

    # Concurrent local dispatch must serialize and produce 1 JSONL line
    out_conc = tmp_path / "out_conc"
    spec_conc = cr.JobSpec(
        job_id="conc",
        command=[sys.executable, str(noop)],
        code_paths=["noop.py"],
        dataset_slices=[cr.DatasetSliceSpec(dataset_id="raw", source_path=pq_path)],
        output_dir=str(out_conc),
        train_cutoff_utc="2025-01-01T00:00:00Z",
    )
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        res_list = list(ex.map(lambda _: cr.LocalRunner(repo_root=tmp_path).run(spec_conc), range(4)))
    assert sum(1 for r in res_list if not r.reused_cached_result) == 1
    assert sum(1 for r in res_list if r.reused_cached_result) == 3
    assert len((out_conc / cr.TIER1_RECEIPT_LOG).read_text().splitlines()) == 1


def test_p0_3_uncertain_alloc_and_teardown_verification(tmp_path: Path) -> None:
    pq_path = tmp_path / "data" / "panel.parquet"
    _write_panel(pq_path)
    noop = tmp_path / "noop.py"
    noop.write_text("print('ok')\n", encoding="utf-8")

    # 1. Timeout on `new` still triggers `stop` in finally
    calls1: list[str] = []

    def cli_timeout_new(self, cfg_path, args, *, timeout_s=120, check=True):
        calls1.append(args[0])
        if args[0] == "new":
            raise subprocess.TimeoutExpired(cmd=args, timeout=180)
        return subprocess.CompletedProcess(args, 0, stdout="", stderr="")

    spec = cr.JobSpec(
        job_id="orphan-guard",
        command=[sys.executable, "noop.py"],
        code_paths=["noop.py"],
        dataset_slices=[cr.DatasetSliceSpec(dataset_id="raw", source_path=pq_path)],
        output_dir=str(tmp_path / "out_orphan"),
        train_cutoff_utc="2025-01-01T00:00:00Z",
    )
    with (
        mock.patch.object(cr.ColabRunner, "_run_cli", cli_timeout_new),
        pytest.raises(subprocess.TimeoutExpired),
    ):
        cr.ColabRunner(repo_root=tmp_path).run(spec)
    assert "stop" in calls1
    state_files = list((tmp_path / "out_orphan").glob("_job_state_*.json"))
    assert len(state_files) == 1
    assert json.loads(state_files[0].read_text())["status"] == "INTERRUPTED"

    # 2. Failed stop raises COLAB_TEARDOWN_UNCERTAIN instead of silent exit_code=0
    def cli_stop_fail(self, cfg_path, args, *, timeout_s=120, check=True):
        if args[0] == "exec" and "POLL_DONE:" in Path(args[args.index("-f") + 1]).read_text():
            return subprocess.CompletedProcess(args, 0, stdout="POLL_DONE:0\n", stderr="")
        if args[0] == "download":
            _make_valid_out_tar(Path(args[-1]))
        if args[0] == "stop":
            return subprocess.CompletedProcess(args, 1, stdout="", stderr="503")
        return subprocess.CompletedProcess(args, 0, stdout="", stderr="")

    spec2 = cr.JobSpec(
        job_id="stop-fail",
        command=[sys.executable, "noop.py"],
        code_paths=["noop.py"],
        dataset_slices=[cr.DatasetSliceSpec(dataset_id="raw", source_path=pq_path)],
        output_dir=str(tmp_path / "out_stop_fail"),
        train_cutoff_utc="2025-01-01T00:00:00Z",
    )
    with (
        mock.patch.object(cr.ColabRunner, "_run_cli", cli_stop_fail),
        pytest.raises(RuntimeError, match="COLAB_TEARDOWN_UNCERTAIN"),
    ):
        cr.ColabRunner(repo_root=tmp_path).run(spec2)


def test_p1_4_pool_exact_match_hw_isolation_and_pip_pin(tmp_path: Path) -> None:
    runner = cr.ColabRunner(repo_root=tmp_path)
    with mock.patch.object(
        cr.ColabRunner,
        "_run_cli",
        return_value=subprocess.CompletedProcess(
            [], 0, stdout="[ql-pool-alpha-cpu-hm-2] m-hm-abc | Hardware: CPU\n[?] m-hm-xyz | Hardware: CPU\n", stderr=""
        ),
    ):
        assert runner._session_exists(tmp_path / "cfg.json", "ql-pool-alpha-cpu-hm") is False
        assert runner._session_exists(tmp_path / "cfg.json", "ql-pool-alpha-cpu-hm-2") is True
        assert runner._session_exists(tmp_path / "cfg.json", "?") is False

    # Remote wrapper enforces exact == version pin via importlib.metadata.version
    wrapper = cr._build_remote_wrapper_script(
        job_id="x",
        command=["python3"],
        pip_packages=["polars==2.0.0"],
        pool_mode=True,
        manifests={},
    )
    assert "importlib.metadata.version" in wrapper

    # Hardware-keyed pool names isolate GPU from CPU-HM
    pq_path = tmp_path / "data" / "panel.parquet"
    _write_panel(pq_path)
    noop = tmp_path / "noop.py"
    noop.write_text("print('ok')\n", encoding="utf-8")

    created_sessions: list[str] = []

    def fake_cli_pool(self, cfg_path, args, *, timeout_s=120, check=True):
        if args[0] == "sessions":
            out = "\n".join(f"{s}  running" for s in created_sessions)
            return subprocess.CompletedProcess(args, 0, stdout=out, stderr="")
        if args[0] == "new":
            created_sessions.append(args[args.index("-s") + 1])
        if args[0] == "exec" and "POLL_DONE:" in Path(args[args.index("-f") + 1]).read_text():
            return subprocess.CompletedProcess(args, 0, stdout="POLL_DONE:0\n", stderr="")
        if args[0] == "download":
            _make_valid_out_tar(Path(args[-1]))
        return subprocess.CompletedProcess(args, 0, stdout="", stderr="")

    s_cpu = cr.JobSpec(
        job_id="p-cpu", command=[sys.executable, "noop.py"], code_paths=["noop.py"],
        dataset_slices=[cr.DatasetSliceSpec(dataset_id="raw", source_path=pq_path)],
        output_dir=str(tmp_path / "out_p1"), session_pool="shared",
        train_cutoff_utc="2025-01-01T00:00:00Z",
    )
    s_gpu = cr.JobSpec(
        job_id="p-gpu", command=[sys.executable, "noop.py"], code_paths=["noop.py"],
        dataset_slices=[cr.DatasetSliceSpec(dataset_id="raw", source_path=pq_path)],
        output_dir=str(tmp_path / "out_p2"), session_pool="shared", gpu="T4",
        train_cutoff_utc="2025-01-01T00:00:00Z",
    )
    with mock.patch.object(cr.ColabRunner, "_run_cli", fake_cli_pool):
        cr.ColabRunner(repo_root=tmp_path).run(s_cpu)
        cr.ColabRunner(repo_root=tmp_path).run(s_gpu)
    assert created_sessions == ["ql-pool-shared-cpu-hm", "ql-pool-shared-gpu-t4"]


def test_p1_5_chunked_upload_and_local_fallback(tmp_path: Path) -> None:
    big = tmp_path / "bundle.bin"
    payload = b"A" * 150000
    big.write_bytes(payload)
    pairs, specs = cr._prepare_upload_parts(big, "/content/job_x.tar.gz", tmp_path, chunk_bytes=65536)
    assert len(pairs) == 3
    assert len(specs) == 1
    assert specs[0][2] == hashlib.sha256(payload).hexdigest()

    # Local fallback on Colab 503 allocation failure
    pq_path = tmp_path / "data" / "panel.parquet"
    _write_panel(pq_path)
    noop = tmp_path / "noop.py"
    noop.write_text("print('fallback ok')\n", encoding="utf-8")
    spec_fb = cr.JobSpec(
        job_id="fb", command=[sys.executable, str(noop)], code_paths=["noop.py"],
        dataset_slices=[cr.DatasetSliceSpec(dataset_id="raw", source_path=pq_path)],
        output_dir=str(tmp_path / "out_fb"),
        train_cutoff_utc="2025-01-01T00:00:00Z",
        fallback_to_local=True,
    )

    def cli_503(self, cfg_path, args, *, timeout_s=120, check=True):
        if args[0] == "new":
            raise subprocess.CalledProcessError(1, args, stderr="503 Service Unavailable")
        return subprocess.CompletedProcess(args, 0, stdout="", stderr="")

    with mock.patch.object(cr.ColabRunner, "_run_cli", cli_503):
        res_fb = cr.ColabRunner(repo_root=tmp_path).run(spec_fb)
    assert res_fb.backend == "local"
    assert res_fb.exit_code == 0
    assert res_fb.fallback_reason == "colab_alloc_failed:CalledProcessError"

    # Transient download failure is retried and succeeds
    dl_attempts = 0

    def cli_transient_dl(self, cfg_path, args, *, timeout_s=120, check=True):
        nonlocal dl_attempts
        if args[0] == "exec" and "POLL_DONE:" in Path(args[args.index("-f") + 1]).read_text():
            return subprocess.CompletedProcess(args, 0, stdout="POLL_DONE:0\n", stderr="")
        if args[0] == "download":
            dl_attempts += 1
            if dl_attempts == 1:
                raise subprocess.CalledProcessError(1, args, stderr="ConnectionResetError(104)")
            _make_valid_out_tar(Path(args[-1]))
        return subprocess.CompletedProcess(args, 0, stdout="", stderr="")

    spec_dl = cr.JobSpec(
        job_id="dl-retry", command=[sys.executable, "noop.py"], code_paths=["noop.py"],
        dataset_slices=[cr.DatasetSliceSpec(dataset_id="raw", source_path=pq_path)],
        output_dir=str(tmp_path / "out_dl_retry"),
        train_cutoff_utc="2025-01-01T00:00:00Z",
    )
    with (
        mock.patch.object(cr.ColabRunner, "_run_cli", cli_transient_dl),
        mock.patch.object(cr.time, "sleep"),
    ):
        res_dl = cr.ColabRunner(repo_root=tmp_path).run(spec_dl)
    assert res_dl.exit_code == 0
    assert dl_attempts == 2


def test_remote_wrapper_and_detached_script_ast_valid() -> None:
    import ast

    for detached in (False, True):
        wrapper_src = cr._build_remote_wrapper_script(
            job_id="ast-check",
            command=["python3", "run.py"],
            pip_packages=["polars==2.0.0"],
            pool_mode=True,
            manifests={},
            detached=detached,
        )
        tree = ast.parse(wrapper_src)
        if detached:
            # Extract the literal string passed to runner_py.write_text(...) and parse it too.
            found_detached = False
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "write_text"
                    and node.args
                    and isinstance(node.args[0], ast.JoinedStr)
                ):
                    parts = [
                        v.value if isinstance(v, ast.Constant) and isinstance(v.value, str) else "0"
                        for v in node.args[0].values
                    ]
                    ast.parse("".join(parts))
                    found_detached = True
            assert found_detached


def test_warden_control_inspect_research_context(tmp_path: Path) -> None:
    from warden.registry import ResearchRegistry
    from warden_ops.control import Control

    db_path = tmp_path / "registry.db"
    reg = ResearchRegistry(db_path)
    reg.record_tier1_sweep(
        selection_group_id="CRYPTO_PERPS_4H",
        contract_id="CRYPTO_PERPS_4H_V1",
        n_cells=12,
        k_eff_tier1=4.5,
        code_sha256="a" * 64,
        dataset_sha256="b" * 64,
        sweep_id="SWP-test123",
    )
    ctrl = Control(tmp_path, registry_path=db_path, caller_root=tmp_path)
    resp = ctrl.handle(
        {"schema_version": 1, "operation": "inspect", "view": "research-context", "limit": 5}
    )
    assert resp["ok"] is True
    assert resp["value"]["view"] == "research-context"
    assert resp["value"]["scientific_writes"] == 0
    assert resp["value"]["sealed_access"] is False
    assert len(resp["value"]["tier1_sweeps"]) == 1
    assert resp["value"]["tier1_sweeps"][0]["sweep_id"] == "SWP-test123"

    # Scoped by hypothesis_id with no candidates must NOT leak unrelated sweeps or local receipts
    co = tmp_path / ".workspace" / "compute_out" / "job1"
    co.mkdir(parents=True)
    (co / "job_receipt_abc.json").write_text(
        json.dumps({"job_id": "j1", "hypothesis_id": "HYP-OTHER", "exit_code": 0}), encoding="utf-8"
    )
    resp_scoped = ctrl.handle(
        {
            "schema_version": 1,
            "operation": "inspect",
            "view": "research-context",
            "hypothesis_id": "HYP-EMPTY",
            "limit": 5,
        }
    )
    assert resp_scoped["ok"] is True
    assert resp_scoped["value"]["tier1_sweeps"] == []
    assert resp_scoped["value"]["tier1_sweeps_scope"] == "contract_linked"
    assert resp_scoped["value"]["local_compute_receipts"] == []


def test_v3_counterexample_1_alternate_clock_and_non_temporal_refusal(tmp_path: Path) -> None:
    # 1a. available_at column fenced strictly < cutoff
    pq_avail = tmp_path / "data" / "avail.parquet"
    pq_avail.parent.mkdir(parents=True, exist_ok=True)
    pl.DataFrame(
        {
            "available_at": [
                datetime(2024, 12, 31, 0, 0, tzinfo=UTC),
                datetime(2025, 1, 2, 0, 0, tzinfo=UTC),
            ],
            "val": [1.0, 2.0],
        }
    ).write_parquet(pq_avail)
    spec_avail = cr.JobSpec(
        job_id="ce1-avail",
        command=[sys.executable, "-c", "print(1)"],
        code_paths=[],
        dataset_slices=[cr.DatasetSliceSpec("avail", pq_avail)],
        output_dir=str(tmp_path / "out_ce1"),
        split="train",
        train_cutoff_utc="2025-01-01T00:00:00Z",
    )
    slices, meta = cr._resolve_job_context(spec_avail, tmp_path, work_dir=tmp_path / "w1", backend="colab")
    assert pl.read_parquet(slices[0].source_path).height == 1
    assert meta["cutoff_source"] == "explicit_train_cutoff_utc"

    # 1b. Non-temporal Parquet refused on Colab under split="train"
    pq_nontemp = tmp_path / "data" / "nontemp.parquet"
    pl.DataFrame({"x": [1.0, 2.0]}).write_parquet(pq_nontemp)
    spec_nt = cr.JobSpec(
        job_id="ce1-nontemp",
        command=[sys.executable, "-c", "print(1)"],
        code_paths=[],
        dataset_slices=[cr.DatasetSliceSpec("nontemp", pq_nontemp)],
        output_dir=str(tmp_path / "out_ce1b"),
        split="train",
        train_cutoff_utc="2025-01-01T00:00:00Z",
    )
    with pytest.raises(ValueError, match="UNFENCED_REMOTE_SLICE"):
        cr._resolve_job_context(spec_nt, tmp_path, work_dir=tmp_path / "w2", backend="colab")


def test_v3_counterexample_2_and_3_manifest_closure_and_fail_closed_cache(tmp_path: Path) -> None:
    pq_path = tmp_path / "data" / "panel.parquet"
    _write_panel(pq_path)
    out_dir = tmp_path / "out_ce23"
    out_dir.mkdir(parents=True)

    # Counterexample 2: receipt without output_manifest.json must fail closed (CORRUPTED_CACHED_RESULT)
    spec = cr.JobSpec(
        job_id="ce2",
        command=[sys.executable, "-c", "print(1)"],
        code_paths=[],
        dataset_slices=[cr.DatasetSliceSpec("raw", pq_path)],
        output_dir=str(out_dir),
        train_cutoff_utc="2025-01-01T00:00:00Z",
    )
    (out_dir / "job_receipt_123456789012345678901234.json").write_text(
        json.dumps({"job_key": "123456789012345678901234" + "0" * 40, "exit_code": 0}),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="CORRUPTED_CACHED_RESULT"):
        cr._try_load_cached_result(spec, out_dir, "123456789012345678901234" + "0" * 40)

    # Counterexample 3: unlisted extra.txt in output dir must fail _verify_output_manifest
    chk_dir = tmp_path / "chk"
    chk_dir.mkdir()
    exp = chk_dir / "expected.txt"
    exp.write_text("hello", encoding="utf-8")
    mf = cr._write_output_manifest(chk_dir)
    assert mf["output_sha256"]
    (chk_dir / "extra.txt").write_text("unlisted", encoding="utf-8")
    with pytest.raises(ValueError, match="unlisted_files"):
        cr._verify_output_manifest(chk_dir, require_present=True, allow_runner_meta=False)

    # LocalRunner emits valid output_manifest.json
    noop = tmp_path / "noop.py"
    noop.write_text("print('local')\n", encoding="utf-8")
    local_out = tmp_path / "local_out"
    spec_local = cr.JobSpec(
        job_id="ce3-local",
        command=[sys.executable, str(noop)],
        code_paths=["noop.py"],
        dataset_slices=[cr.DatasetSliceSpec("raw", pq_path)],
        output_dir=str(local_out),
        train_cutoff_utc="2025-01-01T00:00:00Z",
    )
    res_local = cr.LocalRunner(repo_root=tmp_path).run(spec_local)
    assert res_local.exit_code == 0
    assert (local_out / cr.OUTPUT_MANIFEST_FILENAME).is_file()
    cr._verify_output_manifest(local_out, require_present=True, allow_runner_meta=True)


def test_v3_counterexample_4_failed_sessions_readback_and_batch_propagation(tmp_path: Path) -> None:
    pq_path = tmp_path / "data" / "panel.parquet"
    _write_panel(pq_path)
    noop = tmp_path / "noop.py"
    noop.write_text("print('ok')\n", encoding="utf-8")

    # Failed sessions readback after stop rc=0 must return UNCERTAIN (not VERIFIED)
    def cli_stop_ok_sessions_fail(self, cfg_path, args, *, timeout_s=120, check=True):
        if args[0] == "stop":
            return subprocess.CompletedProcess(args, 0, stdout="stopped", stderr="")
        if args[0] == "sessions":
            return subprocess.CompletedProcess(args, 1, stdout="", stderr="network error")
        return subprocess.CompletedProcess(args, 0, stdout="", stderr="")

    runner = cr.ColabRunner(repo_root=tmp_path)
    with mock.patch.object(cr.ColabRunner, "_run_cli", cli_stop_ok_sessions_fail):
        assert runner._stop_and_verify(tmp_path / "cfg.json", "sess-1") == "UNCERTAIN"

    # run_batch must raise COLAB_BATCH_TEARDOWN_UNCERTAIN if pool teardown is UNCERTAIN
    seen_sessions = False

    def cli_batch_uncertain_stop(self, cfg_path, args, *, timeout_s=120, check=True):
        nonlocal seen_sessions
        if args[0] == "exec" and "POLL_DONE:" in Path(args[args.index("-f") + 1]).read_text():
            return subprocess.CompletedProcess(args, 0, stdout="POLL_DONE:0\n", stderr="")
        if args[0] == "download":
            _make_valid_out_tar(Path(args[-1]))
        if args[0] == "stop":
            return subprocess.CompletedProcess(args, 0, stdout="", stderr="")
        if args[0] == "sessions":
            # First call (pre-pool check) returns empty; final stop-verify returns rc=1
            if not seen_sessions:
                seen_sessions = True
                return subprocess.CompletedProcess(args, 0, stdout="", stderr="")
            return subprocess.CompletedProcess(args, 1, stdout="", stderr="503")
        return subprocess.CompletedProcess(args, 0, stdout="", stderr="")

    spec_b = cr.JobSpec(
        job_id="ce4-batch",
        command=[sys.executable, "noop.py"],
        code_paths=["noop.py"],
        dataset_slices=[cr.DatasetSliceSpec("raw", pq_path)],
        output_dir=str(tmp_path / "out_ce4"),
        session_pool="p4",
        train_cutoff_utc="2025-01-01T00:00:00Z",
    )
    with (
        mock.patch.object(cr.ColabRunner, "_run_cli", cli_batch_uncertain_stop),
        pytest.raises(RuntimeError, match="COLAB_BATCH_TEARDOWN_UNCERTAIN"),
    ):
        cr.run_batch([spec_b], backend="colab", repo_root=tmp_path, stop_pools=True)


def test_v3_counterexample_5_duplicate_tar_member_and_interrupted_guard(tmp_path: Path) -> None:
    dup_tar = tmp_path / "dup.tar.gz"
    with tarfile.open(dup_tar, "w:gz") as tf:
        for content in (b"first", b"second"):
            ti = tarfile.TarInfo("same.txt")
            ti.size = len(content)
            tf.addfile(ti, io.BytesIO(content))

    dest = tmp_path / "extract_dup"
    dest.mkdir()
    with pytest.raises(ValueError, match="DUPLICATE_TAR_MEMBER"):
        cr._safe_extract_tar(dup_tar, dest)

    # Interrupted state blocks blind re-allocation until force_rerun=True
    pq_path = tmp_path / "data" / "panel.parquet"
    _write_panel(pq_path)
    noop = tmp_path / "noop.py"
    noop.write_text("print('ok')\n", encoding="utf-8")
    out_int = tmp_path / "out_int"
    spec_int = cr.JobSpec(
        job_id="int-guard",
        command=[sys.executable, "noop.py"],
        code_paths=["noop.py"],
        dataset_slices=[cr.DatasetSliceSpec("raw", pq_path)],
        output_dir=str(out_int),
        train_cutoff_utc="2025-01-01T00:00:00Z",
    )

    def cli_fail_dl(self, cfg_path, args, *, timeout_s=120, check=True):
        if args[0] == "exec" and "POLL_DONE:" in Path(args[args.index("-f") + 1]).read_text():
            return subprocess.CompletedProcess(args, 0, stdout="POLL_DONE:0\n", stderr="")
        if args[0] == "download":
            raise subprocess.CalledProcessError(1, args, stderr="reset")
        return subprocess.CompletedProcess(args, 0, stdout="", stderr="")

    with (
        mock.patch.object(cr.ColabRunner, "_run_cli", cli_fail_dl),
        mock.patch.object(cr.time, "sleep"),
        pytest.raises(subprocess.CalledProcessError),
    ):
        cr.ColabRunner(repo_root=tmp_path).run(spec_int)

    # Second run without force_rerun=True must refuse before allocating a VM
    with mock.patch.object(cr.ColabRunner, "_run_cli") as m_cli:
        with pytest.raises(ValueError, match="INTERRUPTED_JOB_REQUIRES_RECONCILIATION"):
            cr.ColabRunner(repo_root=tmp_path).run(spec_int)
        m_cli.assert_not_called()
