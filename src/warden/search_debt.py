"""Schema v11 search-debt ledger: monotonic K_eff, Tier-1 sweeps, and correlated lineages.

Keeps ``ResearchRegistry`` cohesive by owning the DDL, migration seeding, policy-group
resolution (including legacy v1 contracts mapped in ``contract_governance``), Tier-1
sweep accounting, and return-correlation clone detection.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
import time
from collections.abc import Callable
from typing import Any

import numpy as np

from warden.contracts import EvaluationContract, canonical_json, valid_id

CORR_LINEAGE_THRESHOLD = 0.85

SEARCH_DEBT_DDL = """
CREATE TABLE IF NOT EXISTS selection_group_keff (
    group_key TEXT PRIMARY KEY,
    max_keff_gate REAL NOT NULL,
    updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS tier1_sweeps (
    sweep_id TEXT PRIMARY KEY,
    selection_group_id TEXT NOT NULL,
    contract_id TEXT NOT NULL,
    n_cells INTEGER NOT NULL CHECK(n_cells >= 1),
    k_eff_tier1 REAL NOT NULL CHECK(k_eff_tier1 >= 0.0),
    code_sha256 TEXT NOT NULL,
    dataset_sha256 TEXT NOT NULL,
    created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS tier1_sweeps_group ON tier1_sweeps(selection_group_id);
CREATE INDEX IF NOT EXISTS tier1_sweeps_contract ON tier1_sweeps(contract_id);
CREATE TABLE IF NOT EXISTS correlated_lineage_links (
    hypothesis_a TEXT NOT NULL,
    hypothesis_b TEXT NOT NULL,
    abs_corr REAL NOT NULL,
    contract_id TEXT NOT NULL,
    evidence_id TEXT NOT NULL,
    recorded_at REAL NOT NULL,
    PRIMARY KEY(hypothesis_a, hypothesis_b),
    CHECK(hypothesis_a < hypothesis_b)
);
CREATE TRIGGER IF NOT EXISTS selection_group_keff_no_relax
BEFORE UPDATE ON selection_group_keff
BEGIN
    SELECT RAISE(ABORT,'Governance violation: selection group K_eff floor may not be relaxed')
    WHERE NEW.max_keff_gate < OLD.max_keff_gate;
END;
CREATE TRIGGER IF NOT EXISTS selection_group_keff_no_delete
BEFORE DELETE ON selection_group_keff
BEGIN
    SELECT RAISE(ABORT,'Append-only violation: selection group K_eff floor cannot be deleted');
END;
CREATE TRIGGER IF NOT EXISTS tier1_sweeps_no_update
BEFORE UPDATE ON tier1_sweeps
BEGIN
    SELECT RAISE(ABORT,'Append-only violation: tier1 sweep debt is immutable');
END;
CREATE TRIGGER IF NOT EXISTS tier1_sweeps_no_delete
BEFORE DELETE ON tier1_sweeps
BEGIN
    SELECT RAISE(ABORT,'Append-only violation: tier1 sweep debt cannot be deleted');
END;
CREATE TRIGGER IF NOT EXISTS correlated_lineage_links_no_update
BEFORE UPDATE ON correlated_lineage_links
BEGIN
    SELECT RAISE(ABORT,'Append-only violation: correlated lineage link is immutable');
END;
CREATE TRIGGER IF NOT EXISTS correlated_lineage_links_no_delete
BEFORE DELETE ON correlated_lineage_links
BEGIN
    SELECT RAISE(ABORT,'Append-only violation: correlated lineage link cannot be deleted');
END;
"""


def _table_exists(conn: sqlite3.Connection, name: str) -> bool:
    return (
        conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
        ).fetchone()
        is not None
    )


def seed_selection_group_keff(conn: sqlite3.Connection) -> None:
    """Deterministically seed monotonic ``selection_group_keff`` from v10 search debt.

    Uses only historical column timestamps (never ``time.time()``) so repeated migrations
    are byte-identical and pass ``ledger_maintenance.rehearse`` idempotence verification.
    """
    conn.execute(
        """
        INSERT INTO selection_group_keff (group_key, max_keff_gate, updated_at)
        SELECT key_name, MAX(keff_val), MAX(ts_val) FROM (
            SELECT s.contract_id AS key_name, s.max_keff_gate AS keff_val,
                   COALESCE(s.updated_at, 0.0) AS ts_val
            FROM contract_search_state s
            UNION ALL
            SELECT g.selection_group_id AS key_name, s.max_keff_gate AS keff_val,
                   COALESCE(s.updated_at, 0.0) AS ts_val
            FROM contract_search_state s
            JOIN contract_governance g ON g.contract_id = s.contract_id
            WHERE g.selection_group_id != ''
            UNION ALL
            SELECT c.asset_class || ':' || c.frequency AS key_name, s.max_keff_gate AS keff_val,
                   COALESCE(s.updated_at, 0.0) AS ts_val
            FROM contract_search_state s
            JOIN contracts c ON c.contract_id = s.contract_id
            UNION ALL
            SELECT t.contract_id AS key_name, t.effective_trials_keff AS keff_val,
                   COALESCE(t.created_at, 0.0) AS ts_val
            FROM trials t
            WHERE t.effective_trials_keff IS NOT NULL AND t.effective_trials_keff >= 1.0
            UNION ALL
            SELECT g.selection_group_id AS key_name, t.effective_trials_keff AS keff_val,
                   COALESCE(t.created_at, 0.0) AS ts_val
            FROM trials t
            JOIN contract_governance g ON g.contract_id = t.contract_id
            WHERE g.selection_group_id != ''
              AND t.effective_trials_keff IS NOT NULL AND t.effective_trials_keff >= 1.0
            UNION ALL
            SELECT c.asset_class || ':' || c.frequency AS key_name, t.effective_trials_keff AS keff_val,
                   COALESCE(t.created_at, 0.0) AS ts_val
            FROM trials t
            JOIN contracts c ON c.contract_id = t.contract_id
            WHERE t.effective_trials_keff IS NOT NULL AND t.effective_trials_keff >= 1.0
        ) GROUP BY key_name
        ON CONFLICT(group_key) DO UPDATE SET
            max_keff_gate = MAX(selection_group_keff.max_keff_gate, excluded.max_keff_gate),
            updated_at = MAX(selection_group_keff.updated_at, excluded.updated_at)
        """
    )


def resolve_effective_group(
    contract: EvaluationContract,
    scope: Any,
    governance_rows: dict[str, tuple[str, str, str]],
) -> tuple[str, tuple[str, ...], str]:
    """Resolve ``(effective_group_id, effective_members, family_key)`` including v1 policy groups.

    Legacy v1 contracts leave ``contract.governance.selection_group_id`` empty, so
    ``selection_scope`` returns only the contract itself. Consulting ``contract_governance``
    (including ``group_source='policy'``) ensures cross-cadence Tier-1 sweeps, K_eff floors,
    and correlated-lineage detection cover all sibling contracts in the same policy group.
    """
    own = str(contract.contract_id)
    effective_group = str(scope.group_id or "")
    if not effective_group:
        effective_group = str(governance_rows.get(own, ("", "", ""))[0] or "")
    members = set(scope.members)
    if effective_group:
        for cid, (gid, _, _) in governance_rows.items():
            if gid == effective_group:
                members.add(cid)
    family_key = effective_group or f"{contract.asset_class}:{contract.frequency}"
    return effective_group, tuple(sorted(members)), family_key


def read_keff_floor(
    conn: sqlite3.Connection,
    contract: EvaluationContract,
    scope: Any,
    governance_rows: dict[str, tuple[str, str, str]],
) -> tuple[float, float, str]:
    """Read monotonic K_eff floor across group, members, and legacy family; retire max_noise."""
    _eff_group, eff_members, family = resolve_effective_group(contract, scope, governance_rows)
    legacy_family = f"{contract.asset_class}:{contract.frequency}"
    marks = ",".join("?" * len(eff_members))
    keff_keys = sorted({*eff_members, family, legacy_family} - {""})
    k_marks = ",".join("?" * len(keff_keys))

    state_row = conn.execute(
        f"SELECT MAX(max_keff_gate) FROM contract_search_state WHERE contract_id IN ({marks})",
        eff_members,
    ).fetchone()
    group_keff = 0.0
    if _table_exists(conn, "selection_group_keff"):
        g_row = conn.execute(
            f"SELECT MAX(max_keff_gate) FROM selection_group_keff WHERE group_key IN ({k_marks})",
            keff_keys,
        ).fetchone()
        group_keff = float(g_row[0] or 0.0) if g_row else 0.0
    trial_max = conn.execute(
        f"SELECT MAX(effective_trials_keff) FROM trials WHERE contract_id IN ({marks})",
        eff_members,
    ).fetchone()[0]
    keff_floor = max(float(state_row[0] or 0.0), group_keff, float(trial_max or 0.0))

    if not scope.scoped_by_group:
        # Never narrow a legacy v1 contract's historical asset_class:frequency family floor.
        fam_state = conn.execute(
            "SELECT MAX(s.max_keff_gate) FROM contract_search_state s "
            "JOIN contracts c ON c.contract_id=s.contract_id "
            "WHERE s.contract_id=? OR (c.asset_class=? AND c.frequency=?)",
            (contract.contract_id, contract.asset_class, contract.frequency),
        ).fetchone()
        fam_trial = conn.execute(
            "SELECT MAX(t.effective_trials_keff) FROM trials t "
            "JOIN contracts c ON c.contract_id=t.contract_id "
            "WHERE c.asset_class=? AND c.frequency=?",
            (contract.asset_class, contract.frequency),
        ).fetchone()[0]
        keff_floor = max(keff_floor, float(fam_state[0] or 0.0), float(fam_trial or 0.0))
    return max(1.0, keff_floor), 0.0, family


def update_keff_floor(
    conn: sqlite3.Connection,
    contract_id: str,
    k_eff_gate: float,
    noise: float = 0.0,
    *,
    group_key: str | None = None,
) -> None:
    """Monotonically advance K_eff in ``selection_group_keff`` and legacy ``contract_search_state``."""
    now = time.time()
    k_val = max(1.0, float(k_eff_gate))
    keys = {str(contract_id)}
    if group_key and str(group_key).strip():
        keys.add(str(group_key).strip())
    gov = conn.execute(
        "SELECT selection_group_id FROM contract_governance WHERE contract_id=?",
        (str(contract_id),),
    ).fetchone()
    if gov and gov[0]:
        keys.add(str(gov[0]))
    c_row = conn.execute(
        "SELECT asset_class,frequency FROM contracts WHERE contract_id=?",
        (str(contract_id),),
    ).fetchone()
    if c_row:
        keys.add(f"{c_row[0]}:{c_row[1]}")
    for key in sorted(keys):
        conn.execute(
            "INSERT INTO selection_group_keff (group_key,max_keff_gate,updated_at) "
            "VALUES (?,?,?) ON CONFLICT(group_key) DO UPDATE SET "
            "max_keff_gate=MAX(max_keff_gate,excluded.max_keff_gate),"
            "updated_at=excluded.updated_at",
            (key, k_val, now),
        )
    conn.execute(
        "INSERT INTO contract_search_state VALUES (?,?,?,?) ON CONFLICT(contract_id) DO UPDATE SET "
        "max_keff_gate=MAX(max_keff_gate,excluded.max_keff_gate),"
        "max_noise=MAX(max_noise,excluded.max_noise),updated_at=excluded.updated_at",
        (str(contract_id), k_val, max(0.0, float(noise)), now),
    )


def record_tier1_sweep(
    conn: sqlite3.Connection,
    *,
    selection_group_id: str,
    contract_id: str,
    n_cells: int,
    k_eff_tier1: float,
    code_sha256: str,
    dataset_sha256: str,
    sweep_id: str | None = None,
) -> str:
    """Append an immutable Tier-1 sweep receipt to prevent uncounted dark-matter search."""
    group = str(selection_group_id or "").strip()
    cid = str(contract_id or "").strip()
    if not group:
        raise ValueError("selection_group_id must be non-empty")
    valid_id(cid)
    if type(n_cells) is not int or n_cells < 1:
        raise ValueError("n_cells must be an integer >= 1")
    keff = float(k_eff_tier1)
    if not math.isfinite(keff) or keff < 0.0 or keff > float(n_cells) + 1e-9:
        raise ValueError(f"k_eff_tier1 ({keff}) must lie in [0, n_cells={n_cells}]")
    for label, val in (("code_sha256", code_sha256), ("dataset_sha256", dataset_sha256)):
        if not isinstance(val, str) or not re.fullmatch(r"[0-9a-f]{64}", val):
            raise ValueError(f"{label} must be a 64-character lowercase hex SHA-256")
    if sweep_id is not None:
        valid_id(sweep_id)
        sid = str(sweep_id)
    else:
        sid = "SWP-" + hashlib.sha256(
            canonical_json(
                [group, cid, n_cells, round(keff, 8), code_sha256, dataset_sha256]
            ).encode()
        ).hexdigest()[:24]
    existing = conn.execute(
        "SELECT selection_group_id,contract_id,n_cells,k_eff_tier1,code_sha256,dataset_sha256 "
        "FROM tier1_sweeps WHERE sweep_id=?",
        (sid,),
    ).fetchone()
    if existing is not None:
        if (
            existing[0] != group
            or existing[1] != cid
            or int(existing[2]) != n_cells
            or not math.isclose(float(existing[3]), keff, rel_tol=1e-9, abs_tol=1e-9)
            or existing[4] != code_sha256
            or existing[5] != dataset_sha256
        ):
            raise ValueError(f"Tier-1 sweep '{sid}' already exists with different payload")
        return sid
    conn.execute(
        "INSERT INTO tier1_sweeps "
        "(sweep_id,selection_group_id,contract_id,n_cells,k_eff_tier1,code_sha256,dataset_sha256,created_at) "
        "VALUES (?,?,?,?,?,?,?,?)",
        (sid, group, cid, n_cells, keff, code_sha256, dataset_sha256, time.time()),
    )
    return sid


def tier1_sweeps_for_group(
    conn: sqlite3.Connection,
    contract_or_group: EvaluationContract | str,
    *,
    scope: Any | None = None,
    governance_rows: dict[str, tuple[str, str, str]] | None = None,
) -> list[dict[str, Any]]:
    """Return distinct recorded Tier-1 sweep receipts belonging to a contract or policy group."""
    if not _table_exists(conn, "tier1_sweeps"):
        return []
    if isinstance(contract_or_group, EvaluationContract):
        gov = governance_rows or {}
        eff_group, eff_members, family = resolve_effective_group(contract_or_group, scope, gov)
        legacy_family = f"{contract_or_group.asset_class}:{contract_or_group.frequency}"
        group_keys = sorted({eff_group, family, legacy_family} - {""})
        g_marks = ",".join("?" * len(group_keys))
        m_marks = ",".join("?" * len(eff_members))
        rows = conn.execute(
            "SELECT sweep_id,selection_group_id,contract_id,n_cells,k_eff_tier1,"
            "code_sha256,dataset_sha256,created_at FROM tier1_sweeps "
            f"WHERE selection_group_id IN ({g_marks}) OR contract_id IN ({m_marks}) "
            "ORDER BY created_at,sweep_id",
            (*group_keys, *eff_members),
        ).fetchall()
    else:
        key = str(contract_or_group)
        rows = conn.execute(
            "SELECT sweep_id,selection_group_id,contract_id,n_cells,k_eff_tier1,"
            "code_sha256,dataset_sha256,created_at FROM tier1_sweeps "
            "WHERE selection_group_id=? OR contract_id=? ORDER BY created_at,sweep_id",
            (key, key),
        ).fetchall()
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for row in rows:
        sid = str(row[0])
        if sid not in seen:
            seen.add(sid)
            out.append(dict(row))
    return out


def record_correlated_lineage_links(
    conn: sqlite3.Connection,
    hypothesis_id: str,
    correlated_hypotheses: dict[str, float],
    contract_id: str,
    *,
    evidence_id: str = "",
) -> int:
    """Persist append-only return-correlation lineage edges between hypotheses."""
    if not correlated_hypotheses:
        return 0
    inserted = 0
    now = time.time()
    for other_hid, corr_val in sorted(correlated_hypotheses.items()):
        if not other_hid or other_hid == hypothesis_id:
            continue
        ha, hb = sorted((str(hypothesis_id), str(other_hid)))
        cur = conn.execute(
            "INSERT OR IGNORE INTO correlated_lineage_links "
            "(hypothesis_a,hypothesis_b,abs_corr,contract_id,evidence_id,recorded_at) "
            "VALUES (?,?,?,?,?,?)",
            (ha, hb, float(corr_val), str(contract_id), str(evidence_id), now),
        )
        inserted += int(cur.rowcount)
    return inserted


def detect_correlated_lineage(
    conn: sqlite3.Connection,
    contract: EvaluationContract,
    scope: Any,
    governance_rows: dict[str, tuple[str, str, str]],
    hypothesis_id: str,
    candidate_returns: Any,
    *,
    timestamps_ns: Any = None,
    artifact_timestamps_fn: Callable[[Any], np.ndarray | None],
    lineage_fn: Callable[[sqlite3.Connection, str], tuple[str, set[str]]],
    candidate_usage_fn: Callable[[sqlite3.Connection, str], dict[str, int]],
    lineage_cap: int,
    threshold: float = CORR_LINEAGE_THRESHOLD,
    min_overlap: int = 10,
) -> dict[str, Any]:
    """Detect prior hypotheses whose daily returns correlate >= threshold across policy group."""
    from warden_evidence.selection_alignment import (
        compound_by_utc_day,
        intersect_sorted,
        utc_days,
    )

    cand = np.asarray(candidate_returns, dtype=float)
    if cand.ndim != 1 or len(cand) < min_overlap or not np.isfinite(cand).all():
        return {
            "correlated_hypotheses": {},
            "threshold": float(threshold),
            "merged_lineage_members": [str(hypothesis_id)],
            "merged_lineage_used": 0,
            "lineage_cap": int(lineage_cap),
            "exceeded": False,
        }

    cand_stamps = np.asarray(timestamps_ns, dtype=np.int64) if timestamps_ns is not None else None
    use_daily = (
        cand_stamps is not None
        and len(cand_stamps) == len(cand)
        and len(np.unique(utc_days(cand_stamps))) >= min_overlap
    )
    cand_days, cand_daily = (
        compound_by_utc_day(cand_stamps, cand) if use_daily else (None, None)
    )

    _eff_group, eff_members, _family = resolve_effective_group(contract, scope, governance_rows)
    marks = ",".join("?" * len(eff_members))
    trial_rows = conn.execute(
        "SELECT run_id,hypothesis_id,returns_json,returns_parquet_path FROM trials "
        f"WHERE contract_id IN ({marks}) AND hypothesis_id != ? "
        "AND returns_json NOT IN ('', '[]')",
        (*eff_members, str(hypothesis_id)),
    ).fetchall()
    attempt_rows = conn.execute(
        "SELECT attempt_id,hypothesis_id,returns_json,diagnostics_json FROM selection_attempts "
        f"WHERE contract_id IN ({marks}) AND hypothesis_id != ? "
        "AND returns_observed=1 AND kind IN ('standalone_screen','param_grid') "
        "AND returns_json NOT IN ('', '[]')",
        (*eff_members, str(hypothesis_id)),
    ).fetchall()

    correlated: dict[str, float] = {}

    def _compare(other_hid: str, raw_vec: np.ndarray, peer_ns: np.ndarray | None) -> None:
        if raw_vec.ndim != 1 or len(raw_vec) < min_overlap or not np.isfinite(raw_vec).all():
            return
        a: np.ndarray | None = None
        b: np.ndarray | None = None
        if use_daily and peer_ns is not None and len(peer_ns) == len(raw_vec):
            assert cand_days is not None and cand_daily is not None
            if len(np.unique(utc_days(peer_ns))) >= min_overlap:
                p_days, p_daily = compound_by_utc_day(peer_ns, raw_vec)
                shared = intersect_sorted(cand_days, p_days)
                min_len = min(len(cand_days), len(p_days))
                if len(shared) >= min_overlap and len(shared) >= 0.5 * min_len:
                    a = cand_daily[np.searchsorted(cand_days, shared)]
                    b = p_daily[np.searchsorted(p_days, shared)]
        elif cand_stamps is not None and peer_ns is not None and len(peer_ns) == len(raw_vec):
            shared = intersect_sorted(cand_stamps, peer_ns)
            min_len = min(len(cand_stamps), len(peer_ns))
            if len(shared) >= min_overlap and len(shared) >= 0.5 * min_len:
                a = cand[np.searchsorted(cand_stamps, shared)]
                b = raw_vec[np.searchsorted(peer_ns, shared)]
        elif len(raw_vec) == len(cand):
            a, b = cand, raw_vec
        if a is None or b is None or len(a) < min_overlap:
            return
        if float(np.std(a, ddof=1)) <= 1e-12 or float(np.std(b, ddof=1)) <= 1e-12:
            return
        corr_val = abs(float(np.corrcoef(a, b)[0, 1]))
        if (
            math.isfinite(corr_val)
            and corr_val >= float(threshold)
            and corr_val > correlated.get(other_hid, 0.0)
        ):
            correlated[other_hid] = corr_val

    for _rid, other_hid, r_json, r_path in trial_rows:
        try:
            vec = np.asarray(json.loads(r_json), dtype=float)
        except (TypeError, ValueError):
            continue
        _compare(str(other_hid), vec, artifact_timestamps_fn(r_path))

    for _aid, other_hid, r_json, d_json in attempt_rows:
        try:
            vec = np.asarray(json.loads(r_json), dtype=float)
        except (TypeError, ValueError):
            continue
        clock = json.loads(d_json or "{}").get("selection_timestamps_ns")
        peer_ns = np.asarray(clock, dtype=np.int64) if clock is not None else None
        _compare(str(other_hid), vec, peer_ns)

    _, own_members = lineage_fn(conn, str(hypothesis_id))
    merged_members = set(own_members)
    for other_hid in correlated:
        if conn.execute(
            "SELECT 1 FROM hypotheses WHERE hypothesis_id=?", (other_hid,)
        ).fetchone():
            merged_members.update(lineage_fn(conn, other_hid)[1])
    merged_used = sum(candidate_usage_fn(conn, m)["used"] for m in merged_members)
    return {
        "correlated_hypotheses": correlated,
        "threshold": float(threshold),
        "merged_lineage_members": sorted(merged_members),
        "merged_lineage_used": int(merged_used),
        "lineage_cap": int(lineage_cap),
        "exceeded": bool(correlated and merged_used > lineage_cap),
    }
