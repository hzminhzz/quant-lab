#!/usr/bin/env python3
"""Read-only Cohort A offline v2 replay on recorded historical tapes (zero budget spent).

Never writes to the ledger: SQLite is opened ``mode=ro`` with ``PRAGMA query_only=ON``.
Point ``--db`` at the archived Epoch-1 backup (the Epoch-2 ledger carries no trials).
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

import numpy as np

from warden.gates import daily_periods_per_year
from warden.gates_v2 import evaluate_stage1_rules_v2
from warden_evidence.return_artifacts import read_return_stream

COHORT_A = (
    "HYP-CR4H-06", "HYP-CR4H-01B", "HYP-CR4H-04", "HYP-CR4H-01",
    "HYP-2026-125", "HYP-2026-128", "HYP-2026-134", "HYP-2026-126", "HYP-2026-132",
)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", type=Path, default=Path("registry/registry.db"))
    ap.add_argument("--returns-root", type=Path, default=None)
    args = ap.parse_args()

    db = args.db.resolve()
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only=ON")
    returns_root = (args.returns_root or db.parent / "returns").resolve()

    print(f"{'Hypothesis':14s} | {'Fam':18s} | {'Old':10s} | {'v2_S1':8s} | {'SR_d':>6s} | "
          f"{'PSR':>6s} | {'WinSR':>6s} | {'Top5GP':>6s} | Notes")
    print("-" * 115)
    for hid in COHORT_A:
        h = conn.execute("SELECT * FROM hypotheses WHERE hypothesis_id=?", (hid,)).fetchone()
        if not h:
            print(f"{hid:14s} | NOT IN LEDGER")
            continue
        c = conn.execute("SELECT * FROM contracts WHERE contract_id=?", (h["contract_id"],)).fetchone()
        ppy = daily_periods_per_year(c["asset_class"] if c else "indices")
        t = conn.execute(
            "SELECT run_id, verdict, returns_json, returns_parquet_path, diagnostics_json "
            "FROM trials WHERE hypothesis_id=? ORDER BY created_at DESC LIMIT 1", (hid,)
        ).fetchone()
        a = conn.execute(
            "SELECT attempt_id, outcome, returns_json, diagnostics_json "
            "FROM selection_attempts WHERE hypothesis_id=? AND kind='standalone_screen' "
            "ORDER BY created_at DESC LIMIT 1", (hid,)
        ).fetchone()

        old_label = (t["verdict"] if t else (f"S1_{a['outcome']}" if a else "NONE"))
        raw_ret = None
        stamps_ns = None
        diag: dict = {}
        pq = t["returns_parquet_path"] if t else None
        pq_path = None
        if pq:
            cand = Path(pq)
            for p in (cand, returns_root / Path(pq).name, returns_root.parent.parent / cand):
                if p.is_file():
                    pq_path = p
                    break
        if t and pq_path is not None:
            try:
                st = read_return_stream(pq_path, pq_path.parent.parent if pq_path.is_absolute() else returns_root)
                raw_ret, stamps_ns = st.net_returns, st.timestamps_ns
                diag = json.loads(t["diagnostics_json"] or "{}")
            except Exception:  # noqa: BLE001 - fall through to JSON tapes
                raw_ret = None
        if raw_ret is None and a and a["returns_json"] and a["returns_json"] != "[]":
            raw_ret = np.asarray(json.loads(a["returns_json"]), dtype=float)
            diag = json.loads(a["diagnostics_json"] or "{}")
            clk = diag.get("selection_timestamps_ns")
            stamps_ns = np.asarray(clk, dtype=np.int64) if clk is not None else None
        elif raw_ret is None and t and t["returns_json"] and t["returns_json"] != "[]":
            raw_ret = np.asarray(json.loads(t["returns_json"]), dtype=float)
            diag = json.loads(t["diagnostics_json"] or "{}")

        fam = str(h["strategy_family"])
        if fam == "rules_ts" and raw_ret is not None and len(raw_ret) >= 10:
            bpy = int(c["bars_per_year"]) if c else 252
            bpd = max(1, round(bpy / ppy)) if stamps_ns is None else None
            # Historical tapes carry net returns only; gross=net makes CCR non-informative.
            rep = evaluate_stage1_rules_v2(
                raw_ret, raw_ret, timestamps_ns=stamps_ns, bars_per_day=bpd, periods_per_year=ppy
            )
            m = rep.metrics
            ws = m.get("winsor_sharpe_2p5")
            edge = diag.get("trade_edge")
            note = "net-only tape (verify CCR from S1 diag)" if edge is None else f"old_edge={edge:.5f}"
            print(
                f"{hid:14s} | {fam:18s} | {old_label:10s} | {'PASS' if rep.passed else 'REJECT':8s} | "
                f"{m.get('ann_sharpe_daily', 0):6.2f} | {m.get('psr_daily', 0):6.3f} | "
                f"{(f'{ws:.2f}' if ws is not None else 'N/A'):>6s} | {m.get('top5_gp_share', 1):6.2%} | {note}"
            )
        else:
            keys = ("mean_net_carry", "adf_p_value", "kpss_p_value", "mean_ic", "ic_hac_tstat",
                    "trade_edge", "round_trip_cost")
            summary = {k: diag.get(k) for k in keys if k in diag}
            print(f"{hid:14s} | {fam:18s} | {old_label:10s} | {'INSPECT':8s} | {'-':>6s} | "
                  f"{'-':>6s} | {'-':>6s} | {'-':>6s} | {summary}")
    conn.close()


if __name__ == "__main__":
    main()
