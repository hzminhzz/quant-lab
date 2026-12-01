"""Real local lifecycle over isolated Git, SQLite and runtime fixtures; no market I/O."""
from __future__ import annotations

import json
import shutil
import sqlite3
import subprocess
import sys
import sysconfig
from pathlib import Path

import pytest

from warden.lease import MutationBusy, mutation_lease
from warden.registry import SCHEMA_VERSION, ResearchRegistry
from warden_ops.appliance import Appliance
from warden_ops.control_contracts import digest
from warden_ops.integrity import generate_manifest
from warden_ops.release import build_candidate

REPO = Path(__file__).resolve().parents[1]


def fixture_python(environment):
    subprocess.run([sys.executable, "-m", "venv", "--without-pip",
                    str(environment)], check=True)
    site = environment / "lib" / f"python{sys.version_info.major}.{sys.version_info.minor}" / "site-packages"
    (site / "fixture-dependencies.pth").write_text(sysconfig.get_path("purelib") + "\n")
    # Nested venvs do not process the parent venv's editable-install .pth.
    # Install the fixture package bytes explicitly for isolated import preflight.
    for name in ("warden", "warden_ops", "warden_evidence"):
        shutil.copytree(REPO / "src" / name, site / name,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return environment / "bin/python"


@pytest.fixture
def installed(tmp_path, request):
    source, canonical, home = (tmp_path / name for name in ("source", "canonical", "appliance"))
    source.mkdir()
    for name in ("src", "scripts"):
        shutil.copytree(REPO / name, source / name,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for name in ("uv.lock", "AGENTS.md", ".gitignore"):
        shutil.copy2(REPO / name, source / name)
    (source / "pyproject.toml").write_text('[project]\nname="appliance-fixture"\nversion="0.0.0"\n')
    (source / "tests").mkdir()
    (source / "adapters").mkdir()
    (source / "adapters/fixture.txt").write_text("required test asset")
    (source / "tests/conftest.py").write_text("# Explicit synthetic fixture context.\n")
    (source / "tests/test_smoke.py").write_text("def test_fixture():\n    assert 2 + 2 == 4\n")
    # The tiny lifecycle fixture exercises the gate's exact witness routing, not
    # the real scientific performance test (which runs in the full project gate).
    (source / "tests/test_ticket07_engine_cutover.py").write_text(
        "from pathlib import Path\nimport os,sqlite3\n\n"
        "def test_falsifier_2_stage1_100_assets_20k_bars_sub5s_and_engine_free():\n"
        "    assert Path(\"adapters/fixture.txt\").read_text() == \"required test asset\"\n"
        "    assert os.environ.get(\"WARDEN_NON_INTERACTIVE\") is None\n"
        "    Path(\"registry\").mkdir(exist_ok=True)\n"
        "    with sqlite3.connect(\"registry/registry.db\") as conn:\n"
        "        conn.execute(\"CREATE TABLE synthetic_fixture(id INTEGER)\")\n")
    (source / "tests/test_warden_leakage.py").write_text(
        "def test_content_addressed_feature_cache_hit_speed():\n    assert True\n")
    generate_manifest(source)
    for args in (["init", "-q"], ["add", "."],
                 ["-c", "user.name=Fixture", "-c", "user.email=fixture@example.test",
                  "commit", "-qm", "isolated fixture"]):
        subprocess.run(["git", *args], cwd=source, check=True, capture_output=True)
    db = canonical / "registry/registry.db"
    ResearchRegistry(db)
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE accrued_history(id TEXT PRIMARY KEY, evidence BLOB)")
        conn.execute("INSERT INTO accrued_history VALUES (?,?)", ("original", b"do not rewind"))
        conn.execute("PRAGMA user_version=8")
    for name in ("data/exploratory", "cache", ".workspace/hypotheses"):
        (canonical / name).mkdir(parents=True, exist_ok=True)
    candidate = build_candidate(source, tmp_path / "candidates", ledger_min=SCHEMA_VERSION,
                                ledger_max=SCHEMA_VERSION, allow_unverified_behaviour=True)
    python = Path(sys.executable)
    if getattr(request, "param", False):
        python = fixture_python(tmp_path / "environment")
    appliance = Appliance.install(home=home, source=source, candidate=Path(candidate["path"]),
                                  canonical=canonical, python=python, writer_units=[])
    verification = appliance.verify(candidate["release_id"])
    assert verification["ok"], verification
    return appliance, candidate["release_id"], db


def history(db):
    with sqlite3.connect(db) as conn:
        return conn.execute("SELECT * FROM accrued_history ORDER BY id").fetchall()


def test_verified_migration_and_actual_runtime_preserve_history(installed):
    appliance, release, db = installed
    before = history(db)
    result = appliance.transition(release, request_id="first")
    assert result["state"] == "ACTIVE"
    assert result["release_id"] == release
    assert result["preservation"]["all_existing_tables_unchanged"] is True
    observed = appliance.observe()
    assert observed["healthy"] is True
    assert observed["release_id"] == release
    assert observed["ledger_schema"] == SCHEMA_VERSION
    assert observed["canonical_ledger"] == str(db.resolve())
    assert observed["module_root"] == str(appliance.runtime(release) / "src")
    assert observed["authority_model"] == "trusted-research-appliance"
    assert observed["scientific_authority"] is False
    sandbox = appliance.runtime(release) / "contracts/sandbox"
    assert sandbox.is_symlink()
    # A compiler publication is canonical mutable state, not a release edit.
    artifact = sandbox / "sandbox_fixture.yaml"
    artifact.write_text("contract_id: SANDBOX_FIXTURE\n")
    assert (appliance.canonical / "contracts/sandbox" / artifact.name).read_bytes() == artifact.read_bytes()
    assert appliance.observe()["healthy"] is True
    runtime = appliance.runtime(release)
    # Native builder must write only to the actual canonical output bindings,
    # without loosening raw-input containment or accepting nested symlinks.
    (appliance.canonical / "contracts/sandbox/escape").symlink_to(appliance.home)
    output_check = subprocess.run(
        [str(appliance._python(release)), "-B", "-c", """
from pathlib import Path, PurePosixPath
from warden_evidence.dataset_builder.containment import (
    assert_directory_contained, contained_join, SourceContainmentError,
)
import sys
canonical = Path(sys.argv[1])
for name in ("data/exploratory/sandbox", "contracts/sandbox/datasets"):
    rel = PurePosixPath(name)
    assert assert_directory_contained(Path.cwd(), rel, role="output") == canonical / rel
for fn, name in ((assert_directory_contained, "contracts/sandbox/escape"),
                 (contained_join, "data/exploratory/sandbox"),
                 (assert_directory_contained, "contracts/sandbox/holdout")):
    try:
        fn(Path.cwd(), PurePosixPath(name), role="fixture")
    except SourceContainmentError:
        pass
    else:
        raise AssertionError("unsafe path accepted: " + name)
""", str(appliance.canonical)], cwd=runtime, env=appliance._env(runtime),
        capture_output=True, text=True, check=False, timeout=60)
    assert output_check.returncode == 0, output_check.stderr
    assert history(db) == before
    assert appliance.transition(release, request_id="first") == result
    assert [e["kind"] for e in appliance.history()].count("transition-intent") == 1
    assert not (appliance.runtime(release) / "data/holdout").exists()
    proc = subprocess.run([str(appliance.home / "warden"), "control", "--request",
                           '{"schema_version":1,"operation":"observe"}'],
                          cwd=appliance.home, capture_output=True, text=True, check=False, timeout=60)
    assert proc.returncode == 0, proc.stderr
    view = json.loads(proc.stdout)["value"]
    assert view["runtime"]["release_id"] == release
    assert view["runtime"]["canonical_ledger"] == str(db.resolve())
    assert view["authority"]["scientific_authority"] is False
    assert view["checkout"]["root"] == str(appliance.home)
    again = subprocess.run([str(appliance.home / "warden"), "control", "--request",
                            json.dumps({"schema_version": 1, "operation": "observe", "since": view["snapshot_id"]})],
                           cwd=appliance.home, capture_output=True, text=True, check=False, timeout=60)
    assert again.returncode == 0, again.stderr
    assert json.loads(again.stdout)["value"]["unchanged"] is True
    assert history(db) == before


def test_launcher_observation_does_not_write_runtime_audit_or_scientific_state(installed):
    appliance, release, db = installed
    appliance.transition(release, request_id="first")
    before = history(db)
    runtime = appliance.runtime(release)
    proc = subprocess.run([str(appliance.home / "warden"), "control", "--json"],
                          cwd=appliance.home, capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    value = json.loads(proc.stdout)["value"]
    assert value["runtime"]["healthy"]
    assert value["checkout"]["root"] == str(appliance.home)
    assert value["scientific_writes"] == value["evaluator_calls"] == 0
    assert not value["sealed_access"]
    assert len(proc.stdout.encode()) <= 12288
    assert not (runtime / ".workspace/audit/toolcalls.jsonl").exists()
    assert history(db) == before


def test_fast_observation_refuses_source_receipt_binding_and_schema_drift(installed):
    appliance, release, db = installed
    appliance.transition(release, request_id="first")
    root = appliance.runtime(release)

    def observe():
        out = subprocess.check_output([str(appliance.home / "warden"), "appliance", "observe"],
                                      text=True, timeout=60)
        return json.loads(out)

    assert observe()["healthy"]
    path = root / "src/warden_ops/control.py"
    old = path.read_bytes()
    path.chmod(0o644)
    path.write_bytes(old + b"\n# fixture drift\n")
    assert not observe()["healthy"]
    path.write_bytes(old)
    path.chmod(0o444)
    receipt = appliance._last("verified", release)
    artifact = Path(receipt["evidence_directory"]) / "witness.xml"
    original = artifact.read_bytes()
    artifact.write_bytes(original + b"\n")
    assert not observe()["healthy"]
    artifact.write_bytes(original)
    link = root / "cache"
    target = link.readlink()
    link.unlink()
    link.symlink_to(root.parent, target_is_directory=True)
    assert not observe()["healthy"]
    link.unlink()
    link.symlink_to(target, target_is_directory=True)
    with sqlite3.connect(db) as conn:
        conn.execute(f"PRAGMA user_version={SCHEMA_VERSION + 1}")
    assert not observe()["healthy"]
    with sqlite3.connect(db) as conn:
        conn.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
    assert observe()["healthy"]
    appliance.halt("fixture halt")
    assert observe()["status"] == "HALTED"


@pytest.mark.parametrize("installed", [True], indirect=True)
def test_active_runtime_refuses_dependency_drift(installed):
    appliance, release, db = installed
    appliance.transition(release, request_id="first")
    assert appliance.observe()["healthy"] is True
    before = history(db)
    site = Path(subprocess.check_output(
        [str(appliance.python), "-c", "import sysconfig; print(sysconfig.get_path('purelib'))"],
        text=True).strip())
    module = site / "warden_evidence/__init__.py"
    original = module.read_bytes()
    module.write_bytes(original + b"\n# same-version fixture drift\n")
    assert appliance.observe()["healthy"] is False
    module.write_bytes(original)
    assert appliance.observe()["healthy"] is True
    metadata = site / "unexpected_fixture-1.0.dist-info"
    metadata.mkdir()
    (metadata / "METADATA").write_text("Name: unexpected-fixture\nVersion: 1.0\n")
    assert appliance.observe()["healthy"] is False
    with pytest.raises(ValueError, match="not healthy"):
        appliance.run(["status", "--json"])
    assert history(db) == before


def test_each_release_keeps_its_verified_environment_for_recovery(installed):
    appliance, original, db = installed
    appliance.transition(original, request_id="original")
    original_python = appliance.observe()["python"]
    source = appliance.home.parent / "source"
    (source / "README.md").write_text("Second isolated fixture release\n")
    subprocess.run(["git", "add", "README.md"], cwd=source, check=True)
    subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.test",
                    "commit", "-qm", "fixture second release"], cwd=source, check=True)
    candidate = build_candidate(source, appliance.home.parent / "candidates",
                                ledger_min=SCHEMA_VERSION, ledger_max=SCHEMA_VERSION, allow_unverified_behaviour=True)
    python = fixture_python(appliance.home.parent / "next-environment")
    Appliance.install(home=appliance.home, source=source, candidate=Path(candidate["path"]),
                      canonical=appliance.canonical, python=python, writer_units=[])
    next_release = candidate["release_id"]
    assert appliance.verify(next_release)["ok"]
    appliance.transition(next_release, request_id="next")
    assert appliance.observe()["python"] == str(python)
    launched = subprocess.check_output([str(appliance.home / "warden"), "appliance", "observe"], text=True)
    assert json.loads(launched)["python"] == str(python)
    before = history(db)
    appliance.transition(original, request_id="compatible-recovery")
    assert appliance.observe()["python"] == original_python
    assert history(db) == before


def test_verification_cannot_be_reused_after_runtime_bytes_change(installed):
    appliance, release, db = installed
    target = appliance.runtime(release) / "src/warden_ops/control.py"
    target.chmod(0o644)
    target.write_text(target.read_text() + "\n# drift\n")
    before = history(db)
    with pytest.raises(ValueError, match="inventory|bytes|integrity"):
        appliance.transition(release, request_id="changed")
    assert history(db) == before
    with sqlite3.connect(db) as conn:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == 8


def test_canonical_lease_blocks_transition_before_any_effect(installed):
    appliance, release, db = installed
    with mutation_lease(db), pytest.raises(MutationBusy):
        appliance.transition(release, request_id="busy")
    assert not any(e["kind"] == "transition-intent" for e in appliance.history())
    with mutation_lease(appliance.home / "operations.db"), pytest.raises(MutationBusy):
        appliance.verify(release)
    assert history(db) == [("original", b"do not rewind")]


def test_active_job_reservation_blocks_runtime_transition(installed):
    from warden_ops.jobs import JobQueue, ResourceLimits

    appliance, release, db = installed
    appliance.transition(release, request_id="initial")
    queue = JobQueue(ResearchRegistry(db))
    queue.submit("fixture-job", {"fixture": True}, objective="bounded fixture",
                 resources=ResourceLimits(cpu=1, memory_mb=128, io_mb=1, wall_seconds=10))
    claim = queue.claim("fixture-job")
    assert claim["claimed"]
    with pytest.raises(MutationBusy, match="operational jobs"):
        appliance.transition(release, request_id="job-busy")
    assert queue.status("fixture-job")["resources_held"]
    queue.confirm_stopped("fixture-job", claim["fence"], receipt={}, process_exited=True)
    assert appliance.transition(release, request_id="job-drained")["state"] == "ACTIVE"


def test_recovery_observes_committed_migration_without_rewinding(installed, monkeypatch):
    appliance, release, db = installed
    publish = appliance._publish
    def interrupted(_release):
        raise KeyboardInterrupt("fixture interruption after migration")
    monkeypatch.setattr(appliance, "_publish", interrupted)
    with pytest.raises(KeyboardInterrupt):
        appliance.transition(release, request_id="interrupted")
    with sqlite3.connect(db) as conn:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    monkeypatch.setattr(appliance, "_publish", publish)
    result = appliance.transition(release, request_id="interrupted")
    assert result["state"] == "ACTIVE"
    assert history(db) == [("original", b"do not rewind")]
    assert [e["kind"] for e in appliance.history()].count("transition-intent") == 1
    assert [e["kind"] for e in appliance.history()].count("migration-complete") == 1


def test_halt_and_reactivation_keep_newly_accrued_evidence(installed):
    appliance, release, db = installed
    appliance.transition(release, request_id="first")
    with sqlite3.connect(db) as conn:
        conn.execute("INSERT INTO accrued_history VALUES (?,?)", ("later", b"new evidence"))
    before = history(db)
    assert appliance.halt("fixture recovery exercise")["state"] == "HALTED"
    assert appliance.observe()["healthy"] is False
    source = appliance.home.parent / "source"
    incompatible = build_candidate(source, appliance.home.parent / "candidates",
                                   ledger_min=SCHEMA_VERSION - 1, ledger_max=SCHEMA_VERSION - 1, allow_unverified_behaviour=True)
    Appliance.install(home=appliance.home, source=source, candidate=Path(incompatible["path"]),
                      canonical=appliance.canonical, python=appliance.python, writer_units=[])
    assert appliance.verify(incompatible["release_id"])["ok"]
    with pytest.raises(ValueError, match="incompatible"):
        appliance.transition(incompatible["release_id"], request_id="incompatible-recovery")
    assert appliance.observe()["status"] == "HALTED"
    assert appliance.active_release() == release
    assert history(db) == before
    assert appliance.transition(release, request_id="recovery")["state"] == "ACTIVE"
    assert history(db) == before
    assert not hasattr(appliance, "restore_database")


def test_receipt_is_not_scientific_authority_and_request_conflicts_refuse(installed):
    appliance, release, _db = installed
    appliance.transition(release, request_id="first")
    with pytest.raises(ValueError, match="request.*conflict"):
        appliance.transition("0" * 64, request_id="first")
    with pytest.raises(ValueError, match="maintenance scope"):
        appliance.transition(release, request_id="science", effect="holdout")
    assert not any(e["subject"] == "science" for e in appliance.history())
    # Receipts are append-only even to the local operational API.
    with sqlite3.connect(appliance.home / "operations.db") as conn, pytest.raises(sqlite3.IntegrityError, match="append-only"):
        conn.execute("DELETE FROM lifecycle_events")
    assert json.loads((appliance.home / "config.json").read_text())["writer_units"] == []


def test_verification_ignores_inherited_test_selection(installed, monkeypatch):
    appliance, release, _db = installed
    original = next(e["payload"] for e in reversed(appliance.history()) if e["kind"] == "verified")
    xml = Path(next(arg.removeprefix("--junitxml=") for arg in original["command"] if arg.startswith("--junitxml=")))
    original_bytes = xml.read_bytes()
    monkeypatch.setenv("PYTEST_ADDOPTS", "-k fixture")
    verified = appliance.verify(release)
    assert verified["ok"]
    assert verified["suite"]["tests"] == original["suite"]["tests"] == 3
    assert xml.read_bytes() == original_bytes  # A new verification must retain the old evidence.


def test_verification_timeout_is_durable_and_refuses_activation(installed, monkeypatch):
    appliance, release, _db = installed
    run = subprocess.run

    def timed_out(argv, **kwargs):
        if "-m" in argv and "pytest" in argv and "--collect-only" not in argv:
            raise subprocess.TimeoutExpired(argv, 1)
        return run(argv, **kwargs)

    monkeypatch.setattr(subprocess, "run", timed_out)
    with pytest.raises(subprocess.TimeoutExpired):
        appliance.verify(release)
    events = appliance.history()
    assert events[-1]["kind"] == "verification-incomplete"
    assert events[-1]["payload"]["state"] == "INCOMPLETE"
    with pytest.raises(ValueError, match="verification"):
        appliance.transition(release, request_id="must-not-activate")
    monkeypatch.setattr(subprocess, "run", run)
    assert appliance.verify(release)["ok"]
    assert any(e["kind"] == "verification-incomplete" for e in appliance.history())


def test_lost_verification_acknowledgement_does_not_activate_unpublished_attempt(installed, monkeypatch):
    appliance, release, _db = installed
    append = appliance._append

    def lost(kind, subject, payload):
        append(kind, subject, payload)
        if kind == "verified":
            raise KeyboardInterrupt("lost before current receipt publication")

    monkeypatch.setattr(appliance, "_append", lost)
    with pytest.raises(KeyboardInterrupt):
        appliance.verify(release)
    with pytest.raises(ValueError, match="verification"):
        appliance.transition(release, request_id="lost-verification")
    assert appliance.history()[-1]["kind"] == "verification-incomplete"
    monkeypatch.setattr(appliance, "_append", append)
    assert appliance.verify(release)["ok"]


def test_verification_receipt_has_exact_inventory_and_separate_witness(installed):
    appliance, release, _db = installed
    receipt = appliance._last("verified", release)
    assert receipt["checks"]["collection-inventory"]
    assert receipt["checks"]["stage1-performance-witness"]
    assert receipt["collection_count"] == receipt["suite"]["tests"]
    assert receipt["checks"]["cache-performance-witness"]
    assert receipt["witness"]["tests"] == 2
    assert receipt["witness"]["skipped"] == 0
    assert {"collection.log", "suite.xml", "witness.xml"} <= receipt["artifacts"].keys()


def test_history_summary_is_bounded_and_exact_evidence_remains_available(installed):
    appliance, release, _db = installed
    large = {"state": "FIXTURE", "details": "x" * 50_000}
    appliance._append("fixture-evidence", release, large)
    page = appliance.history_summary(limit=2)
    assert len(json.dumps(page).encode()) <= 12_288
    assert page["total"] == len(appliance.history())
    last = page["events"][-1]
    assert last["kind"] == "fixture-evidence"
    assert last["payload_sha256"] == digest(large)
    assert appliance.history()[-1]["payload"] == large
    first = appliance.history_summary(after=0, limit=1)
    assert first["next_after"] == first["events"][-1]["sequence"]
    second = appliance.history_summary(after=first["next_after"], limit=1)
    assert second["events"][0]["sequence"] > first["events"][0]["sequence"]


def test_verification_owner_death_never_reuses_old_success(installed):
    appliance, release, _db = installed
    root = appliance.runtime(release)
    code = ("import os,signal; from warden_ops.appliance import Appliance;"
            f"a=Appliance({str(appliance.home)!r});"
            "a._verify=lambda *args: os.kill(os.getpid(),signal.SIGKILL);"
            f"a.verify({release!r})")
    proc = subprocess.run([str(appliance.python), "-c", code], cwd=root,
                          env=appliance._env(root, maintenance=True), check=False, timeout=30)
    assert proc.returncode == -9
    with pytest.raises(ValueError, match="verification"):
        appliance.transition(release, request_id="must-refuse-orphan")
    assert appliance.verify(release)["ok"]
    assert any(e["kind"] == "verification-incomplete" for e in appliance.history())


def test_tampered_selection_evidence_blocks_activation(installed):
    appliance, release, _db = installed
    receipt = appliance._last("verified", release)
    artifact = Path(receipt["evidence_directory"]) / "suite-selection-gw0.json"
    artifact.write_text("[]")
    with pytest.raises(ValueError, match="verification"):
        appliance.transition(release, request_id="tampered-selection")


def _linked_timer_systemctl(*, timer, service, definition, link, state,
                            disable_fault=False, reset_fault=False):
    calls = []

    def systemctl(argv, **kwargs):
        assert argv[:2] == ["systemctl", "--user"]
        calls.append(argv[2:])
        action = argv[2]
        if action == "show":
            unit = argv[3]
            loaded = unit == service or link.exists()
            if "--value" in argv:
                return "loaded" if loaded else "not-found"
            values = {"LoadState": "loaded" if loaded else "not-found",
                      "ActiveState": "inactive" if unit == service else state["active"],
                      "MainPID": "0", "UnitFileState": "enabled" if unit == timer and state["enabled"] else "linked",
                      "FragmentPath": str(link) if unit == timer and loaded else ""}
            return "\n".join(f"{key}={value}" for key, value in values.items())
        if action == "disable":
            assert argv[3:] == ["--now", timer]
            state.update(enabled=False, active="failed")
            link.unlink()  # systemd removes a user-linked unit definition as well as enablement.
            if disable_fault:
                raise subprocess.CalledProcessError(5, argv)
            return ""
        if action == "link":
            assert argv[3:] == [str(definition)]
            link.symlink_to(definition)
            state["active"] = "inactive"  # a reloaded, never-started unit is inactive, not failed.
            return ""
        if action == "reset-failed":
            assert argv[3:] == [timer]
            if reset_fault:
                raise subprocess.CalledProcessError(1, argv)
            state["active"] = "inactive"
            return ""
        raise AssertionError(argv)

    return systemctl, calls


@pytest.mark.parametrize("disable_fault,reset_fault", [(False, False), (True, False), (True, True)])
def test_pause_preserves_linked_timer_definition_without_enabling_it(
        installed, monkeypatch, disable_fault, reset_fault):
    import warden_ops.appliance as module

    appliance, _release, db = installed
    timer, service = "fixture-writer.timer", "fixture-writer.service"
    definition = appliance.home.parent / timer
    definition.write_text("[Timer]\nOnActiveSec=1h\n")
    link = appliance.home / timer
    link.symlink_to(definition)
    appliance.config["writer_units"] = [timer, service]
    state = {"enabled": True, "active": "active"}

    systemctl, calls = _linked_timer_systemctl(
        timer=timer, service=service, definition=definition, link=link, state=state,
        disable_fault=disable_fault, reset_fault=reset_fault)

    before = history(db)
    monkeypatch.setattr(module, "_command", systemctl)
    paused = appliance.pause_writers()
    assert paused["quiescent"] is True
    assert paused["restored_unit_links"] == [timer]
    assert paused["after"][timer]["LoadState"] == "loaded"
    assert paused["after"][timer]["ActiveState"] == "inactive"
    assert not state["enabled"]
    assert definition.read_text() == "[Timer]\nOnActiveSec=1h\n"
    assert not any(call[0] in {"start", "enable", "stop"} for call in calls)
    assert history(db) == before


def test_legacy_writer_lock_also_prevents_migration(installed):
    import fcntl

    appliance, release, db = installed
    with (db.parent / "warden-writer.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(MutationBusy):
            appliance.transition(release, request_id="legacy-busy")
    assert not any(e["kind"] == "transition-intent" for e in appliance.history())


def test_process_death_after_migration_is_reconciled_by_observation(installed):
    appliance, release, db = installed
    root = appliance.runtime(release)
    code = ("import os,signal; from warden_ops.appliance import Appliance;"
            f"a=Appliance({str(appliance.home)!r});"
            "a._publish=lambda release: os.kill(os.getpid(),signal.SIGKILL);"
            f"a.transition({release!r},request_id='killed')")
    proc = subprocess.run([str(appliance.python), "-c", code], cwd=root,
                          env=appliance._env(root, maintenance=True), check=False, timeout=30)
    assert proc.returncode == -9
    with sqlite3.connect(db) as conn:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    result = appliance.transition(release, request_id="killed")
    assert result["state"] == "ACTIVE"
    assert history(db) == [("original", b"do not rewind")]
    assert [e["kind"] for e in appliance.history()].count("transition-intent") == 1


def test_failed_runtime_health_halts_without_rewinding_migration(installed, monkeypatch):
    appliance, release, db = installed
    probe = appliance._probe
    monkeypatch.setattr(appliance, "_probe", lambda value: {"release_id": value, "healthy": False})
    with pytest.raises(ValueError, match="health/identity"):
        appliance.transition(release, request_id="failed-health")
    assert appliance.observe()["status"] == "HALTED"
    with pytest.raises(ValueError, match="not healthy"):
        appliance.run(["status", "--json"])
    with sqlite3.connect(db) as conn:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    assert history(db) == [("original", b"do not rewind")]
    monkeypatch.setattr(appliance, "_probe", probe)
    assert appliance.transition(release, request_id="failed-health")["state"] == "ACTIVE"
    assert [e["payload"]["state"] for e in appliance.history() if e["kind"] == "transition-result"] == ["HALTED", "ACTIVE"]


def test_loss_after_success_receipt_reconciles_only_its_own_halt(installed, monkeypatch):
    appliance, release, _db = installed
    append = appliance._append
    def lost(kind, subject, payload):
        append(kind, subject, payload)
        if kind == "transition-result" and payload["state"] == "ACTIVE":
            raise KeyboardInterrupt("lost acknowledgement after durable success")
    monkeypatch.setattr(appliance, "_append", lost)
    with pytest.raises(KeyboardInterrupt):
        appliance.transition(release, request_id="lost-success")
    assert appliance.observe()["status"] == "HALTED"
    monkeypatch.setattr(appliance, "_append", append)
    assert appliance.transition(release, request_id="lost-success")["state"] == "ACTIVE"
    assert appliance.observe()["healthy"]
    appliance.halt("later deliberate halt")
    appliance.transition(release, request_id="lost-success")
    assert appliance.observe()["status"] == "HALTED"
