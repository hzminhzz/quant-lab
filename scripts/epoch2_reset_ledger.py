"""Epoch-2 ledger reset: initialize a fresh v12 registry carrying forward only scientific debt.

Preserves:
  1. ``selection_group_keff`` (all Epoch-1 multiple-testing ``K_eff`` debt mapped via
     ``contracts/policy/venue_policy.yaml``).
  2. ``holdout_exposures``, ``holdout_legacy_scopes``, and ``holdout_claims`` (all prior
     RG-08 holdout exposures and spent lineages so holdout discipline is never reset).

Never modifies ``--source-db``; optionally writes an immutable read-only backup copy
into ``--backup-dir`` before creating ``--target-db``.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sqlite3
from pathlib import Path
from typing import Any

from warden.registry import SCHEMA_VERSION, ResearchRegistry
from warden.search_debt import seed_selection_group_keff
from warden_ops.venue_policy import load_venue_policy


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reset_epoch2_ledger(
    *,
    source_db: Path,
    target_db: Path,
    repo_root: Path,
    backup_dir: Path | None = None,
) -> dict[str, Any]:
    """Create a fresh Epoch-2 ``v12`` registry at ``target_db`` with carried-forward debt."""
    src = source_db.resolve()
    dst = target_db.resolve()
    if not src.is_file():
        raise FileNotFoundError(f"Source registry DB not found: {src}")
    if src == dst:
        raise ValueError("--source-db and --target-db must be distinct paths")
    if dst.exists():
        raise FileExistsError(f"Refusing to overwrite existing target DB: {dst}")

    backup_path: Path | None = None
    if backup_dir is not None:
        backup_dir.mkdir(parents=True, exist_ok=True)
        backup_path = (backup_dir / f"{src.stem}.epoch1_backup{src.suffix}").resolve()
        if backup_path.exists():
            raise FileExistsError(f"Refusing to overwrite existing backup: {backup_path}")
        shutil.copy2(src, backup_path)
        backup_path.chmod(0o444)

    venue_policy = load_venue_policy(repo_root)

    with sqlite3.connect(f"file:{src}?mode=ro", uri=True) as sconn:
        sconn.row_factory = sqlite3.Row
        src_uv = int(sconn.execute("PRAGMA user_version").fetchone()[0])

        # Compute Epoch-1 K_eff debt per selection_group_id
        keff_by_group: dict[str, tuple[float, float]] = {}
        # 1. Existing selection_group_keff if source is already >= v11
        has_sgk = sconn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='selection_group_keff'"
        ).fetchone()
        if has_sgk:
            for row in sconn.execute(
                "SELECT group_key, max_keff_gate, updated_at FROM selection_group_keff"
            ):
                gid = str(row["group_key"])
                keff = float(row["max_keff_gate"])
                ts = float(row["updated_at"])
                prev = keff_by_group.get(gid)
                if prev is None or keff > prev[0]:
                    keff_by_group[gid] = (keff, ts)

        # 2. Legacy contract_search_state mapped via venue_policy
        has_css = sconn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='contract_search_state'"
        ).fetchone()
        if has_css:
            for row in sconn.execute(
                "SELECT contract_id, max_keff_gate, updated_at FROM contract_search_state"
            ):
                cid = str(row["contract_id"])
                keff = float(row["max_keff_gate"])
                ts = float(row["updated_at"])
                c_row = sconn.execute(
                    "SELECT asset_class, frequency FROM contracts WHERE contract_id=?", (cid,)
                ).fetchone()
                if c_row is not None:
                    gid = venue_policy.selection_group_id(
                        str(c_row["asset_class"]), str(c_row["frequency"])
                    )
                else:
                    gid = cid
                prev = keff_by_group.get(gid)
                if prev is None or keff > prev[0]:
                    keff_by_group[gid] = (keff, ts)

        # Carry forward holdout exposures, legacy scopes, and holdout claims
        exposures = [
            dict(r)
            for r in sconn.execute(
                "SELECT exposure_id, run_id, source, record_json, recorded_at FROM holdout_exposures"
            )
        ]
        legacy_scopes = [
            dict(r)
            for r in sconn.execute(
                "SELECT exposure_id, scope_json FROM holdout_legacy_scopes"
            )
        ]
        claims = [
            dict(r)
            for r in sconn.execute(
                "SELECT lineage_id, run_id, state, claimed_at, read_started_at, finalized_at FROM holdout_claims"
            )
        ]

    # Initialize fresh v12 registry
    dst.parent.mkdir(parents=True, exist_ok=True)
    reg = ResearchRegistry(dst)
    assert reg.schema_version == SCHEMA_VERSION

    with reg._connect() as dconn:
        dconn.execute("BEGIN IMMEDIATE")
        for gid, (keff, ts) in sorted(keff_by_group.items()):
            dconn.execute(
                "INSERT INTO selection_group_keff (group_key, max_keff_gate, updated_at) "
                "VALUES (?, ?, ?) "
                "ON CONFLICT(group_key) DO UPDATE SET "
                "max_keff_gate = MAX(selection_group_keff.max_keff_gate, excluded.max_keff_gate), "
                "updated_at = MAX(selection_group_keff.updated_at, excluded.updated_at)",
                (gid, keff, ts),
            )
        seed_selection_group_keff(dconn)
        for row in exposures:
            dconn.execute(
                "INSERT INTO holdout_exposures (exposure_id, run_id, source, record_json, recorded_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (
                    row["exposure_id"],
                    row["run_id"],
                    row["source"],
                    row["record_json"],
                    row["recorded_at"],
                ),
            )
        for row in legacy_scopes:
            dconn.execute(
                "INSERT INTO holdout_legacy_scopes (exposure_id, scope_json) VALUES (?, ?)",
                (row["exposure_id"], row["scope_json"]),
            )
        for row in claims:
            dconn.execute(
                "INSERT INTO holdout_claims "
                "(lineage_id, run_id, state, claimed_at, read_started_at, finalized_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    row["lineage_id"],
                    row["run_id"],
                    row["state"],
                    row["claimed_at"],
                    row["read_started_at"],
                    row["finalized_at"],
                ),
            )
        dconn.commit()

    return {
        "source_db": str(src),
        "source_schema_version": src_uv,
        "source_sha256": _sha256(src),
        "backup_db": str(backup_path) if backup_path else None,
        "target_db": str(dst),
        "target_schema_version": reg.schema_version,
        "target_sha256": _sha256(dst),
        "selection_groups_carried": {g: k for g, (k, _) in sorted(keff_by_group.items())},
        "holdout_exposures_carried": len(exposures),
        "holdout_legacy_scopes_carried": len(legacy_scopes),
        "holdout_claims_carried": len(claims),
    }


def main(argv: list[str] | None = None) -> int:
    import json

    parser = argparse.ArgumentParser(description="Reset Epoch-2 ledger while preserving scientific debt")
    parser.add_argument("--source-db", required=True, help="Path to Epoch-1 registry.db")
    parser.add_argument("--target-db", required=True, help="Path for fresh Epoch-2 registry.db")
    parser.add_argument("--repo-root", default=".", help="Repository root (for venue_policy.yaml)")
    parser.add_argument("--backup-dir", default=None, help="Optional dir for 0444 Epoch-1 backup")
    args = parser.parse_args(argv)

    report = reset_epoch2_ledger(
        source_db=Path(args.source_db),
        target_db=Path(args.target_db),
        repo_root=Path(args.repo_root).resolve(),
        backup_dir=Path(args.backup_dir) if args.backup_dir else None,
    )
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
