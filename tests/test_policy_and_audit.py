"""Tool-contract + governance control plane: policy, audit envelope, typed trace replay."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import pytest

from warden.audit import AUDIT_LOG
from warden.cli import _legacy_trace, _replay, build_parser, main
from warden.policy import authorize
from warden.registry import ResearchRegistry
from warden.runner import ExperimentRunner

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def in_cli_repo(cli_repo, monkeypatch):
    monkeypatch.chdir(cli_repo)


def test_authorize_allowlist_deny_and_approval():
    assert authorize("status").allow and not authorize("status").approval_required
    assert authorize("qualify").allow and authorize("qualify").approval_required
    denied = authorize("shell")
    assert not denied.allow and "allowlist" in denied.reason
    assert not authorize(None).allow


def test_every_subcommand_has_json_flag():
    parser = build_parser()
    subparsers = next(action for action in parser._actions
                      if isinstance(action, argparse._SubParsersAction))
    for name, sub in subparsers.choices.items():
        assert "json" in [a.dest for a in sub._actions], f"{name} lost --json"


def test_audit_log_records_one_line_per_invocation(in_cli_repo):
    real = Path(AUDIT_LOG)
    before = len(real.read_text().splitlines()) if real.is_file() else 0
    assert main(["status", "--json"]) == 0
    lines = real.read_text().splitlines()
    assert len(lines) == before + 1, "exactly one audit line per invocation"
    entry = json.loads(lines[-1])
    assert {"cmd", "argv", "allow", "policy", "observed_at", "exit_code", "duration_ms", "result_bytes"} <= set(entry)
    assert entry["cmd"] == "status" and entry["allow"] is True and entry["exit_code"] == 0


def test_audit_failure_does_not_break_the_cli(in_cli_repo, monkeypatch, capsys):
    """A read-only or missing audit dir must not turn a successful command into a failure."""
    def boom(*a, **k):
        raise PermissionError("audit dir read-only")

    monkeypatch.setattr("warden.cli.audit_record", boom)
    assert main(["status", "--json"]) == 0
    assert "audit log unavailable" in capsys.readouterr().err


def test_status_json_envelope_shape(in_cli_repo):
    out = subprocess.run([sys.executable, "-m", "warden.cli", "status", "--json"], capture_output=True, text=True, check=False)
    assert out.returncode == 0
    env = json.loads(out.stdout)
    assert env["ok"] is True and env["source"] == "warden.status" and env["policy"] == "allow"
    assert env["value"]["trials_count"] == 0
    assert env["observed_at"].endswith("+00:00")


def test_unknown_subcommand_denied_before_dispatch(in_cli_repo):
    # argparse rejects unparsed subcommands (exit 2); the policy layer denies anything
    # that parses but is not allowlisted (unit-tested above).
    out = subprocess.run([sys.executable, "-m", "warden.cli", "shell", "--json"], capture_output=True, text=True, check=False)
    assert out.returncode == 2
    assert not authorize("shell").allow


def test_qualify_refused_without_unseal_flag(in_cli_repo):
    out = subprocess.run([sys.executable, "-m", "warden.cli", "qualify", "--run-id", "RUN-ML-001", "--json"], capture_output=True, text=True, check=False)
    assert out.returncode == 2
    assert "human-only gate" in out.stderr
    entry = json.loads(Path(AUDIT_LOG).read_text().splitlines()[-1])
    assert entry["approval_required"] is True and entry["exit_code"] == 2


# --- Phase 4: typed trace ops. SQL text is never executed. -------------------

REFUSED = [
    'sqlite3 registry/registry.db "SELECT writefile(\'/tmp/warden_probe\',\'x\') FROM trials"',
    'sqlite3 registry/registry.db "SELECT load_extension(\'/tmp/evil\')"',
    'sqlite3 registry/registry.db "SELECT * FROM trials"',
    'sqlite3 registry/registry.db "DROP TABLE trials"',
    'sqlite3 registry/registry.db "ATTACH DATABASE \'/tmp/x\' AS y"',
    "touch /tmp/warden_pwn",
]


@pytest.mark.parametrize("cmd", REFUSED)
def test_replay_refuses_non_typed_trace_commands(cmd, tmp_path, capsys):
    probe = Path("/tmp/warden_probe")
    probe.unlink(missing_ok=True)
    entries = _legacy_trace(f"```bash\n{cmd}\n```\n")
    # A scratch ledger: ExperimentRunner(repo_root=ROOT) alone would create and migrate the
    # checkout's registry/registry.db, which no test may touch.
    runner = ExperimentRunner(
        registry=ResearchRegistry(tmp_path / "registry.db"), repo_root=ROOT
    )
    assert _replay(entries, runner) is True
    assert "REFUSED" in capsys.readouterr().err
    assert not probe.exists(), "SELECT writefile() must be unreachable"
    assert not Path("/tmp/warden_pwn").exists()


def test_replay_accepts_legacy_count_query_and_typed_ops(tmp_path):
    runner = ExperimentRunner(
        registry=ResearchRegistry(tmp_path / "registry.db"), repo_root=ROOT
    )
    legacy = _legacy_trace('```bash\nsqlite3 registry/registry.db "SELECT COUNT(*) FROM trials"\n```\n')
    assert legacy[0]["op"] == "registry_count" and legacy[0]["table"] == "trials"
    assert _replay(legacy, runner) is False
    with runner.registry._connect() as conn:
        n_hyp = conn.execute("SELECT COUNT(*) FROM hypotheses").fetchone()[0]
    assert _replay([{"op": "registry_count", "table": "hypotheses", "expect": str(n_hyp)}], runner) is False
    assert _replay([{"op": "bogus", "expect": "x"}], runner) is True
    assert _replay([{"op": "registry_count", "table": "sqlite_master", "expect": "1"}], runner) is True


def test_continue_json_envelope(in_cli_repo, tmp_path):
    head = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    state = {
        "schema": 1, "created_at": "2026-01-01T00:00:00+00:00", "ticket": "T", "notes": "",
        "evidence": [{"source": "git", "kind": "head", "value": head, "observed_at": "2026-01-01T00:00:00+00:00"}],
        "tool_trace": [{"op": "registry_count", "table": "trials", "expect": "0"}],
        "quality_gates": {"worktree_integrity": True},
    }
    checkpoint = tmp_path / "state.json"
    checkpoint.write_text(json.dumps(state))
    out = subprocess.run([sys.executable, "-m", "warden.cli", "continue", str(checkpoint), "--json"],
                         capture_output=True, text=True, check=False)
    assert out.returncode == 0, out.stderr
    env = json.loads(out.stdout)
    assert env["ok"] is True and env["value"]["drift"] is False
    assert env["source"] == "warden.continue.SUCCESS"


def test_untrusted_source_banner_on_register(cli_repo, in_cli_repo, tmp_path, capsys, monkeypatch):
    """Focused unit test: temp registry, temp hypothesis, stubbed integrity check."""
    from tests.conftest import sample_contract
    from warden.registry import ResearchRegistry

    reg = ResearchRegistry(tmp_path / "registry.db")

    class _Runner:
        repo_root = cli_repo

        def __init__(self, registry):
            self.registry = registry

        def resolve_contract(self, contract_id):
            return sample_contract(contract_id)

    monkeypatch.setattr("warden.cli.ExperimentRunner", lambda: _Runner(reg))
    monkeypatch.setattr("warden.cli.check_worktree", lambda *a, **k: True)

    hyp = tmp_path / "HYP-UNTRUSTED.md"
    hyp.write_text(
        "---\nhypothesis_id: HYP-UNTRUSTED-999\ncontract_id: INDICES_1H_V2\ntitle: Untrusted provenance test\n"
        "strategy_family: rules_ts\neconomic_mechanism: Mechanism explaining 20 chars\n"
        "counterparty_or_friction: Friction explaining 20 chars\nexpected_holding_bars: 8\nfalsification_criteria: Criteria explaining 20 chars\n"
        "source_provenance: 'https://quantifiedstrategies.substack.com/p/example'\n---\n"
    )
    code = main(["register-hypothesis", str(hyp)])
    assert code == 0
    assert "UNTRUSTED SOURCE" in capsys.readouterr().err
    with reg._connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM hypotheses").fetchone()[0] == 1


def test_internal_provenance_is_not_flagged():
    from warden.cli import UNTRUSTED_SOURCE

    assert UNTRUSTED_SOURCE.search("https://quantifiedstrategies.substack.com/p/x")
    assert not UNTRUSTED_SOURCE.search("internal_research")


# --- Residual-risk fixes: rotation, byte accounting, parse-failure audit ---------


def test_audit_log_rotates_at_cap(tmp_path, monkeypatch):
    from warden import audit as audit_mod

    monkeypatch.setattr(audit_mod, "AUDIT_MAX_BYTES", 400)
    from warden.policy import authorize as az

    for _ in range(6):
        audit_mod.record(tmp_path, "status", ["status"], az("status"), 0, 1.0, 1)
    log = tmp_path / audit_mod.AUDIT_LOG
    rotated = log.with_suffix(".jsonl.1")
    assert rotated.is_file() and rotated.stat().st_size >= 400
    # rotation happens on the next write after the cap is crossed, so the live file holds
    # at most one line beyond the cap
    assert audit_mod.fingerprint(log)["lines"] <= 2, "active log must restart after rotation"
    assert log.stat().st_size < 2 * 400


def test_audit_fingerprint_detects_loss(tmp_path):
    from warden import audit as audit_mod
    from warden.policy import authorize as az

    audit_mod.record(tmp_path, "status", ["status"], az("status"), 0, 1.0, 1)
    log = tmp_path / audit_mod.AUDIT_LOG
    first = audit_mod.fingerprint(log)
    assert first["lines"] == 1 and len(first["sha256"]) == 64
    audit_mod.record(tmp_path, "status", ["status"], az("status"), 0, 1.0, 1)
    assert audit_mod.fingerprint(log)["sha256"] != first["sha256"]


def test_result_bytes_counts_utf8_bytes():
    from warden.cli import _CountingWriter

    class _Sink:
        def write(self, s):
            return len(s)

        def flush(self):
            pass

    w = _CountingWriter(_Sink())
    w.write("é")  # 1 char, 2 UTF-8 bytes
    assert w.count == 2


def test_parse_error_is_audited(in_cli_repo):
    out = subprocess.run([sys.executable, "-m", "warden.cli", "shell", "--json"], capture_output=True, text=True, check=False)
    assert out.returncode == 2
    lines = Path(AUDIT_LOG).read_text().splitlines()
    assert len(lines) == 1
    entry = json.loads(lines[-1])
    assert entry["cmd"] is None and entry["allow"] is False
    assert entry["policy"].startswith("parse error")
