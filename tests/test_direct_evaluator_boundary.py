"""Tests for clean-evaluator direct boundary and WARDEN_DB routing."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from warden.cli import _default_db_path, main
from warden.registry import ResearchRegistry
from warden_ops.integrity import generate_manifest
from warden_ops.runtime_boundary import require_mutation_context


def _init_clean_evaluator_repo(repo: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
    for rel in (
        "src/warden/__init__.py",
        "src/warden/registry.py",
        "src/warden_ops/__init__.py",
        "src/warden_evidence/__init__.py",
        "contracts/.gitkeep",
        "AGENTS.md",
        "pyproject.toml",
        "uv.lock",
        "scripts/run_hourly_pipeline.sh",
        "scripts/mcp_warden/adapter.py",
    ):
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("# stub\n", encoding="utf-8")
    generate_manifest(repo)
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=repo, check=True)


def test_clean_evaluator_checkout_allows_untracked_strategy_and_blocks_dirty_protected(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.delenv("QUANT_LAB_APPLIANCE_HOME", raising=False)
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_clean_evaluator_repo(repo)
    db = repo / "registry" / "registry.db"
    ResearchRegistry(db)

    # New strategy candidate file is an untracked workload input: direct mutation is allowed.
    cand = repo / "strategies" / "candidates" / "my_new_strat.py"
    cand.parent.mkdir(parents=True, exist_ok=True)
    cand.write_text("x = 1\n", encoding="utf-8")
    require_mutation_context(repo, db)

    # Modifying a protected evaluator file causes require_mutation_context to fail closed.
    (repo / "src" / "warden" / "registry.py").write_text("# tampered\n", encoding="utf-8")
    with pytest.raises(ValueError, match="installed appliance"):
        require_mutation_context(repo, db)


def test_warden_db_env_routes_cli_commands(tiny_repo, monkeypatch, capsys) -> None:
    fx = tiny_repo()
    repo = fx.repo
    ext_db = fx.repo.parent / "external_canonical" / "registry.db"
    ext_db.parent.mkdir(parents=True, exist_ok=True)
    ResearchRegistry(ext_db)

    monkeypatch.setenv("WARDEN_DB", str(ext_db))
    assert _default_db_path() == ext_db

    monkeypatch.chdir(repo)
    rc = main(["spec-status", str(fx.spec), "--json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["value"]["hypothesis_registered"] is False
