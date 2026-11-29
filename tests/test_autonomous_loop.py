"""Tests for autonomous exploratory research flags and auto-preflight."""

from __future__ import annotations

import json
import sqlite3
import subprocess

import pytest
import yaml

from tests.conftest import (
    novelty_fixture_review,
    write_behaviour_receipt,
    write_fixture_checksums,
    write_novelty_fixture,
)
from tests.test_rg05_research_intent import approve, review
from warden.cli import main
from warden.registry import ResearchRegistry
from warden.runner import ExperimentRunner


def _prepare_cli_repo(tiny_repo, monkeypatch):
    fx = tiny_repo()
    repo = fx.repo
    manifest = repo / "contracts/datasets/TINY_V1.json"
    payload = json.loads(manifest.read_text())
    payload.update(
        price_basis="ohlcv_funding",
        dataset={
            "assets": ["AAA", "BBB"],
            "first_bar": "2025-01-01T00:00:00Z",
            "last_bar": "2025-01-01T23:00:00Z",
        },
    )
    manifest.write_text(json.dumps(payload))
    write_fixture_checksums(repo, "contracts/tiny_v1.yaml", "contracts/datasets/TINY_V1.json")
    (repo / "registry").mkdir()
    db = repo / "registry/registry.db"
    with sqlite3.connect(fx.registry.db_path) as src, sqlite3.connect(db) as dst:
        src.backup(dst)
    monkeypatch.chdir(repo)
    write_novelty_fixture(repo)
    return fx, repo, db


def test_close_hypothesis_auto_terminal_allows_rejected_and_refuses_early_stopped(
    tiny_repo, monkeypatch, capsys
) -> None:
    fx = tiny_repo()
    runner, _, _ = approve(fx)
    review(runner, fx)
    repo = fx.repo
    write_fixture_checksums(repo, "contracts/tiny_v1.yaml", "contracts/datasets/TINY_V1.json")
    (repo / "registry").mkdir()
    db = repo / "registry/registry.db"
    with sqlite3.connect(fx.registry.db_path) as src, sqlite3.connect(db) as dst:
        src.backup(dst)
    monkeypatch.chdir(repo)
    monkeypatch.setenv("WARDEN_NON_INTERACTIVE", "1")

    # 1. EARLY_STOPPED stays strictly human-only even with --auto-terminal.
    assert (
        main(
            [
                "close-hypothesis",
                "HYP-TINY",
                "--status",
                "EARLY_STOPPED",
                "--reason",
                "Attempted autonomous abort of an unfinished hypothesis",
                "--principal",
                "agent",
                "--auto-terminal",
                "--json",
            ]
        )
        == 2
    )
    capsys.readouterr()

    # 2. REJECTED before any recorded negative ledger evidence is still refused by terminal.close().
    assert (
        main(
            [
                "close-hypothesis",
                "HYP-TINY",
                "--status",
                "REJECTED",
                "--reason",
                "Attempted close before any recorded negative ledger evidence",
                "--principal",
                "agent",
                "--auto-terminal",
                "--json",
            ]
        )
        == 2
    )
    capsys.readouterr()

    # 3. After Stage 1 screen rejects, --auto-terminal closes cleanly under WARDEN_NON_INTERACTIVE=1.
    assert not ExperimentRunner(repo_root=repo, registry=ResearchRegistry(db)).run_stage1_screen(fx.spec).passed
    assert (
        main(
            [
                "close-hypothesis",
                "HYP-TINY",
                "--status",
                "REJECTED",
                "--reason",
                "Stage 1 screen finalized REJECT in canonical ledger",
                "--principal",
                "agent",
                "--auto-terminal",
                "--json",
            ]
        )
        == 0
    )
    closed = json.loads(capsys.readouterr().out)
    assert closed["status"] == "REJECTED"
    assert ResearchRegistry(db).terminal_status("HYP-TINY")["status"] == "REJECTED"


def test_exploratory_intent_and_conformance_auto_exploratory_under_non_interactive(
    tiny_repo, monkeypatch, capsys
) -> None:
    fx, repo, _db = _prepare_cli_repo(tiny_repo, monkeypatch)
    monkeypatch.setenv("WARDEN_NON_INTERACTIVE", "1")

    plan = {
        "author": "author",
        "thesis": "Fixture-only causal inventory pressure thesis",
        "strategy_module": "strategies/flat.py",
        "data_requirement": {
            "asset_class": "crypto_perps",
            "symbols": ["AAA", "BBB"],
            "frequency": "1h",
            "min_start": "2025-01-01T00:00:00Z",
            "price_basis": "ohlcv_funding",
            "execution_mode": "NEXT_BAR",
        },
        "purpose": "absolute",
        "evaluation_criteria": "Contract-owned gates",
    }
    plan_path = repo / "intent.yaml"
    plan_path.write_text(yaml.safe_dump(plan), encoding="utf-8")

    assert (
        main(
            [
                "approve-research-intent",
                "HYP-TINY",
                str(plan_path),
                "--principal",
                "agent-hermes",
                "--auto-exploratory",
                "--json",
            ]
        )
        == 0
    )
    sha = json.loads(capsys.readouterr().out)["research_intent_sha256"]
    doc = yaml.safe_load(fx.spec.read_text())
    doc["research_intent_sha256"] = sha
    fx.spec.write_text(yaml.safe_dump(doc), encoding="utf-8")

    assert main(["describe-candidate", str(fx.spec), "--json"]) == 0
    binding = json.loads(capsys.readouterr().out)

    review_path = repo / "review.yaml"
    review_path.write_text(
        yaml.safe_dump(
            {
                "binding_sha256": binding["binding_sha256"],
                "verdict": "PASS",
                "reviewer": "independent",
                "evidence": "Autonomous exploratory conformance review",
                "novelty": novelty_fixture_review(binding),
            }
        ),
        encoding="utf-8",
    )
    assert (
        main(
            [
                "record-conformance",
                str(fx.spec),
                str(review_path),
                "--principal",
                "agent-hermes",
                "--auto-exploratory",
                "--json",
            ]
        )
        == 0
    )
    assert "review_id" in json.loads(capsys.readouterr().out)

    # Holdout batch authorization remains strictly human-only.
    assert (
        main(
            [
                "authorize-holdout-batch",
                "--run-id",
                "RUN-1",
                "--approval",
                str(review_path),
                "--principal",
                "agent-hermes",
                "--human-confirm",
                "YES_AUTHORIZE_HOLDOUT_BATCH",
                "--json",
            ]
        )
        == 2
    )


def test_auto_preflight_runs_when_receipt_missing_and_fails_closed_on_red(
    tiny_repo, monkeypatch
) -> None:
    fx = tiny_repo()
    runner, _, _ = approve(fx)
    review(runner, fx)
    receipt_path = fx.spec.with_name(fx.spec.stem + ".behaviour.json")
    receipt_path.unlink()

    script_dir = fx.repo / "scripts"
    script_dir.mkdir(parents=True, exist_ok=True)
    (script_dir / "preflight_behaviour.py").write_text("# stub\n", encoding="utf-8")

    invoked: list[list[str]] = []

    def fake_failing_preflight(cmd, **kwargs):
        invoked.append(list(cmd))
        return subprocess.CompletedProcess(cmd, 3, stdout="", stderr="red preflight")

    monkeypatch.setattr(subprocess, "run", fake_failing_preflight)
    strict_runner = ExperimentRunner(
        repo_root=fx.repo,
        registry=fx.registry,
        require_behaviour_evidence=True,
        auto_preflight=True,
    )
    with pytest.raises(ValueError, match="no behavioural preflight receipt"):
        strict_runner.run_stage1_screen(fx.spec)
    assert len(invoked) == 1
    assert "--write-receipt" in invoked[0]
    with fx.registry._connect() as conn:
        assert conn.execute("SELECT count(*) FROM screen_receipts").fetchone()[0] == 0

    def fake_passing_preflight(cmd, **kwargs):
        invoked.append(list(cmd))
        write_behaviour_receipt(fx.spec, fx.repo / "strategies/flat.py")
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_passing_preflight)
    report = strict_runner.run_stage1_screen(fx.spec)
    assert len(invoked) == 2
    assert report.passed is False  # FLAT_MODULE screens and rejects cleanly once preflight passes
