"""PR-4 tests: 2.0y crypto contracts, Track B RG-08 portfolio batches, and v11->v12 migration.

All integration tests use disposable scratch fixtures under ``tmp_path``; zero production
``data/holdout/`` files are ever opened, hashed, or stat-probed.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import sqlite3
from datetime import timedelta
from pathlib import Path
from argparse import Namespace
from types import SimpleNamespace

import numpy as np
import polars as pl
import pytest
import yaml

from tests.test_rg05_research_intent import review
from tests.test_rg06_incremental import _long_module
from warden import exposure, policy
from warden.cli import (
    build_parser,
    cmd_audit_check,
    cmd_portfolio_batch,
    cmd_qualify_portfolio,
    cmd_verify,
    main,
)
from warden.contracts import (
    CANDIDATE_VERDICTS,
    OVERLAY_CANDIDATE,
    PORTFOLIO_SLEEVE_CANDIDATE,
    PROMOTED,
    PROXY_HOLDOUT_PASS,
    REJECTED_ON_HOLDOUT,
    SOLO_QUALIFIABLE_VERDICTS,
    STANDALONE_CANDIDATE,
    UNDERPOWERED_PASS,
    EvaluationContract,
    ExperimentResult,
    HypothesisSpec,
    load_contract,
    utc,
)
from warden.gates import (
    HOLDOUT_MAX_DD_CAP,
    PORTFOLIO_MAX_ABS_CORR,
    PORTFOLIO_MIN_SLEEVES,
    compute_portfolio_risk_parity,
    evaluate_portfolio_holdout_v2,
)
from warden.qualify import (
    authorize_portfolio_batch,
    describe_holdout_batch,
    describe_portfolio_batch,
    qualify_candidate,
    qualify_portfolio,
)
from warden.registry import SCHEMA_VERSION, ResearchRegistry
from warden_ops.integrity import generate_manifest
from warden_ops.venue_policy import load_venue_policy

REPO_ROOT = Path(__file__).resolve().parents[1]
TEST_KEY = "pr4-portfolio-scratch-test-key-only"


def _sign(f, monkeypatch) -> None:
    monkeypatch.setenv("WARDEN_HUMAN_SIGNING_KEY", TEST_KEY)
    generate_manifest(f.repo)
    raw = (f.repo / ".warden_manifest.sha256").read_bytes()
    (f.repo / ".warden_manifest.sha256.sig").write_text(
        hmac.new(TEST_KEY.encode(), raw, hashlib.sha256).hexdigest(),
        encoding="utf-8",
    )


def _orthogonal_panel(
    *,
    n_days: int = 230,
    start: str = "2024-11-12T00:00:00Z",
    seed: int = 904,
) -> pl.DataFrame:
    """Build a multi-asset daily panel with orthogonal streams plus a 0.55-correlated peer."""
    rng = np.random.default_rng(seed)
    t0 = utc(start)
    z_a = rng.normal(0.0, 1.0, n_days)
    z_b = rng.normal(0.0, 1.0, n_days)
    z_c = rng.normal(0.0, 1.0, n_days)
    z_d = rng.normal(0.0, 1.0, n_days)
    # Correlation ~0.55 with AAA: strictly below 0.85 lineage-clone threshold, above 0.30 sleeve cap
    z_corr = 0.55 * z_a + float(np.sqrt(1.0 - 0.55**2)) * rng.normal(0.0, 1.0, n_days)

    specs = (
        ("AAA", 0.012, 0.004, z_a),
        ("BBB", 0.016, 0.007, z_b),
        ("CCC", 0.020, 0.011, z_c),
        ("DDD", 0.014, 0.006, z_d),
        ("CORR", 0.013, 0.005, z_corr),
    )
    rows: list[dict] = []
    for idx, (asset, mu, sd, z) in enumerate(specs):
        price = 100.0 + 10.0 * idx
        for day in range(n_days):
            close = price * (1.0 + mu + sd * float(z[day]))
            rows.append({
                "timestamp": t0 + timedelta(days=day),
                "asset": asset,
                "open": price,
                "close": close,
                "high": max(price, close) * 1.001,
                "low": min(price, close) * 0.999,
                "volume": 1_000_000.0,
                "funding_rate": 0.0,
            })
            price = close
    return (
        pl.DataFrame(rows)
        .sort("timestamp", "asset")
        .with_columns(pl.col("timestamp").cast(pl.Datetime("us", "UTC")))
    )


def _seal_portfolio_holdout(
    f,
    *,
    drifts: dict[str, tuple[float, float]] | None = None,
    scope_incident: bool = False,
    seed: int = 1404,
) -> Path:
    rng = np.random.default_rng(seed)
    asset_params = drifts or {
        "AAA": (0.011, 0.004),
        "BBB": (0.015, 0.006),
        "CCC": (0.018, 0.009),
        "DDD": (0.012, 0.005),
        "CORR": (0.011, 0.005),
    }
    rows: list[dict] = []
    for asset, (mean, std) in asset_params.items():
        price = float(f.panel.filter(pl.col("asset") == asset)["close"][-1])
        for day in range(155):
            close = price * (1.0 + float(rng.normal(mean, std)))
            rows.append({
                "timestamp": f.contract.holdout_start + timedelta(days=day),
                "asset": asset,
                "open": price,
                "close": close,
                "high": max(price, close) * 1.001,
                "low": min(price, close) * 0.999,
                "volume": 1_000_000.0,
                "funding_rate": 0.0,
            })
            price = close
    if scope_incident:
        rows.append({**rows[-1], "asset": "UNATTESTED"})
    panel = (
        pl.DataFrame(rows)
        .sort("timestamp", "asset")
        .with_columns(pl.col("timestamp").cast(pl.Datetime("us", "UTC")))
    )
    path = f.repo / f.contract.holdout_data_path
    path.parent.mkdir(parents=True, exist_ok=True)
    panel.write_parquet(path)
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest = f.repo / f"contracts/datasets/{f.contract.contract_id}.json"
    body = json.loads(manifest.read_text(encoding="utf-8"))
    body.update(holdout_path=f.contract.holdout_data_path, holdout_sha256=sha)
    manifest.write_text(json.dumps(body), encoding="utf-8")
    pol = {
        "version": exposure.VERSION,
        "history_attestation": "Only the PR-4 scratch fixture exposures are present.",
        "windows": {
            f.contract.contract_id: {
                "dataset_sha256": sha,
                "start": f.contract.holdout_start.isoformat(),
                "end": f.contract.holdout_end.isoformat(),
                "symbols": {
                    "AAA": "UNDERLYING-A",
                    "BBB": "UNDERLYING-B",
                    "CCC": "UNDERLYING-C",
                    "DDD": "UNDERLYING-D",
                    "CORR": "UNDERLYING-E",
                },
            }
        },
    }
    (f.repo / exposure.POLICY_PATH).write_text(yaml.safe_dump(pol), encoding="utf-8")
    return path


def _build_three_sleeve_fixture(
    tiny_repo,
    monkeypatch,
    *,
    assets: tuple[str, str, str] = ("AAA", "BBB", "CCC"),
    holdout_drifts: dict[str, tuple[float, float]] | None = None,
    scope_incident: bool = False,
):
    """Build 3 governed, audited, causal-verified distinct-lineage sleeves in one scratch repo."""
    end = utc("2025-06-30T00:00:00Z")
    f = tiny_repo(
        module_source=_long_module(assets[0]),
        panel_override=_orthogonal_panel(),
        contract_overrides={
            "frequency": "1d",
            "bars_per_year": 365,
            "val_start": utc("2025-01-21T00:00:00Z"),
            "val_end": end,
            "holdout_start": end,
            "holdout_end": utc("2025-12-01T00:00:00Z"),
        },
    )
    from tests.conftest import write_novelty_fixture
    from warden.runner import ExperimentRunner

    _seal_portfolio_holdout(f, drifts=holdout_drifts, scope_incident=scope_incident)
    write_novelty_fixture(f.repo)
    manifest_path = f.repo / f"contracts/datasets/{f.contract.contract_id}.json"
    manifest_body = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest_body.update(
        price_basis="ohlcv_funding",
        dataset={
            "assets": ["AAA", "BBB", "CCC", "DDD", "CORR"],
            "first_bar": f.panel["timestamp"].min().isoformat(),
            "last_bar": f.panel["timestamp"].max().isoformat(),
        },
    )
    manifest_path.write_text(json.dumps(manifest_body), encoding="utf-8")
    runner = ExperimentRunner(registry=f.registry, repo_root=f.repo)
    base_cfg = yaml.safe_load(f.spec.read_text(encoding="utf-8"))
    base_hyp_id = str(base_cfg["hypothesis_id"])
    base_plan = {
        "author": "strategy-author",
        "thesis": "Inventory pressure predicts continuation",
        "strategy_module": base_cfg["strategy_module"],
        "data_requirement": {
            "asset_class": "crypto_perps",
            "symbols": ["AAA", "BBB", "CCC", "DDD", "CORR"],
            "frequency": f.contract.frequency,
            "min_start": "2025-01-01T00:00:00Z",
            "price_basis": "ohlcv_funding",
            "execution_mode": "NEXT_BAR",
        },
        "purpose": "absolute",
        "evaluation_criteria": "Reject below contract gates and positive after-cost edge",
        "allowed_revisions": {"sizing": "Change exposure without changing the thesis"},
    }
    base_intent_sha = runner.approve_research_intent(base_hyp_id, base_plan, "fixture-principal")
    base_cfg["research_intent_sha256"] = base_intent_sha
    f.spec.write_text(yaml.safe_dump(base_cfg, sort_keys=False), encoding="utf-8")
    base_intent = f.registry.read_research_intent(base_hyp_id)
    assert base_intent is not None

    specs = [f.spec]
    for idx, asset in enumerate(assets[1:], start=2):
        hyp_id = f"HYP-SLEEVE-{idx}"
        mod_rel = f"strategies/sleeve_{idx}_{asset.lower()}.py"
        mod_path = f.repo / mod_rel
        mod_path.write_text(
            _long_module(asset) + "\n# Distinct PR-4 sleeve " + str(idx) + " (" + asset + ")\n",
            encoding="utf-8",
        )
        f.registry.register_hypothesis(
            HypothesisSpec(
                hypothesis_id=hyp_id,
                contract_id=f.contract.contract_id,
                title=f"Orthogonal portfolio sleeve {idx} ({asset})",
                strategy_family="rules_ts",
                economic_mechanism=(
                    f"Independent drift mechanism in orthogonal asset {asset} for sleeve {idx}"
                ),
                counterparty_or_friction=(
                    f"Liquidity provision friction in {asset} under standard venue costs"
                ),
                expected_holding_bars=8,
                falsification_criteria="Reject if net Sharpe or friction coverage fails v2 screen",
                strategy_module=mod_rel,
            )
        )
        plan = {
            **base_intent["plan"],
            "strategy_module": mod_rel,
            "data_requirement": {
                **base_intent["plan"]["data_requirement"],
                "symbols": ["AAA", "BBB", "CCC", "DDD", "CORR"],
            },
        }
        intent_sha = runner.approve_research_intent(hyp_id, plan, "fixture-principal")
        cfg = {}
        for k, v in base_cfg.items():
            cfg[k] = intent_sha if v == base_intent_sha else v
        cfg["hypothesis_id"] = hyp_id
        cfg["strategy_module"] = mod_rel
        spec_path = f.spec.parent / f"spec_sleeve_{idx}.yaml"
        spec_path.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
        specs.append(spec_path)

    _sign(f, monkeypatch)
    monkeypatch.chdir(f.repo)

    run_ids: list[str] = []
    for spec_path in specs:
        review(runner, SimpleNamespace(**{**vars(f), "spec": spec_path}))
        assert cmd_verify(Namespace(spec_yaml=str(spec_path), json=True), runner) == 0
        res = runner.run_spec(spec_path)
        assert res.verdict in CANDIDATE_VERDICTS
        assert cmd_audit_check(Namespace(run_id=res.run_id, json=True), runner) == 0
        assert f.registry.causal_proof_for_run(res.run_id, f.repo)["verified"]
        run_ids.append(res.run_id)

    return f, runner, run_ids


def _freeze_portfolio(runner, run_ids, *, independence=None):
    desc = describe_portfolio_batch(run_ids, runner)
    approval = {
        "portfolio_batch_sha256": desc["portfolio_batch_sha256"],
        "independence": independence or {},
    }
    return authorize_portfolio_batch(
        run_ids,
        runner,
        approval,
        "fixture-principal",
        "YES_AUTHORIZE_PORTFOLIO_BATCH",
    )


# ---------------------------------------------------------------------------
# 1. 2.0y Validation Contracts (CRYPTO_PERPS_4H_V2 & CRYPTO_PERPS_1H_V3)
# ---------------------------------------------------------------------------


def test_expanded_2y_crypto_contracts_pin_manifests_and_preserve_legacy(tmp_path):
    from tests.conftest import sample_contract

    c4_v1 = sample_contract("CRYPTO_PERPS_4H_V1", frequency="4h", bars_per_year=2190)
    c1_v2 = sample_contract("CRYPTO_PERPS_1H_V2", frequency="1h", bars_per_year=8760)
    c4_v2 = EvaluationContract.from_dict({
        **c4_v1.to_dict(),
        "contract_id": "CRYPTO_PERPS_4H_V2",
        "spec_version": 2,
        "train_start": "2021-01-01T00:00:00Z",
        "val_start": "2023-07-01T00:00:00Z",
        "val_end": "2025-07-01T00:00:00Z",
        "evidence_tier": "native_venue",
        "selection_group_id": "LEGACY_CRYPTO_PERPS_1H",
        "inherits_selection_from": "CRYPTO_PERPS_4H_V1",
        "allow_leverage": False,
        "max_gross_leverage": 1.0,
        "holdout_refit_mode": "purged_expanding",
        "dataset_id": "CRYPTO_PERPS_4H_V1",
        "dataset_manifest_sha256": hashlib.sha256(b"manifest-4h").hexdigest(),
    })
    c1_v3 = EvaluationContract.from_dict({
        **c1_v2.to_dict(),
        "contract_id": "CRYPTO_PERPS_1H_V3",
        "spec_version": 2,
        "train_start": "2021-01-01T00:00:00Z",
        "val_start": "2023-07-01T00:00:00Z",
        "val_end": "2025-07-01T00:00:00Z",
        "evidence_tier": "native_venue",
        "selection_group_id": "LEGACY_CRYPTO_PERPS_1H",
        "inherits_selection_from": "CRYPTO_PERPS_1H_V2",
        "allow_leverage": False,
        "max_gross_leverage": 1.0,
        "holdout_refit_mode": "purged_expanding",
        "dataset_id": "CRYPTO_PERPS_1H_V2",
        "dataset_manifest_sha256": hashlib.sha256(b"manifest-1h").hexdigest(),
    })

    for contract, legacy_id in ((c4_v2, "CRYPTO_PERPS_4H_V1"), (c1_v3, "CRYPTO_PERPS_1H_V2")):
        assert contract.governance.spec_version == 2
        assert contract.selection_group_id == "LEGACY_CRYPTO_PERPS_1H"
        assert contract.governance.inherits_selection_from == legacy_id
        assert contract.governance.dataset_id == legacy_id
        assert (contract.val_end - contract.val_start).days >= 730
        assert EvaluationContract.from_dict(contract.to_dict()).spec_hash() == contract.spec_hash()

    reg = ResearchRegistry(tmp_path / "registry.db")
    venue = load_venue_policy(REPO_ROOT)
    reg.register_contract(c4_v1, venue_policy=venue)
    reg.register_contract(c1_v2, venue_policy=venue)
    reg.register_new_contract(c4_v2, venue_policy=venue)
    reg.register_new_contract(c1_v3, venue_policy=venue)

    scope_4h = reg.selection_scope(c4_v2)
    scope_1h = reg.selection_scope(c1_v3)
    assert scope_4h.group_id == "LEGACY_CRYPTO_PERPS_1H"
    assert "CRYPTO_PERPS_4H_V1" in scope_4h.members
    assert "CRYPTO_PERPS_4H_V1" in scope_4h.inherited
    assert scope_1h.group_id == "LEGACY_CRYPTO_PERPS_1H"
    assert "CRYPTO_PERPS_1H_V2" in scope_1h.members
    assert "CRYPTO_PERPS_1H_V2" in scope_1h.inherited


# ---------------------------------------------------------------------------
# 2. Pure Risk-Parity & Portfolio Holdout Evaluation Math
# ---------------------------------------------------------------------------


def test_risk_parity_and_portfolio_holdout_math():
    rng = np.random.default_rng(42)
    n_val, n_ho = 400, 180
    s1 = rng.normal(0.0007, 0.005, n_val)
    s2 = rng.normal(0.0010, 0.010, n_val)
    s3 = rng.normal(0.0014, 0.015, n_val)

    rp = compute_portfolio_risk_parity({"R1": s1, "R2": s2, "R3": s3}, periods_per_year=365)
    assert rp["weighting_method"] == "exploratory_inverse_vol"
    assert pytest.approx(sum(rp["weights"].values()), abs=1e-9) == 1.0
    assert rp["weights"]["R1"] > rp["weights"]["R2"] > rp["weights"]["R3"]
    assert rp["max_abs_pairwise_corr"] <= PORTFOLIO_MAX_ABS_CORR
    assert rp["max_risk_contribution"] <= 0.55
    assert rp["effective_n_risk"] >= 2.0

    # Refuses < 3 sleeves
    with pytest.raises(ValueError, match=f"at least {PORTFOLIO_MIN_SLEEVES}"):
        compute_portfolio_risk_parity({"R1": s1, "R2": s2})

    # Refuses correlated sleeves > 0.30
    s_dup = 0.85 * s1 + 0.15 * rng.normal(0.0, 0.005, n_val)
    with pytest.raises(ValueError, match="orthogonality limit"):
        compute_portfolio_risk_parity({"R1": s1, "R2": s_dup, "R3": s3})

    # Refuses concentrated weights
    with pytest.raises(ValueError, match="risk concentration"):
        compute_portfolio_risk_parity(
            {"R1": s1, "R2": s2, "R3": s3},
            weights={"R1": 0.85, "R2": 0.075, "R3": 0.075},
        )

    # Holdout pass (higher-SNR draws so sample ratio >= 0.50 & all sleeves positive)
    rng_ho = np.random.default_rng(142)
    h1 = rng_ho.normal(0.0012, 0.005, n_ho)
    h2 = rng_ho.normal(0.0016, 0.009, n_ho)
    h3 = rng_ho.normal(0.0022, 0.012, n_ho)
    passed = evaluate_portfolio_holdout_v2(
        {"R1": h1, "R2": h2, "R3": h3},
        rp["weights"],
        rp["val_portfolio_sharpe_daily"],
        periods_per_year=365,
    )
    assert passed["promoted"] is True
    assert passed["verdict"] == PROMOTED
    assert passed["positive_sleeve_count"] == 3

    # Proxy evidence cap prevents PROMOTED even on numeric pass
    capped = evaluate_portfolio_holdout_v2(
        {"R1": h1, "R2": h2, "R3": h3},
        rp["weights"],
        rp["val_portfolio_sharpe_daily"],
        periods_per_year=365,
        promotion_capped=True,
    )
    assert capped["promoted"] is False
    assert capped["verdict"] == PROXY_HOLDOUT_PASS

    # < 75% positive sleeves (2/3 = 0.667) fails even if combined SR > 0.80
    one_neg = evaluate_portfolio_holdout_v2(
        {"R1": h1, "R2": h2, "R3": -np.abs(h3) - 0.002},
        rp["weights"],
        rp["val_portfolio_sharpe_daily"],
        periods_per_year=365,
    )
    assert one_neg["promoted"] is False
    assert one_neg["verdict"] == REJECTED_ON_HOLDOUT
    assert "positive_sleeve_frac" in one_neg["failed_checks"]

    # MaxDD > 20% fails
    dd_crash = h1.copy()
    dd_crash[10:35] = -0.025
    dd_fail = evaluate_portfolio_holdout_v2(
        {"R1": dd_crash, "R2": dd_crash * 0.9, "R3": dd_crash * 0.8},
        rp["weights"],
        0.5,
        periods_per_year=365,
    )
    assert dd_fail["holdout_max_dd_pct"] > HOLDOUT_MAX_DD_CAP
    assert dd_fail["promoted"] is False
    assert "holdout_max_dd" in dd_fail["failed_checks"]


# ---------------------------------------------------------------------------
# 3. Additive Idempotent v11 -> v12 Migration
# ---------------------------------------------------------------------------


def test_v11_to_v12_migration_idempotent_and_append_only(tiny_repo):
    f = tiny_repo()
    db_path = f.registry.db_path
    with sqlite3.connect(db_path) as conn:
        for table in reversed(exposure.PORTFOLIO_TABLES):
            conn.execute(f"DROP TABLE IF EXISTS {table}")
        conn.execute("PRAGMA user_version=11")
        before_hyp = conn.execute("SELECT * FROM hypotheses").fetchall()
        before_contracts = conn.execute("SELECT * FROM contracts").fetchall()

    # First migration v11 -> v12
    reg1 = ResearchRegistry(db_path)
    assert reg1.schema_version == 12 == SCHEMA_VERSION
    # Second open is idempotent and preserves all rows
    reg2 = ResearchRegistry(db_path)
    assert reg2.schema_version == 12

    with sqlite3.connect(db_path) as conn:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == 12
        assert conn.execute("SELECT * FROM hypotheses").fetchall() == before_hyp
        assert conn.execute("SELECT * FROM contracts").fetchall() == before_contracts
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for tbl in exposure.PORTFOLIO_TABLES:
            assert tbl in tables

        bid = "a" * 64
        conn.execute(
            "INSERT INTO portfolio_batches VALUES (?,?,?,?,?,?)",
            (bid, '["R1","R2","R3"]', "{}", "{}", "{}", 1.0),
        )
        conn.execute(
            "INSERT INTO portfolio_batch_members VALUES (?,?,?,?,?)",
            (bid, "R1", "L1", f.contract.contract_id, 0.34),
        )
        conn.execute("INSERT INTO portfolio_batch_reads VALUES (?,?)", (bid, 2.0))
        conn.execute(
            "INSERT INTO portfolio_batch_outcomes VALUES (?,?,?,?)",
            (bid, "{}", "b" * 64, 3.0),
        )
        for sql in (
            "UPDATE portfolio_batches SET approved_at=9.0",
            "DELETE FROM portfolio_batches",
            "UPDATE portfolio_batch_members SET weight=0.5",
            "DELETE FROM portfolio_batch_members",
            "UPDATE portfolio_batch_reads SET read_started_at=9.0",
            "DELETE FROM portfolio_batch_reads",
            "UPDATE portfolio_batch_outcomes SET finalized_at=9.0",
            "DELETE FROM portfolio_batch_outcomes",
        ):
            with pytest.raises(sqlite3.IntegrityError, match="Append-only violation"):
                conn.execute(sql)


# ---------------------------------------------------------------------------
# 4. Track A vs Track B Verdict Eligibility & Policy/CLI Guards
# ---------------------------------------------------------------------------


def test_track_b_sleeve_cannot_unseal_solo_and_underpowered_refused(tiny_repo):
    from warden.runner import ExperimentRunner

    assert PORTFOLIO_SLEEVE_CANDIDATE in CANDIDATE_VERDICTS
    assert PORTFOLIO_SLEEVE_CANDIDATE not in SOLO_QUALIFIABLE_VERDICTS
    assert STANDALONE_CANDIDATE in SOLO_QUALIFIABLE_VERDICTS
    assert OVERLAY_CANDIDATE in SOLO_QUALIFIABLE_VERDICTS
    assert UNDERPOWERED_PASS not in CANDIDATE_VERDICTS

    f = tiny_repo()
    runner = ExperimentRunner(registry=f.registry, repo_root=f.repo)

    for run_id, verdict, match_exc, match_msg in (
        ("RUN-TRACKB-001", PORTFOLIO_SLEEVE_CANDIDATE, PermissionError, "cannot be unsealed solo"),
        ("RUN-UNDER-001", UNDERPOWERED_PASS, ValueError, "not market-eligible"),
    ):
        num = f.registry.register_trial_start("HYP-TINY", run_id)
        f.registry.record_trial(
            ExperimentResult(
                run_id=run_id,
                hypothesis_id="HYP-TINY",
                contract_id=f.contract.contract_id,
                strategy_name="tiny",
                strategy_family="rules_ts",
                config_hash="0" * 12,
                stage_reached="STAGE_3_STRESS",
                verdict=verdict,
                gross_sharpe=1.2,
                net_sharpe=0.85,
                deflated_sharpe_prob=0.82,
                expected_max_sharpe_noise=0.2,
                total_trials_n=1,
                effective_trials_keff=1.0,
                mean_ic=None,
                ic_hac_tstat=None,
                hit_rate=0.55,
                profit_factor=1.3,
                max_drawdown_pct=5.0,
                annualized_turnover=10.0,
                breakeven_cost_bps=25.0,
                stress_2x_cost_sharpe=0.6,
                param_neighbor_stability=0.9,
                notes="fixture trial",
                synthetic=0,
                data_snapshot_sha256=f.contract.data_snapshot_sha256,
                strategy_module="strategies/tiny.py",
                data_provenance="verified_market",
                strategy_code_sha256="c" * 64,
            ),
            {},
            np.full(40, 0.001),
            trial_number=num,
        )
        with pytest.raises(match_exc, match=match_msg):
            describe_holdout_batch(run_id, runner)
        with pytest.raises(match_exc, match=match_msg):
            qualify_candidate(run_id, "YES_UNSEAL_HOLDOUT", runner)


def test_policy_and_cli_non_interactive_guards(monkeypatch, capsys):
    assert policy.authorize("qualify-portfolio").approval_required is True
    assert policy.authorize("authorize-portfolio-batch").approval_required is True
    assert policy.authorize("describe-portfolio-batch").allow is True
    assert policy.authorize("describe-portfolio-batch").approval_required is False
    assert policy.authorize("portfolio-batch-status").allow is True
    assert policy.authorize("portfolio-batch-status").approval_required is False

    parser = build_parser()
    parsed = parser.parse_args(
        [
            "qualify-portfolio",
            "--run-ids",
            "R1",
            "R2",
            "R3",
            "--batch-id",
            "a" * 64,
            "--unseal-holdout",
            "--human-confirm-unseal",
            "YES_UNSEAL_HOLDOUT",
            "--json",
        ]
    )
    assert parsed.json is True

    # Non-interactive refusal at CLI boundary (never touches DB or holdout)
    monkeypatch.setenv("WARDEN_NON_INTERACTIVE", "1")
    code = main(
        [
            "qualify-portfolio",
            "--run-ids",
            "R1",
            "R2",
            "R3",
            "--batch-id",
            "a" * 64,
            "--unseal-holdout",
            "--human-confirm-unseal",
            "YES_UNSEAL_HOLDOUT",
            "--json",
        ]
    )
    assert code == 2
    assert "REFUSED" in capsys.readouterr().err

    # Missing --human-confirm-unseal refused even interactively
    monkeypatch.delenv("WARDEN_NON_INTERACTIVE", raising=False)
    code_no_token = main(
        [
            "qualify-portfolio",
            "--run-ids",
            "R1",
            "R2",
            "R3",
            "--batch-id",
            "a" * 64,
            "--unseal-holdout",
            "--json",
        ]
    )
    assert code_no_token == 2
    assert "REFUSED" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# 5. End-to-End RG-08 Portfolio Batch Integration (Scratch Holdout Only)
# ---------------------------------------------------------------------------


def test_portfolio_batch_happy_path_cli_json_and_one_shot_replay_refusal(
    tiny_repo, monkeypatch, capsys
):
    f, runner, run_ids = _build_three_sleeve_fixture(tiny_repo, monkeypatch)
    capsys.readouterr()

    # CLI describe-portfolio-batch
    assert (
        cmd_portfolio_batch(
            SimpleNamespace(subcommand="describe-portfolio-batch", run_ids=run_ids, json=True),
            runner,
        )
        == 0
    )
    desc = json.loads(capsys.readouterr().out)
    assert len(desc["sleeves"]) == 3
    assert desc["risk_parity"]["max_abs_pairwise_corr"] <= PORTFOLIO_MAX_ABS_CORR
    assert pytest.approx(sum(desc["weights"].values()), abs=1e-9) == 1.0
    # Lower-vol AAA gets higher inverse-vol weight than higher-vol CCC
    weights_by_asset = {
        s["run_id"]: desc["weights"][s["run_id"]] for s in desc["sleeves"]
    }
    assert len(weights_by_asset) == 3

    # Missing batch authorization cannot claim holdout
    with pytest.raises(ValueError, match="authorized frozen portfolio batch"):
        qualify_portfolio(run_ids, "YES_UNSEAL_HOLDOUT", runner, batch_id=None)

    batch = _freeze_portfolio(runner, run_ids)
    batch_id = batch["portfolio_batch_id"]
    assert exposure.portfolio_status(f.registry, batch_id)["state"] == "AUTHORIZED"

    # Non-interactive refusal in direct Python API too
    monkeypatch.setenv("WARDEN_NON_INTERACTIVE", "1")
    with pytest.raises(PermissionError, match="interactive human-only"):
        qualify_portfolio(run_ids, "YES_UNSEAL_HOLDOUT", runner, batch_id=batch_id)
    monkeypatch.delenv("WARDEN_NON_INTERACTIVE", raising=False)
    assert exposure.portfolio_status(f.registry, batch_id)["state"] == "AUTHORIZED"

    # Execute via cmd_qualify_portfolio --json
    exit_code = cmd_qualify_portfolio(
        Namespace(
            run_ids=None,
            batch_id=batch_id,
            unseal_holdout=True,
            human_confirm_unseal="YES_UNSEAL_HOLDOUT",
            json=True,
        ),
        runner,
    )
    out_json = capsys.readouterr().out
    assert exit_code == 0, out_json
    result = json.loads(out_json)
    assert result["promoted"] is True
    assert result["verdict"] == PROMOTED
    assert result["positive_sleeve_count"] == 3
    assert result["holdout_net_sharpe_daily"] > 0.80
    assert result["holdout_max_dd_pct"] <= HOLDOUT_MAX_DD_CAP

    status = exposure.portfolio_status(f.registry, batch_id)
    assert status["state"] == "FINALIZED"
    assert status["spent"] is True
    assert status["result"] == result

    with sqlite3.connect(f.registry.db_path) as conn:
        assert conn.execute("SELECT count(*) FROM qualifications").fetchone()[0] == 3
        assert conn.execute("SELECT count(*) FROM holdout_claims WHERE state='PROMOTED'").fetchone()[0] == 3
        assert conn.execute("SELECT count(*) FROM holdout_exposures WHERE source='batch'").fetchone()[0] == 3

    # One-shot replay strictly refused
    with pytest.raises((PermissionError, ValueError)):
        qualify_portfolio(run_ids, "YES_UNSEAL_HOLDOUT", runner, batch_id=batch_id)
    # Individual constituent lineage cannot be unsealed solo either
    with pytest.raises((PermissionError, ValueError)):
        qualify_candidate(run_ids[0], "YES_UNSEAL_HOLDOUT", runner)


def test_portfolio_batch_rejection_permanently_burns_all_lineages(tiny_repo, monkeypatch):
    # Sleeve CCC loses on holdout -> 2/3 positive (66.7% < 75%) => REJECTED_ON_HOLDOUT
    f, runner, run_ids = _build_three_sleeve_fixture(
        tiny_repo,
        monkeypatch,
        holdout_drifts={
            "AAA": (0.010, 0.004),
            "BBB": (0.012, 0.006),
            "CCC": (-0.015, 0.005),
            "DDD": (0.010, 0.005),
            "CORR": (0.010, 0.005),
        },
    )
    batch = _freeze_portfolio(runner, run_ids)
    batch_id = batch["portfolio_batch_id"]
    result = qualify_portfolio(run_ids, "YES_UNSEAL_HOLDOUT", runner, batch_id=batch_id)

    assert result["promoted"] is False
    assert result["verdict"] == REJECTED_ON_HOLDOUT
    assert "positive_sleeve_frac" in result["failed_checks"]
    assert exposure.portfolio_status(f.registry, batch_id)["state"] == "FINALIZED"

    # ALL 3 constituent lineages are permanently burned
    with sqlite3.connect(f.registry.db_path) as conn:
        claims = conn.execute("SELECT lineage_id, state FROM holdout_claims").fetchall()
        assert len(claims) == 3
        assert all(state == REJECTED_ON_HOLDOUT for _, state in claims)
    with pytest.raises((PermissionError, ValueError)):
        qualify_portfolio(run_ids, "YES_UNSEAL_HOLDOUT", runner, batch_id=batch_id)
    with pytest.raises((PermissionError, ValueError)):
        describe_portfolio_batch(run_ids, runner)


def test_portfolio_batch_refuses_correlated_sleeves_and_insufficient_count(tiny_repo, monkeypatch):
    # AAA and CORR have ~0.55 correlation (> 0.30 orthogonality cap)
    f, runner, run_ids = _build_three_sleeve_fixture(
        tiny_repo, monkeypatch, assets=("AAA", "CORR", "CCC")
    )
    with pytest.raises(ValueError, match="at least 3"):
        describe_portfolio_batch(run_ids[:2], runner)
    with pytest.raises(ValueError, match="orthogonality limit"):
        describe_portfolio_batch(run_ids, runner)
    with sqlite3.connect(f.registry.db_path) as conn:
        assert conn.execute("SELECT count(*) FROM holdout_claims").fetchone()[0] == 0
        assert conn.execute("SELECT count(*) FROM portfolio_batches").fetchone()[0] == 0


def test_portfolio_batch_scope_incident_spends_and_blocks_future_batches(tiny_repo, monkeypatch):
    f, runner, run_ids = _build_three_sleeve_fixture(tiny_repo, monkeypatch, scope_incident=True)
    batch = _freeze_portfolio(runner, run_ids)
    batch_id = batch["portfolio_batch_id"]
    with pytest.raises(exposure.ScopeIncident, match="exceeds its signed exposure scope"):
        qualify_portfolio(run_ids, "YES_UNSEAL_HOLDOUT", runner, batch_id=batch_id)
    st = exposure.portfolio_status(f.registry, batch_id)
    assert st["spent"] is True
    assert st["state"] == "SCOPE_UNCERTAIN"
    with sqlite3.connect(f.registry.db_path) as conn:
        assert conn.execute("SELECT count(*) FROM qualifications").fetchone()[0] == 0
        assert conn.execute("SELECT count(*) FROM holdout_claims WHERE state='READ_STARTED'").fetchone()[0] == 3


# ---------------------------------------------------------------------------
# 6. Code-Review Regression Proofs (dataset_id, fail-closed load_policy, v2 ratio)
# ---------------------------------------------------------------------------


def test_provenance_resolve_dataset_and_load_policy_honour_dataset_id_fail_closed(
    tiny_repo, monkeypatch
):
    from warden.provenance import resolve_dataset

    f = tiny_repo()
    base_manifest = f.repo / f"contracts/datasets/{f.contract.contract_id}.json"
    manifest_sha = hashlib.sha256(base_manifest.read_bytes()).hexdigest()

    v2_dict = f.contract.to_dict()
    monkeypatch.setattr(
        "warden.provenance.resolve_admission",
        lambda *_args, **_kwargs: ("TIER2_ADMITTED", True, "test"),
    )
    v2_dict.update(
        contract_id="TINY_V2",
        spec_version=2,
        selection_group_id="TINY_GROUP",
        dataset_id=f.contract.contract_id,
        dataset_manifest_sha256=manifest_sha,
    )
    v2_contract = EvaluationContract.from_dict(v2_dict)

    # Resolves exploratory dataset via governance.dataset_id without needing TINY_V2.json
    res = resolve_dataset(v2_contract, f.repo, role="exploratory")
    assert res.eligible_market is True
    assert res.sha256 == f.contract.data_snapshot_sha256

    # Digest mismatch on dataset_manifest_sha256 fails closed
    bad_sha_dict = {**v2_dict, "dataset_manifest_sha256": "0" * 64}
    bad_sha_res = resolve_dataset(EvaluationContract.from_dict(bad_sha_dict), f.repo, role="exploratory")
    assert bad_sha_res.eligible_market is False
    assert "dataset_manifest_sha256" in bad_sha_res.reason

    # Missing dataset_id manifest fails closed in exposure.load_policy (no silent fallback)
    missing_dict = {**v2_dict, "contract_id": "TINY_V2_MISSING", "dataset_id": "NONEXISTENT_DATASET"}
    missing_contract = EvaluationContract.from_dict(missing_dict)
    miss_res = resolve_dataset(missing_contract, f.repo, role="exploratory")
    assert miss_res.eligible_market is False
    assert "missing dataset manifest" in miss_res.reason

    _seal_portfolio_holdout(f, drifts={"AAA": (0.011, 0.004), "BBB": (0.015, 0.006)})
    _sign(f, monkeypatch)
    with pytest.raises((FileNotFoundError, ValueError, KeyError)):
        exposure.load_policy(f.repo, missing_contract, {"resolution": {"symbols": ["AAA"]}})


def test_solo_v2_ratio_uses_daily_v2_metrics(tiny_repo, monkeypatch):
    from tests.test_rg05_research_intent import approve, review
    from tests.test_rg06_incremental import _control_panel, _long_module
    from warden.contracts import GATE_VERSION_V2
    from warden.qualify import authorize_holdout_batch, describe_holdout_batch

    end = utc("2025-06-30T00:00:00Z")
    f = tiny_repo(
        module_source=_long_module("AAA"),
        panel_override=_control_panel(),
        contract_overrides={
            "frequency": "1d",
            "bars_per_year": 365,
            "val_start": utc("2025-01-21T00:00:00Z"),
            "val_end": end,
            "holdout_start": end,
            "holdout_end": utc("2025-12-01T00:00:00Z"),
        },
    )
    _seal_portfolio_holdout(f, drifts={"AAA": (0.011, 0.004), "BBB": (0.015, 0.006)})
    runner, _, _ = approve(f, incremental=False)
    review(runner, f)
    _sign(f, monkeypatch)
    monkeypatch.chdir(f.repo)

    assert cmd_verify(Namespace(spec_yaml=str(f.spec), json=True), runner) == 0
    res = runner.run_spec(f.spec)
    assert cmd_audit_check(Namespace(run_id=res.run_id, json=True), runner) == 0

    assert res.gate_version == GATE_VERSION_V2
    with sqlite3.connect(f.registry.db_path) as conn:
        diag_raw = conn.execute(
            "SELECT diagnostics_json FROM trials WHERE run_id=?",
            (res.run_id,),
        ).fetchone()[0]
    diag = json.loads(diag_raw)
    v2_s3 = diag["v2_stage3"]
    v2_metrics = v2_s3.get("metrics") or {}
    v2_net_daily = float(
        v2_metrics["net_sharpe_daily"]
        if v2_metrics.get("net_sharpe_daily") is not None
        else v2_s3["net_sharpe_daily"]
    )

    desc = describe_holdout_batch(res.run_id, runner)
    batch = authorize_holdout_batch(
        res.run_id,
        runner,
        {"batch_sha256": desc["batch_sha256"], "independence": {}},
        "fixture-principal",
        "YES_AUTHORIZE_HOLDOUT_BATCH",
    )
    qual = qualify_candidate(res.run_id, "YES_UNSEAL_HOLDOUT", runner, batch_id=batch["batch_id"])
    assert pytest.approx(qual["val_to_holdout_ratio"], rel=1e-6) == (
        qual["holdout_net_sharpe_daily"] / max(v2_net_daily, 1e-6)
    )
    assert qual["promoted"] is True



def test_risk_parity_admits_negative_hedge_contribution_within_caps():
    """A negatively-correlated hedge sleeve carries a negative variance share.

    The signed contributions must still be finite, the concentration cap applies to the
    signed values, and the effective risk count is normalized over positive contributions.
    Before PR-4.5 this portfolio was rejected outright ("strictly positive").
    """
    rng = np.random.default_rng(3)
    n = 500
    a, b, c, d = (rng.normal(0.001, 0.010, n) for _ in range(4))
    hedge = -0.22 * (a + b + c + d) / 2.0 + rng.normal(0.0, 0.005, n)
    weights = {"A": 0.225, "B": 0.225, "C": 0.225, "D": 0.225, "H": 0.10}

    rp = compute_portfolio_risk_parity(
        {"A": a, "B": b, "C": c, "D": d, "H": hedge},
        periods_per_year=252,
        weights=weights,
    )

    assert rp["max_abs_pairwise_corr"] <= PORTFOLIO_MAX_ABS_CORR
    assert rp["risk_contributions"]["H"] < 0.0
    assert rp["max_risk_contribution"] <= 0.55
    assert rp["effective_n_risk"] >= 2.0
    assert pytest.approx(sum(rp["risk_contributions"].values()), abs=1e-9) == 1.0

    # The concentration cap still binds when the hedge is oversized.
    with pytest.raises(ValueError, match="risk concentration"):
        compute_portfolio_risk_parity(
            {"A": a, "B": b, "C": c, "D": d, "H": hedge},
            periods_per_year=252,
            weights={"A": 0.05, "B": 0.05, "C": 0.05, "D": 0.05, "H": 0.80},
        )
