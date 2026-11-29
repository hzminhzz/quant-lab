"""Accidental operational-ledger access guard for supported mutation entrypoints.

This is not a sandbox or a defense against an unrestricted host owner. Scratch
fixtures may use their own unlinked ledgers; appliance migrations use the
separate existing lifecycle and never this admission path.
"""
from __future__ import annotations

import os
import subprocess
import sys
from contextlib import contextmanager, nullcontext
from pathlib import Path

from warden.lease import mutation_lease
from warden.registry import SCHEMA_VERSION, ResearchRegistry

_PROTECTED_EVALUATOR_PATHS = (
    "src/warden",
    "src/warden_ops",
    "src/warden_evidence",
    "contracts",
    ".warden_manifest.sha256",
)


def _is_clean_evaluator_checkout(root: Path) -> bool:
    """True when root is a git checkout with verified manifest/AST and clean protected evaluator paths."""
    if not (root / ".warden_manifest.sha256").is_file() or not (root / ".git").exists():
        return False
    from warden_ops.integrity import check_worktree

    if not check_worktree(root):
        return False
    proc = subprocess.run(
        ["git", "-C", str(root), "status", "--porcelain", "--", *_PROTECTED_EVALUATOR_PATHS],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.returncode == 0 and proc.stdout.strip() == ""


def require_mutation_context(root: Path, db_path: Path) -> None:
    root = Path(root).resolve()
    db = Path(os.path.abspath(db_path))
    home = os.environ.get("QUANT_LAB_APPLIANCE_HOME")
    if home:
        from warden_ops.appliance import Appliance

        app = Appliance(home)
        release = app.active_release()
        if (release is None or root != app.runtime(release).resolve()
                or db.resolve() != app.db.resolve() or (app.home / "halted.json").exists()
                or Path(sys.executable).absolute() != app.python.absolute()
                or Path(__file__).resolve().parents[1] != root / "src"):
            raise ValueError("mutation requires the active, non-halted installed appliance")
        observed = app.observe()
        if not observed["healthy"] or observed["release_id"] != release:
            raise ValueError("mutation requires the same healthy installed appliance")
    # Allow direct execution from a git checkout whose protected evaluator/contract
    # files pass check_worktree and have zero uncommitted edits; strategy files remain inputs.
    elif _is_clean_evaluator_checkout(root) and db.resolve() == db:
        pass
    # A dirty source checkout or symlinked ledger is not permitted.
    else:
        owners = (root, db.parent.parent)
        copied_source = any((owner / "src/warden/registry.py").is_file() for owner in owners)
        fixture_root = os.environ.get("WARDEN_TEST_FIXTURE_ROOT")
        isolated_fixture = (fixture_root is not None and Path(fixture_root).resolve() == root
                            and db.is_relative_to(root)
                            and not any((root / name).is_symlink()
                                        for name in ("registry", "data", "cache", ".workspace")))
        source_checkout = copied_source and any(
            (owner / ".git").exists() or (owner / ".git").is_symlink() for owner in owners)
        if db.resolve() != db or source_checkout or (copied_source and not isolated_fixture):
            raise ValueError("operational mutations require the installed appliance; use an isolated scratch fixture")
    if db.is_file():
        schema = ResearchRegistry(db, readonly=True).schema_version
        if schema != SCHEMA_VERSION:
            raise ValueError(f"separate ledger migration required: {schema} -> {SCHEMA_VERSION}")


@contextmanager
def operational_admission(root: Path, db_path: Path):
    """Serialize short job admissions with the existing appliance lifecycle lock."""
    home = os.environ.get("QUANT_LAB_APPLIANCE_HOME")
    lease = mutation_lease(Path(home) / "operations.db") if home else nullcontext()
    with lease:
        require_mutation_context(root, db_path)
        yield
