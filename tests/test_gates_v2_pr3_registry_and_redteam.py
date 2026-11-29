"""PR-3 verification: v10->v11 migration, policy-group debt, Tier-1 receipts, and Red-Team tests."""

from __future__ import annotations

import hashlib
import json
import math
import sqlite3
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
import polars as pl
import pytest
import yaml

from warden import cli as warden_cli
from warden.contracts import (
    ENGINE_SIMULATION_EPOCH,
    GATE_VERSION_V1,
    GATE_VERSION_V2,
    EvaluationContract,
    ExperimentResult,
    HypothesisSpec,
)
from warden.lease import MutationBusy, mutation_lease
from warden.registry import (
    CORR_LINEAGE_THRESHOLD,
    LEGACY_REASON,
    LEGACY_RUNS,
    LINEAGE_CAP,
    SCHEMA_VERSION,
    HypothesisBudgetExhaustedError,
    ResearchRegistry,
    compute_selection_report,
)
from warden.runner import ExperimentRunner
from warden_ops.ledger_maintenance import rehearse


def _make_contract(
    contract_id: str = "SYNTH_CRYPTO_1D_V1",
    *,
    asset_class: str = "crypto_perps",
    frequency: str = "1d",
    bars_per_year: int = 365,
    data_sha: str = "",
    selection_group_id: str | None = "TEST_CRYPTO_DAILY",
    data_provenance: str = "synthetic",
) -> EvaluationContract:
    policy = (
        {
            "spec_version": 2,
            "evidence_tier": "synthetic",
            "selection_group_id": selection_group_id,
            "allow_leverage": False,
            "max_gross_leverage": 1.0,
        }
        if selection_group_id is not None
        else None
    )
    return EvaluationContract(
        contract_id=contract_id,
        asset_class=asset_class,
        frequency=frequency,
        bars_per_year=bars_per_year,
        exploratory_data_path=f"data/exploratory/{contract_id.lower()}.parquet",
        holdout_data_path=f"data/holdout/{contract_id.lower()}.parquet",
        train_start=datetime(2023, 1, 1, tzinfo=UTC),
        val_start=datetime(2024, 1, 1, tzinfo=UTC),
        val_end=datetime(2025, 7, 1, tzinfo=UTC),
        holdout_start=datetime(2025, 7, 1, tzinfo=UTC),
        holdout_end=datetime(2026, 1, 1, tzinfo=UTC),
        n_folds=4,
        label_horizon_bars=1,
        embargo_bars=1,
        execution_delay_bars=1,
        taker_fee_bps=4.0,
        slippage_bps=2.0,
        funding_bps_per_8h=1.0,
        execution_mode="NEXT_BAR",
        data_snapshot_sha256=data_sha or ("a" * 64),
        data_provenance=data_provenance,
        policy=policy,
    )


def _make_hypothesis(
    hyp_id: str,
    contract_id: str,
    module: str = "",
    parent: str | None = None,
) -> HypothesisSpec:
    return HypothesisSpec(
        hypothesis_id=hyp_id,
        contract_id=contract_id,
        title=f"Test Hypothesis {hyp_id}",
        strategy_family="rules_ts",
        economic_mechanism="Persistent positive trend drift following volatility expansion.",
        counterparty_or_friction="Slow institutional rebalancing creates predictable continuation.",
        expected_holding_bars=5,
        falsification_criteria="Reject if daily PSR < 0.80 or CCR < 1.50.",
        parent_hypothesis_id=parent,
        strategy_module=module,
    )


def _seed_v10_database(db_path: Path) -> None:
    """Create a realistic v10 SQLite fixture with poisoned max_noise and policy-mapped v1 contracts."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE contracts (
                contract_id TEXT PRIMARY KEY,
                asset_class TEXT,
                frequency TEXT,
                bars_per_year REAL,
                exploratory_data_path TEXT,
                holdout_data_path TEXT,
                train_start TEXT,
                val_start TEXT,
                val_end TEXT,
                holdout_start TEXT,
                holdout_end TEXT,
                n_folds REAL,
                label_horizon_bars REAL,
                embargo_bars REAL,
                execution_delay_bars REAL,
                taker_fee_bps REAL,
                slippage_bps REAL,
                funding_bps_per_8h REAL,
                execution_mode TEXT,
                min_expected_move_to_cost_ratio REAL,
                data_snapshot_sha256 TEXT,
                data_provenance TEXT,
                policy TEXT,
                spec_hash TEXT NOT NULL
            );
            CREATE TABLE hypotheses (
                hypothesis_id TEXT PRIMARY KEY,
                contract_id TEXT,
                title TEXT,
                strategy_family TEXT,
                economic_mechanism TEXT,
                counterparty_or_friction TEXT,
                expected_holding_bars REAL,
                falsification_criteria TEXT,
                parent_hypothesis_id TEXT,
                source_provenance TEXT,
                llm_model_id TEXT,
                strategy_module TEXT,
                source_published_at TEXT,
                status TEXT NOT NULL DEFAULT 'ACTIVE',
                trials_used INTEGER NOT NULL DEFAULT 0,
                created_at REAL,
                attempts_json TEXT NOT NULL DEFAULT '{}'
            );
            CREATE TABLE trials (
                run_id TEXT PRIMARY KEY,
                hypothesis_id TEXT,
                contract_id TEXT,
                strategy_name TEXT,
                strategy_family TEXT,
                config_hash TEXT,
                stage_reached TEXT,
                verdict TEXT,
                gross_sharpe REAL,
                net_sharpe REAL,
                deflated_sharpe_prob REAL,
                expected_max_sharpe_noise REAL,
                total_trials_n REAL,
                effective_trials_keff REAL,
                mean_ic REAL,
                ic_hac_tstat REAL,
                hit_rate REAL,
                profit_factor REAL,
                max_drawdown_pct REAL,
                annualized_turnover REAL,
                breakeven_cost_bps REAL,
                stress_2x_cost_sharpe REAL,
                param_neighbor_stability REAL,
                notes TEXT,
                delay_plus1_sharpe REAL,
                cvar_99_pct REAL,
                synthetic REAL,
                data_snapshot_sha256 TEXT,
                strategy_module TEXT,
                model_type TEXT,
                returns_sha256 TEXT,
                data_provenance TEXT,
                diagnostics_json TEXT,
                stress_1p5_cost_sharpe REAL,
                strategy_code_sha256 TEXT,
                simulation_epoch TEXT,
                config_json TEXT,
                returns_json TEXT,
                returns_parquet_path TEXT,
                trial_number_in_hyp INTEGER,
                git_commit_sha TEXT,
                created_at REAL
            );
            CREATE TABLE screen_receipts (
                screen_key TEXT PRIMARY KEY,
                hypothesis_id TEXT NOT NULL,
                contract_id TEXT NOT NULL,
                strategy_module TEXT NOT NULL,
                parameters_json TEXT NOT NULL,
                state TEXT NOT NULL CHECK(state IN ('RESERVED','FINALIZED','INTERRUPTED_REVIEW')),
                attempt_id TEXT DEFAULT '',
                data_sha256 TEXT DEFAULT '',
                reserved_at REAL NOT NULL,
                finalized_at REAL
            );
            CREATE TABLE selection_attempts (
                attempt_id TEXT PRIMARY KEY,
                attempt_base TEXT NOT NULL,
                run_id TEXT DEFAULT '',
                hypothesis_id TEXT NOT NULL,
                contract_id TEXT NOT NULL,
                strategy_family TEXT DEFAULT '',
                strategy_module TEXT DEFAULT '',
                kind TEXT NOT NULL,
                stage TEXT NOT NULL,
                outcome TEXT NOT NULL,
                config_hash TEXT DEFAULT '',
                parameters_json TEXT DEFAULT '{}',
                data_provenance TEXT DEFAULT 'unknown',
                returns_observed INTEGER NOT NULL DEFAULT 0,
                returns_json TEXT DEFAULT '',
                returns_sha256 TEXT DEFAULT '',
                diagnostics_json TEXT DEFAULT '{}',
                simulation_epoch TEXT DEFAULT 'legacy_matrix',
                created_at REAL NOT NULL
            );
            CREATE TABLE contract_search_state (
                contract_id TEXT PRIMARY KEY,
                max_keff_gate REAL NOT NULL,
                max_noise REAL NOT NULL,
                updated_at REAL NOT NULL
            );
            CREATE TRIGGER search_state_no_relax BEFORE UPDATE ON contract_search_state
            BEGIN SELECT RAISE(ABORT,'Governance violation: contract search floor may not be relaxed')
            WHERE NEW.max_keff_gate < OLD.max_keff_gate OR NEW.max_noise < OLD.max_noise; END;
            CREATE TABLE contract_governance (
                contract_id TEXT PRIMARY KEY,
                selection_group_id TEXT NOT NULL DEFAULT '',
                inherits_selection_from TEXT NOT NULL DEFAULT '',
                spec_version INTEGER NOT NULL DEFAULT 1,
                group_source TEXT NOT NULL DEFAULT 'declared',
                recorded_at REAL NOT NULL
            );
            CREATE TABLE qualifications (
                qual_id TEXT PRIMARY KEY, run_id TEXT, contract_id TEXT, hypothesis_id TEXT,
                lineage_id TEXT UNIQUE, holdout_gross_sharpe REAL, holdout_net_sharpe REAL,
                holdout_max_dd_pct REAL, val_to_holdout_sharpe_ratio REAL,
                approved_by_human TEXT, qualified_at REAL
            );
            CREATE TABLE holdout_claims (
                lineage_id TEXT PRIMARY KEY, run_id TEXT NOT NULL, state TEXT NOT NULL,
                claimed_at REAL NOT NULL, read_started_at REAL, finalized_at REAL
            );
            CREATE TABLE attempt_receipts (
                run_id TEXT PRIMARY KEY, hypothesis_id TEXT NOT NULL, contract_id TEXT NOT NULL,
                trial_number INTEGER NOT NULL,
                state TEXT NOT NULL CHECK(state IN ('RESERVED','FINALIZED','INTERRUPTED_REVIEW')),
                artifact_path TEXT DEFAULT '', artifact_sha256 TEXT DEFAULT '',
                reason TEXT DEFAULT '', reserved_at REAL NOT NULL, finalized_at REAL
            );
            CREATE TABLE trial_quarantine (run_id TEXT PRIMARY KEY, reason TEXT, quarantined_at REAL);
            CREATE TABLE trial_dispositions (
                disposition_id TEXT PRIMARY KEY, run_id TEXT NOT NULL, disposition TEXT NOT NULL,
                reason TEXT NOT NULL, attributed_to TEXT NOT NULL, created_at REAL NOT NULL,
                contract_id TEXT DEFAULT ''
            );
            INSERT INTO contracts VALUES (
                'LEGACY_4H_V1','crypto_perps','4h',2190,
                'data/exploratory/legacy_4h.parquet','data/holdout/legacy_4h.parquet',
                '2024-01-01T00:00:00+00:00','2025-01-01T00:00:00+00:00',
                '2025-07-01T00:00:00+00:00','2025-07-01T00:00:00+00:00',
                '2026-01-01T00:00:00+00:00',4,2,1,1,4.0,2.0,1.0,'NEXT_BAR',2.5,
                'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
                'verified_market','','1234567890abcdef'
            );
            INSERT INTO contracts VALUES (
                'LEGACY_1H_V2','crypto_perps','1h',8760,
                'data/exploratory/legacy_1h.parquet','data/holdout/legacy_1h.parquet',
                '2024-01-01T00:00:00+00:00','2025-01-01T00:00:00+00:00',
                '2025-07-01T00:00:00+00:00','2025-07-01T00:00:00+00:00',
                '2026-01-01T00:00:00+00:00',4,4,1,1,4.0,2.0,1.0,'NEXT_BAR',2.5,
                'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb',
                'verified_market','','abcdef1234567890'
            );
            INSERT INTO contract_governance VALUES (
                'LEGACY_4H_V1','LEGACY_CRYPTO_PERPS_1H','',1,'policy',1000.0
            );
            INSERT INTO contract_governance VALUES (
                'LEGACY_1H_V2','LEGACY_CRYPTO_PERPS_1H','',1,'policy',1000.0
            );
            INSERT INTO contract_search_state VALUES ('LEGACY_4H_V1', 5.25, 4.75, 1000.0);
            INSERT INTO hypotheses VALUES (
                'HYP-OLD-1','LEGACY_4H_V1','Legacy Trial','rules_ts',
                'Legacy economic mechanism over twenty characters long.',
                'Legacy friction explanation over twenty characters long.',
                6,'PF>=1.15',NULL,'internal_research','test','strategies/old.py',NULL,
                'ACTIVE',1,1000.0,'{"RUN-OLD-1":1}'
            );
            INSERT INTO trials VALUES (
                'RUN-OLD-1','HYP-OLD-1','LEGACY_4H_V1','old','rules_ts','cfg1','STAGE_3_STRESS',
                'REVISE',0.5,0.2,0.4,1.2,3,5.25,NULL,NULL,0.5,1.05,5.0,10.0,8.0,-0.2,0.5,'old',
                0.1,0.02,0,'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
                'strategies/old.py','rules','','verified_market','{}',0.0,'','legacy_matrix',
                '{}','[]','',1,'',1000.0
            );
            INSERT INTO attempt_receipts VALUES (
                'RUN-OLD-1','HYP-OLD-1','LEGACY_4H_V1',1,'FINALIZED','','','',1000.0,1000.0
            );
            PRAGMA user_version=10;
            """
        )
        conn.executemany(
            "INSERT INTO trial_quarantine (run_id, reason, quarantined_at) VALUES (?, ?, ?)",
            [(r_id, LEGACY_REASON, 1000.0) for r_id in LEGACY_RUNS],
        )
        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 1. Schema v10 -> v11 Migration + Legacy V1 Cross-Cadence Policy Group Debt
# ---------------------------------------------------------------------------

def test_schema_v10_to_v11_migration_and_v1_policy_group_resolution(tmp_path: Path) -> None:
    src_db = tmp_path / "source" / "registry.db"
    dst_db = tmp_path / "migrated" / "registry.db"
    _seed_v10_database(src_db)

    report = rehearse(src_db, dst_db)
    assert report["all_existing_tables_unchanged"] is True
    assert report["idempotent"] is True
    assert report["source_schema"] == 10
    assert report["target_schema"] == SCHEMA_VERSION == 11
    assert "selection_group_keff" in report["new_tables"]
    assert "tier1_sweeps" in report["new_tables"]
    assert "correlated_lineage_links" in report["new_tables"]
    assert "gate_version" in report["added_columns"]["trials"]
    assert "gate_version" in report["added_columns"]["selection_attempts"]
    assert "gate_version" in report["added_columns"]["screen_receipts"]

    reg = ResearchRegistry(dst_db)
    with reg._connect() as conn:
        gv = conn.execute("SELECT gate_version FROM trials WHERE run_id='RUN-OLD-1'").fetchone()[0]
        assert gv == GATE_VERSION_V1

        row = conn.execute(
            "SELECT max_keff_gate, max_noise FROM contract_search_state WHERE contract_id='LEGACY_4H_V1'"
        ).fetchone()
        assert (float(row[0]), float(row[1])) == (5.25, 4.75)

        with pytest.raises(sqlite3.IntegrityError, match="may not be relaxed"):
            conn.execute(
                "UPDATE selection_group_keff SET max_keff_gate=1.0 WHERE group_key='LEGACY_4H_V1'"
            )
        with pytest.raises(sqlite3.IntegrityError, match="cannot be deleted"):
            conn.execute("DELETE FROM selection_group_keff WHERE group_key='LEGACY_4H_V1'")

    # Legacy v1 contract LEGACY_1H_V2 has policy=None in YAML, yet is mapped to
    # LEGACY_CRYPTO_PERPS_1H in contract_governance (group_source='policy').
    # It MUST inherit LEGACY_4H_V1's K_eff floor (5.25) AND Tier-1 sweeps in that policy group!
    c_1h_v1 = _make_contract(
        contract_id="LEGACY_1H_V2",
        frequency="1h",
        bars_per_year=8760,
        data_sha="b" * 64,
        selection_group_id=None,  # authentic legacy v1 contract!
        data_provenance="verified_market",
    )
    keff_floor, noise_floor, fam = reg.prior_search_floor(c_1h_v1)
    assert math.isclose(keff_floor, 5.25)
    assert noise_floor == 0.0
    assert fam == "LEGACY_CRYPTO_PERPS_1H"

    # Record a Tier-1 sweep under LEGACY_4H_V1 / LEGACY_CRYPTO_PERPS_1H and verify
    # LEGACY_1H_V2 sees the full 6.0 Tier-1 K_eff debt across cadences!
    reg.record_tier1_sweep(
        selection_group_id="LEGACY_CRYPTO_PERPS_1H",
        contract_id="LEGACY_4H_V1",
        n_cells=12,
        k_eff_tier1=6.0,
        code_sha256="c" * 64,
        dataset_sha256="a" * 64,
    )
    assert math.isclose(reg.tier1_keff_for_group(c_1h_v1), 6.0)


# ---------------------------------------------------------------------------
# 2. Red-Team #1: -8.17 Bug Trial Cannot Poison DSR / selection_group_keff
# ---------------------------------------------------------------------------

def test_redteam_negative_bug_trial_cannot_poison_v2_dsr() -> None:
    rng = np.random.default_rng(7)
    n_days = 504
    sigma = 0.01
    z = rng.standard_normal(n_days)
    z = (z - z.mean()) / z.std(ddof=1)
    cand = (1.7 / np.sqrt(252)) * sigma + sigma * z
    bugs = [rng.normal(-8.17 * sigma / np.sqrt(252), sigma, size=n_days) for _ in range(3)]

    rep = compute_selection_report(
        cand,
        bugs,
        bars_per_year=252,
        raw_attempt_count=4,
        prior_max_keff=4.0,
        prior_max_noise=4.5,  # poisoned legacy noise floor MUST be ignored
    )
    assert rep["noise_floor_applied"] is False
    assert rep["expected_max_sharpe_noise"] < 1.5
    assert rep["probability"] > 0.70
    assert rep["k_eff_gate"] >= 4.0


# ---------------------------------------------------------------------------
# 3. Red-Team #2: Append-Only Tier-1 Receipts, CLI-Arg Non-Collision, Lease & DSR
# ---------------------------------------------------------------------------

def test_redteam_tier1_sweep_receipts_distinct_cli_args_and_lease(tmp_path: Path) -> None:
    db_path = tmp_path / "registry.db"
    reg = ResearchRegistry(db_path)
    contract = _make_contract("SYNTH_CRYPTO_1D_V1", selection_group_id="GRP_T1")
    reg.register_contract(contract)

    scripts_dir = Path(__file__).resolve().parents[1] / "scripts"
    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))
    import compute_runner

    slice_file = tmp_path / "data_slice.parquet"
    pl.DataFrame({"x": [1.0, 2.0, 3.0]}).write_parquet(slice_file)
    sweep_script = tmp_path / "tier1_sweep.py"
    sweep_script.write_text(
        "import json, os, sys, numpy as np\n"
        "from pathlib import Path\n"
        "seed = int(sys.argv[1])\n"
        "rng = np.random.default_rng(seed)\n"
        "mat = rng.normal(0.0, 0.01, size=(120, 10))\n"
        "out = Path(os.environ['QUANT_OUTPUT_DIR']) / 'sweep_metrics.json'\n"
        "out.write_text(json.dumps({'n_cells': 10, 'returns_matrix': mat.tolist()}))\n",
        encoding="utf-8",
    )
    out_dir = tmp_path / "tier1_out"
    spec1 = compute_runner.JobSpec(
        job_id="tier1-sweep-1",
        command=[sys.executable, str(sweep_script), "11"],
        code_paths=[str(sweep_script.relative_to(tmp_path))],
        dataset_slices=[compute_runner.DatasetSliceSpec("SYNTH_CRYPTO_1D_V1", slice_file)],
        output_dir=str(out_dir),
        n_cells=10,
        registry_db=str(db_path),
    )
    spec2 = compute_runner.JobSpec(
        job_id="tier1-sweep-2",
        command=[sys.executable, str(sweep_script), "22"],  # same script, different CLI arg!
        code_paths=[str(sweep_script.relative_to(tmp_path))],
        dataset_slices=[compute_runner.DatasetSliceSpec("SYNTH_CRYPTO_1D_V1", slice_file)],
        output_dir=str(out_dir),  # same output_dir -> must NOT overwrite receipt 1!
        n_cells=10,
        registry_db=str(db_path),
    )

    r1 = compute_runner.LocalRunner(repo_root=tmp_path).run(spec1)
    r2 = compute_runner.LocalRunner(repo_root=tmp_path).run(spec2)
    assert r1.exit_code == 0 and r2.exit_code == 0
    assert r1.tier1_sweep_receipt is not None and r2.tier1_sweep_receipt is not None
    # Distinct CLI args & job_id MUST produce distinct sweep_ids and distinct O_EXCL files!
    assert r1.tier1_sweep_receipt["sweep_id"] != r2.tier1_sweep_receipt["sweep_id"]
    assert r1.tier1_sweep_receipt["code_sha256"] != r2.tier1_sweep_receipt["code_sha256"]
    assert Path(r1.tier1_sweep_receipt["receipt_path"]).is_file()
    assert Path(r2.tier1_sweep_receipt["receipt_path"]).is_file()
    log_lines = (out_dir / "tier1_sweep_receipts.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(log_lines) == 2

    # Both sweeps accumulate in tier1_keff_for_group (10 + 10 independent cols -> ~16-20 k_eff)
    t1_keff = reg.tier1_keff_for_group(contract)
    assert t1_keff >= 14.0

    # Mutation lease enforcement: holding mutation_lease(db_path) blocks compute_runner DB write
    spec3 = compute_runner.JobSpec(
        job_id="tier1-sweep-busy",
        command=[sys.executable, str(sweep_script), "33"],
        code_paths=[str(sweep_script.relative_to(tmp_path))],
        dataset_slices=[compute_runner.DatasetSliceSpec("SYNTH_CRYPTO_1D_V1", slice_file)],
        output_dir=str(out_dir),
        n_cells=10,
        registry_db=str(db_path),
    )
    with mutation_lease(db_path), pytest.raises(MutationBusy):
        compute_runner.LocalRunner(repo_root=tmp_path).run(spec3)

    # Append-only triggers refuse mutation or deletion of tier1_sweeps
    with reg._connect() as conn:
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            conn.execute("UPDATE tier1_sweeps SET k_eff_tier1=0.0")
        with pytest.raises(sqlite3.IntegrityError, match="cannot be deleted"):
            conn.execute("DELETE FROM tier1_sweeps")

    # Tier-1 sweep debt strictly increases k_eff_gate and lowers DSR
    rng = np.random.default_rng(19)
    cand = rng.normal(1.2 * 0.01 / np.sqrt(365), 0.01, size=500)
    rep_no_t1 = compute_selection_report(cand, [], 365, raw_attempt_count=1, tier1_k_eff=0.0)
    rep_with_t1 = compute_selection_report(cand, [], 365, raw_attempt_count=1, tier1_k_eff=t1_keff)
    assert rep_with_t1["k_eff_gate"] > rep_no_t1["k_eff_gate"] + 13.0
    assert rep_with_t1["probability"] < rep_no_t1["probability"]


# ---------------------------------------------------------------------------
# 4. Red-Team #3: Cross-Cadence Renamed Clone |corr_daily| >= 0.85 Lineage Linking
# ---------------------------------------------------------------------------

def test_redteam_renamed_clone_correlation_enforces_lineage_cap_across_v1_policy_group(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "registry.db"
    reg = ResearchRegistry(db_path)

    # Two legacy v1 contracts sharing one policy selection_group_id in contract_governance!
    c_4h = _make_contract("V1_CRYPTO_4H", frequency="4h", bars_per_year=2190, selection_group_id=None)
    c_1h = _make_contract("V1_CRYPTO_1H", frequency="1h", bars_per_year=8760, selection_group_id=None)
    reg.register_contract(c_4h)
    reg.register_contract(c_1h)
    with reg._connect() as conn:
        conn.execute(
            "INSERT INTO contract_governance VALUES ('V1_CRYPTO_4H','LEGACY_CRYPTO_PERPS_1H','',1,'policy',1.0)"
        )
        conn.execute(
            "INSERT INTO contract_governance VALUES ('V1_CRYPTO_1H','LEGACY_CRYPTO_PERPS_1H','',1,'policy',1.0)"
        )

    reg.register_hypothesis(_make_hypothesis("HYP-ORIG-1", c_4h.contract_id, "strategies/a.py"))
    reg.register_hypothesis(
        _make_hypothesis("HYP-ORIG-2", c_4h.contract_id, "strategies/b.py", parent="HYP-ORIG-1")
    )

    rng = np.random.default_rng(23)
    n_days = 120
    t0 = datetime(2024, 1, 1, tzinfo=UTC)
    stamps = [t0 + timedelta(days=i) for i in range(n_days)]
    base_ret = rng.normal(0.0005, 0.01, size=n_days)

    for idx in range(3):
        for hyp_id, mod in (("HYP-ORIG-1", "strategies/a.py"), ("HYP-ORIG-2", "strategies/b.py")):
            sk = reg.reserve_screen(
                hyp_id, c_4h.contract_id, mod, {"p": idx}, gate_version=GATE_VERSION_V2
            )
            reg.record_selection_attempt(
                hypothesis_id=hyp_id,
                contract_id=c_4h.contract_id,
                kind="standalone_screen",
                stage="STAGE_1_SIGNAL",
                outcome="REJECT",
                strategy_family="rules_ts",
                strategy_module=mod,
                parameters={"p": idx},
                returns=base_ret + rng.normal(0.0, 0.0005, size=n_days),
                timestamps=stamps,
                screen_key=sk,
                simulation_epoch=ENGINE_SIMULATION_EPOCH,
                gate_version=GATE_VERSION_V2,
            )

    assert reg.candidate_budget("HYP-ORIG-1")["lineage_used"] == LINEAGE_CAP

    # Adversary registers clone on sibling v1 contract V1_CRYPTO_1H with NO parent_hypothesis_id
    reg.register_hypothesis(_make_hypothesis("HYP-CLONE-1H", c_1h.contract_id, "strategies/clone.py"))
    sk_clone = reg.reserve_screen(
        "HYP-CLONE-1H", c_1h.contract_id, "strategies/clone.py", {"z": 1}, gate_version=GATE_VERSION_V2
    )
    clone_ret = base_ret + rng.normal(0.0, 0.001, size=n_days)

    from warden_evidence.selection_alignment import utc_ns

    detected = reg.detect_correlated_lineage(
        c_1h, "HYP-CLONE-1H", clone_ret, timestamps_ns=utc_ns(stamps)
    )
    assert detected["exceeded"] is True
    assert detected["merged_lineage_used"] == LINEAGE_CAP + 1
    assert "HYP-ORIG-1" in detected["correlated_hypotheses"]
    assert detected["correlated_hypotheses"]["HYP-ORIG-1"] >= CORR_LINEAGE_THRESHOLD

    reg.record_correlated_lineage_links(
        "HYP-CLONE-1H", detected["correlated_hypotheses"], c_1h.contract_id, evidence_id=sk_clone
    )
    with pytest.raises(HypothesisBudgetExhaustedError, match="lineage"):
        reg.reserve_screen(
            "HYP-CLONE-1H", c_1h.contract_id, "strategies/clone.py", {"z": 2},
            gate_version=GATE_VERSION_V2,
        )


# ---------------------------------------------------------------------------
# 5. Red-Team #4: Ceremony Inversion Full Lifecycle (Screen -> Intent -> Conformance -> Backtest)
# ---------------------------------------------------------------------------

def test_cli_auto_exploratory_flag_removed() -> None:
    parser = warden_cli.build_parser()
    with pytest.raises(SystemExit) as exc1:
        parser.parse_args(
            ["approve-research-intent", "HYP-1", "plan.yaml", "--principal", "agent", "--auto-exploratory"]
        )
    assert exc1.value.code == 2

    with pytest.raises(SystemExit) as exc2:
        parser.parse_args(
            ["record-conformance", "spec.yaml", "rev.yaml", "--principal", "agent", "--auto-exploratory"]
        )
    assert exc2.value.code == 2


def test_ceremony_inversion_end_to_end_screen_to_stage3_single_slot(tmp_path: Path) -> None:
    (tmp_path / "contracts" / "datasets").mkdir(parents=True)
    (tmp_path / "data" / "exploratory").mkdir(parents=True)
    (tmp_path / "strategies").mkdir(parents=True)
    (tmp_path / "experiments").mkdir(parents=True)
    (tmp_path / ".workspace" / "memory").mkdir(parents=True)
    (tmp_path / "docs" / "research-outcomes").mkdir(parents=True)
    (tmp_path / ".workspace" / "memory" / "LESSONS.md").write_text("# Lessons\n\n## Test\nBody.\n")
    (tmp_path / "docs" / "research-outcomes" / "branch-result-index-v1.json").write_text(
        json.dumps({
            "schema_version": 1,
            "source_refs": [{"pr": 1, "commit": "abcdef1"}],
            "outcomes": [],
            "original_unattempted": [],
        }),
        encoding="utf-8",
    )

    rng = np.random.default_rng(101)
    n_days = 420
    t0 = datetime(2023, 6, 1, tzinfo=UTC)
    rows = []
    px = 100.0
    for i in range(n_days):
        ts = t0 + timedelta(days=i)
        ret = 0.0025 + float(rng.normal(0.0, 0.005))
        close = max(1.0, px * (1.0 + ret))
        rows.append({
            "timestamp": ts,
            "asset": "BTCUSDT",
            "open": px,
            "high": max(px, close) * 1.002,
            "low": min(px, close) * 0.998,
            "close": close,
            "volume": 1000.0,
            "funding_rate": 0.0,
        })
        px = close
    panel_path = tmp_path / "data" / "exploratory" / "synth_inv_1d.parquet"
    pl.DataFrame(rows).with_columns(pl.col("timestamp").cast(pl.Datetime("us", "UTC"))).write_parquet(
        panel_path
    )
    data_sha = hashlib.sha256(panel_path.read_bytes()).hexdigest()

    # Use v1 verified_market fixture so resolve_data_requirement returns reuse_signed cleanly
    contract = EvaluationContract(
        contract_id="SYNTH_INV_1D",
        asset_class="crypto_perps",
        frequency="1d",
        bars_per_year=365,
        exploratory_data_path="data/exploratory/synth_inv_1d.parquet",
        holdout_data_path="data/holdout/synth_inv_1d.parquet",
        train_start=datetime(2023, 6, 1, tzinfo=UTC),
        val_start=datetime(2024, 1, 1, tzinfo=UTC),
        val_end=datetime(2024, 7, 20, tzinfo=UTC),
        holdout_start=datetime(2024, 7, 25, tzinfo=UTC),
        holdout_end=datetime(2025, 1, 1, tzinfo=UTC),
        n_folds=4,
        label_horizon_bars=1,
        embargo_bars=1,
        execution_delay_bars=1,
        taker_fee_bps=1.0,
        slippage_bps=1.0,
        funding_bps_per_8h=0.0,
        execution_mode="NEXT_BAR",
        data_snapshot_sha256=data_sha,
        data_provenance="verified_market",
    )
    (tmp_path / "contracts" / "synth_inv_1d.yaml").write_text(
        yaml.safe_dump(contract.to_dict(), sort_keys=False), encoding="utf-8"
    )
    (tmp_path / "contracts" / "datasets" / "SYNTH_INV_1D.json").write_text(
        json.dumps({
            "contract_id": "SYNTH_INV_1D",
            "path": "data/exploratory/synth_inv_1d.parquet",
            "sha256": data_sha,
            "provenance": "verified_market",
            "source": "test_fixture",
            "price_basis": "ohlcv_funding",
            "dataset": {
                "assets": ["BTCUSDT"],
                "first_bar": "2023-06-01T00:00:00+00:00",
                "last_bar": "2024-07-24T00:00:00+00:00",
                "price_basis": "ohlcv_funding",
            },
        }),
        encoding="utf-8",
    )

    strat_path = tmp_path / "strategies" / "steady_long_1d.py"
    strat_path.write_text(
        "from ml4t.backtest import Strategy\n"
        "from warden.params_model import ParamsModel\n"
        "from warden.rebalancer import rebalance_cash_weights\n\n"
        "class SteadyParams(ParamsModel):\n"
        "    pass\n\n"
        "params_model = SteadyParams\n\n"
        "class _SteadyRuntime(Strategy):\n"
        "    def __init__(self, contract):\n"
        "        self.contract = contract\n"
        "    def on_data(self, timestamp, data, context, broker):\n"
        "        if 'BTCUSDT' in data and not broker.positions:\n"
        "            rebalance_cash_weights(broker, self.contract, {'BTCUSDT': 0.8})\n\n"
        "def required_symbols(params):\n"
        "    return ['BTCUSDT']\n\n"
        "def configure_strategy(contract, params):\n"
        "    return _SteadyRuntime(contract)\n",
        encoding="utf-8",
    )

    spec_doc = {
        "contract_id": "SYNTH_INV_1D",
        "hypothesis_id": "HYP-INV-1",
        "strategy_name": "steady_long",
        "strategy_family": "rules_ts",
        "strategy_module": "strategies/steady_long_1d.py",
        "model_type": "rules",
        "parameters": {},
    }
    spec_path = tmp_path / "experiments" / "steady_spec.yaml"
    spec_path.write_text(yaml.safe_dump(spec_doc), encoding="utf-8")

    reg = ResearchRegistry(tmp_path / "registry.db")
    reg.register_contract(contract)
    reg.register_hypothesis(_make_hypothesis("HYP-INV-1", "SYNTH_INV_1D", "strategies/steady_long_1d.py"))
    runner = ExperimentRunner(registry=reg, repo_root=tmp_path, require_behaviour_evidence=False)

    # 1. Stage 1 exploratory screen succeeds in ONE call WITHOUT research_intent or conformance
    s1 = runner.run_stage1_screen(spec_path)
    assert s1.passed is True
    assert reg.candidate_budget("HYP-INV-1")["used"] == 1

    # 2. Stage 3 (run_spec) FAILS CLOSED without approved intent & independent conformance
    with pytest.raises(ValueError, match="Missing or changed approved research intent"):
        runner.run_spec(spec_path)

    # 3. Positive promotion path: approve_research_intent -> describe -> record_conformance -> run_spec
    plan = {
        "author": "strategy-author",
        "thesis": "Steady positive trend continuation on synthetic daily BTC.",
        "strategy_module": "strategies/steady_long_1d.py",
        "data_requirement": {
            "asset_class": "crypto_perps",
            "symbols": ["BTCUSDT"],
            "frequency": "1d",
            "min_start": "2023-06-01T00:00:00Z",
            "price_basis": "ohlcv_funding",
            "execution_mode": "NEXT_BAR",
        },
        "purpose": "absolute",
        "evaluation_criteria": "Reject unless v2 Stage 1 and Stage 3 gates clear.",
        "allowed_revisions": {},
    }
    intent_sha = runner.approve_research_intent("HYP-INV-1", plan, "human-principal")
    spec_path.write_text(
        yaml.safe_dump({**spec_doc, "research_intent_sha256": intent_sha}), encoding="utf-8"
    )
    desc = runner.describe_candidate_intent(spec_path)
    review = {
        "binding_sha256": desc["binding_sha256"],
        "verdict": "PASS",
        "reviewer": "independent-reviewer",
        "evidence": "Verified implementation faithfully matches frozen thesis and parameters.",
        "novelty": {
            "snapshot_sha256": desc["prior_memory"]["snapshot_sha256"],
            "lessons_disposition": "Reviewed prior lessons; no contradictory falsification applies here.",
            "search_disposition": "Reviewed canonical catalog and branch index; first candidate in lineage.",
            "relationships": {
                "HYP-INV-1": {
                    "relation": "RELATED",
                    "mechanism": "Same steady long trend mechanism advancing from its Stage 1 PASS.",
                    "signal": "Identical signal module and parameters verified in Stage 1.",
                    "universe": "Identical BTCUSDT daily universe on SYNTH_INV_1D.",
                    "outcome_disposition": "Stage 1 v2 PASS screen is absorbed into this Stage 3 candidate slot.",
                }
            },
        },
    }
    runner.record_conformance_review(spec_path, review, "human-principal")

    # Stage 3 runs cleanly, absorbs Stage 1 PASS screen, and charges ONLY 1 candidate slot total!
    res = runner.run_spec(spec_path)
    assert res.gate_version == GATE_VERSION_V2
    assert reg.candidate_budget("HYP-INV-1")["used"] == 1
    diag = json.loads(res.diagnostics_json)
    assert diag["selection"]["alignment"]["frequency"] == "utc_day"
    assert math.isclose(diag["selection"]["bars_per_year_used"], 365.0)

    with reg._connect() as conn:
        ops = dict(
            conn.execute(
                "SELECT kind, operation_id FROM candidate_operations WHERE candidate_id=?",
                (desc["candidate_id"],),
            ).fetchall()
        )
        assert set(ops) == {"screen", "trial"}
        assert ops["trial"] == res.run_id

    # 4. A REJECTED v2 screen or drifted data_sha256 MUST still refuse approve_research_intent
    reg.register_hypothesis(
        _make_hypothesis("HYP-REJ-1", "SYNTH_INV_1D", "strategies/steady_long_1d.py", parent="HYP-INV-1")
    )
    sk_rej = reg.reserve_screen(
        "HYP-REJ-1", "SYNTH_INV_1D", "strategies/steady_long_1d.py", {},
        data_sha, gate_version=GATE_VERSION_V2, strategy_code_sha256="b" * 64,
    )
    reg.record_selection_attempt(
        hypothesis_id="HYP-REJ-1",
        contract_id="SYNTH_INV_1D",
        kind="standalone_screen",
        stage="STAGE_1_SIGNAL",
        outcome="REJECT",
        strategy_family="rules_ts",
        strategy_module="strategies/steady_long_1d.py",
        parameters={},
        screen_key=sk_rej,
        simulation_epoch=ENGINE_SIMULATION_EPOCH,
        gate_version=GATE_VERSION_V2,
    )
    with pytest.raises(ValueError, match="Cannot approve research intent after prior attempts"):
        runner.approve_research_intent("HYP-REJ-1", plan, "human-principal")


def test_active_book_return_streams_returns_candidate_and_promoted_peers(tmp_path: Path) -> None:
    reg = ResearchRegistry(tmp_path / "registry.db")
    contract = _make_contract("SYNTH_BOOK_1D", selection_group_id="GRP_BOOK")
    reg.register_contract(contract)
    reg.register_hypothesis(_make_hypothesis("HYP-P1", contract.contract_id))
    reg.register_hypothesis(_make_hypothesis("HYP-P2", contract.contract_id))

    ret = np.linspace(0.001, 0.002, 40)
    t_num = reg.register_trial_start("HYP-P1", "RUN-P1")
    res = ExperimentResult(
        "RUN-P1", "HYP-P1", contract.contract_id, "p1", "rules_ts", "cfg1",
        "STAGE_3_STRESS", "CANDIDATE_FOR_QUALIFICATION", 1.5, 1.3, 0.9, 0.2,
        1, 1.0, None, None, 0.55, 1.4, 5.0, 10.0, 20.0, 0.8, 0.85, "ok",
        0.7, 0.02, 0, contract.data_snapshot_sha256, "strategies/p1.py", "rules",
        "", "synthetic", "{}", 1.0, "c" * 64, ENGINE_SIMULATION_EPOCH, GATE_VERSION_V2,
    )
    reg.record_trial(res, {"a": 1}, ret, trial_number=t_num)

    peers = reg.active_book_return_streams(contract, exclude_run_id="RUN-OTHER")
    assert len(peers) == 1
    assert peers[0]["run_id"] == "RUN-P1"
    assert reg.active_book_return_streams(contract, exclude_run_id="RUN-P1") == []
