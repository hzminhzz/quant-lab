"""Human-only holdout qualification gate and one-shot lineage unsealing."""

from __future__ import annotations

import json
import os
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any
from collections.abc import Mapping

import numpy as np
import yaml

from warden import exposure, incremental
from warden.codeid import code_closure
from warden.contracts import (
    CANDIDATE_VERDICTS,
    GATE_VERSION_V2,
    OVERLAY_CANDIDATE,
    PORTFOLIO_SLEEVE_CANDIDATE,
    PROMOTED,
    PROXY_HOLDOUT_PASS,
    REJECTED_ON_HOLDOUT,
    SOLO_QUALIFIABLE_VERDICTS,
    STANDALONE_CANDIDATE,
    canonical_json,
)
from warden.engine_sim import extract_execution_policy
from warden.evaluation import EvaluationKernel
from warden.gates import (
    HOLDOUT_MAX_DD_CAP,
    HOLDOUT_RATIO_FLOOR,
    HOLDOUT_SR_FLOOR,
    PORTFOLIO_MIN_OVERLAP_DAYS,
    PORTFOLIO_MIN_POSITIVE_SLEEVE_FRAC,
    PORTFOLIO_MIN_SLEEVES,
    compute_daily_psr,
    compute_portfolio_risk_parity,
    daily_periods_per_year,
    evaluate_portfolio_holdout_v2,
    resolve_evaluation_returns,
)
from warden.gates_v2 import _cvar_95_and_max_dd
from warden.market_data import ROLE_HOLDOUT, MarketDataGateway
from warden.protocols import (
    detect_strategy_protocol,
    resolve_effective_params,
)
from warden.provenance import resolve_contract_governance, resolve_dataset
from warden.runner import (
    ExperimentRunner,
    calculate_metrics_from_returns,
)
from warden.strategy_loader import load_module_from_path


class HoldoutAlreadyUnsealedError(PermissionError): pass


def _human_gate(token, expected):
    if os.environ.get("WARDEN_NON_INTERACTIVE") == "1":
        raise PermissionError("warden qualification is an interactive human-only gate.")
    if token != expected:
        raise PermissionError(f"Holdout authorization requires confirmation token {expected!r}.")


def _prepare_qualification(run_id, runner, holdout_override_path=None, *, allow_sleeve: bool = False):
    """No holdout bytes or results are accessed here; reused at freeze and claim."""
    from warden.contract_source import is_sandbox_contract

    reg = runner.registry
    # The namespace refusal's only ledger act is one read of the run's contract id — there
    # is no other way to learn which namespace a run belongs to.  Everything *after* that
    # read is what it guarantees: no holdout claim, no eligibility verdict, no holdout stat
    # and no replay.  Promotion into ``contracts/`` and the human re-sign are a separate,
    # human-only step; this gate stays shut until then.
    with reg._connect() as conn:
        sandbox_row = conn.execute(
            "SELECT contract_id FROM trials WHERE run_id = ?", (run_id,)
        ).fetchone()
    if sandbox_row is not None and is_sandbox_contract(runner.repo_root, sandbox_row[0]):
        raise PermissionError(
            f"Run ID '{run_id}' belongs to sandbox contract '{sandbox_row[0]}' under "
            "contracts/sandbox/: a compiled exploratory artifact is never holdout-qualified. "
            "Promote the contract and its dataset manifest into contracts/ and let the human "
            "re-sign the manifest first."
        )
    with reg._connect() as conn:
        t_row = conn.execute("SELECT * FROM trials WHERE run_id = ?", (run_id,)).fetchone()
        if not t_row:
            raise ValueError(f"Run ID '{run_id}' not found in registry.")
        trial = dict(t_row)
        hyp_id, cid = trial["hypothesis_id"], trial["contract_id"]
        q_entry = conn.execute("SELECT reason FROM trial_quarantine WHERE run_id = ?", (run_id,)).fetchone()
        if q_entry:
            raise ValueError(f"Run ID '{run_id}' is quarantined ({q_entry[0]}) and cannot be qualified on holdout.")
        if trial.get("synthetic") in (1, 1.0, "1", True):
            raise ValueError(f"Run ID '{run_id}' was generated on synthetic benchmark data and cannot be qualified on holdout.")
        eligibility = reg.effective_eligibility(run_id)
        if not eligibility["eligible"]:
            raise ValueError(
                f"Run ID '{run_id}' is not market-eligible for holdout qualification: {eligibility['reason']}")
        verdict = trial.get("verdict")
        try:
            trial_diag = json.loads(trial.get("diagnostics_json") or "{}")
            if not isinstance(trial_diag, dict):
                trial_diag = {}
        except (TypeError, ValueError):
            trial_diag = {}
        raw_s3 = trial_diag.get("v2_stage3")
        v2_s3_diag = raw_s3 if isinstance(raw_s3, dict) else {}
        is_track_b_sleeve = (
            verdict == PORTFOLIO_SLEEVE_CANDIDATE
            or trial_diag.get("v2_verdict") == PORTFOLIO_SLEEVE_CANDIDATE
            or trial_diag.get("v2_track") in {"TRACK_B_SLEEVE", "sleeve"}
            or v2_s3_diag.get("track") in {"TRACK_B_SLEEVE", "sleeve"}
        )
        if not allow_sleeve and is_track_b_sleeve:
            raise PermissionError(
                f"Run ID '{run_id}' is a Track B portfolio sleeve ('{PORTFOLIO_SLEEVE_CANDIDATE}'); "
                "Track B sleeves cannot be unsealed solo on holdout. Freeze >= 3 orthogonal sleeves "
                "into an RG-08 portfolio batch via `warden qualify-portfolio`."
            )
        allowed_verdicts = CANDIDATE_VERDICTS if allow_sleeve else SOLO_QUALIFIABLE_VERDICTS
        if verdict not in allowed_verdicts:
            raise ValueError(
                f"Run ID '{run_id}' has verdict '{verdict}'; eligible verdicts are "
                f"{sorted(allowed_verdicts)}."
            )
        val_sr = float(trial.get("net_sharpe", 0.0))
        if val_sr <= 0.0:
            raise ValueError(f"Trial '{run_id}' has non-positive validation Net Sharpe ({val_sr:.2f}); cannot qualify.")
        curr_hyp = hyp_id
        while True:
            p_row = conn.execute("SELECT parent_hypothesis_id FROM hypotheses WHERE hypothesis_id = ?", (curr_hyp,)).fetchone()
            if not p_row or not p_row[0] or p_row[0] == curr_hyp:
                lineage_id = curr_hyp
                break
            curr_hyp = p_row[0]

        q_row = conn.execute("SELECT qual_id, run_id FROM qualifications WHERE lineage_id = ?", (lineage_id,)).fetchone()
        if q_row:
            raise HoldoutAlreadyUnsealedError(f"Lineage '{lineage_id}' was already unsealed by run '{q_row[1]}'.")

    contract = runner.resolve_active_contract(cid)
    # Active lookup, not the recorded one: an archived contract can never be qualified,
    # and the refusal names its archive location (#114).
    # Evidence tier is contract-owned.  A synthetic tier can never be qualified on
    # a production holdout, so it is refused before any claim or read begins.
    governance = resolve_contract_governance(contract, runner.repo_root)
    if governance.evidence_tier == "synthetic":
        raise ValueError(
            f"Contract '{cid}' declares evidence_tier 'synthetic'; synthetic evidence is never qualified "
            "on a production holdout.")
    # Qualification may not silently execute an unrelated strategy when the
    # original source was moved or never recorded.
    module = trial.get("strategy_module") or ""
    rel = Path(module)
    strat_path = (runner.repo_root / rel).resolve()
    allowed = (runner.repo_root / "strategies").resolve()
    if not module or rel.is_absolute() or ".." in rel.parts or not strat_path.is_relative_to(allowed):
        raise ValueError("Missing or unsafe frozen strategy module; holdout remains sealed")
    if not strat_path.is_file():
        raise FileNotFoundError(f"Frozen strategy module unavailable: {module}")
    code_sha, _ = code_closure(runner.repo_root, module)
    recorded_code_sha = trial.get("strategy_code_sha256")
    if not recorded_code_sha:
        raise ValueError(f"Trial '{run_id}' has no recorded strategy_code_sha256; qualification requires a code binding (re-run the trial).")
    if code_sha != recorded_code_sha:
        raise ValueError(f"Strategy code for trial '{run_id}' changed since the trial; refusing to qualify on different code.")
    holdout_override = holdout_override_path is not None
    approved = proof = None
    if not holdout_override:
        # The six-check audit is a required production admission, not merely
        # a suggested CLI step. Fail before opening or claiming the holdout.
        with reg._connect() as conn:
            approved = conn.execute(
                "SELECT audit_id,verdict,checks_json FROM audit_evidence WHERE run_id=? ORDER BY created_at DESC LIMIT 1",
                (run_id,),
            ).fetchone()
        if not approved or approved["verdict"] != "APPROVED":
            raise PermissionError("Production qualification requires an APPROVED six-check audit")
        proof = reg.causal_proof_for_run(run_id, runner.repo_root)
        if not proof["verified"]:
            raise PermissionError(f"Production qualification requires run-bound causal proof: {proof['reason']}")
    from warden.research_intent import require_dataset_resolution, require_qualification_conformance

    binding = require_qualification_conformance(reg, run_id, contract, code_sha, runner.repo_root)

    raw_cfg = trial.get("config_json", "{}")
    cfg_data = yaml.safe_load(raw_cfg) if raw_cfg else {}
    cfg_dict = cfg_data if isinstance(cfg_data, dict) else {}
    params = cfg_dict.get("parameters", cfg_dict)

    policy_kw = extract_execution_policy(cfg_dict, params, trial.get("diagnostics_json"), contract=contract)

    mod = load_module_from_path(strat_path)
    protocol = detect_strategy_protocol(mod)
    effective_params = resolve_effective_params(mod, protocol, params)
    benchmark = None
    if binding is not None:
        candidate, intent = binding
        if not holdout_override:
            require_dataset_resolution(resolve_dataset(contract, runner.repo_root), intent)

            if approved is None:
                raise PermissionError("Qualification requires an approved audit")
            checks = json.loads(approved["checks_json"])
            required_checks = {"1_target_rebalance_alignment", "2_outlier_sensitivity",
                               "3_point_in_time_causality", "4_fold_local_fitting",
                               "5_cost_and_latency_survival", "6_selection_bias_accounting"}
            if set(checks) != required_checks or not all(v is True for v in checks.values()):
                raise ValueError("Qualification requires all six frozen audit checks")
        if canonical_json(effective_params) != candidate.effective_parameters_json:
            raise ValueError("Frozen effective candidate parameters changed")
        if protocol not in ("causal_rules", "causal_model"):
            raise ValueError("Governed holdout requires an active causal protocol")
        benchmark = incremental.prepare_benchmark(runner.repo_root, contract, intent, effective_params)
    return {
        "trial": trial, "contract": contract, "governance": governance,
        "lineage_id": lineage_id, "eligibility": eligibility, "binding": binding,
        "audit": dict(approved) if approved else None, "proof": proof,
        "mod": mod, "protocol": protocol, "params": params,
        "effective_params": effective_params, "policy_kw": policy_kw,
        "benchmark": benchmark,
    }


def describe_holdout_batch(run_id, runner):
    prepared = _prepare_qualification(run_id, runner)
    return exposure.describe(runner.registry, prepared, runner.repo_root)


def authorize_holdout_batch(run_id, runner, approval, principal, human_confirm_token):
    _human_gate(human_confirm_token, "YES_AUTHORIZE_HOLDOUT_BATCH")
    prepared = _prepare_qualification(run_id, runner)
    return exposure.authorize(runner.registry, prepared, runner.repo_root, approval, principal)


def qualify_candidate(
    run_id: str,
    human_confirm_token: str,
    runner: ExperimentRunner,
    holdout_override_path: Path | None = None,
    *,
    batch_id: str | None = None,
) -> dict[str, Any]:
    _human_gate(human_confirm_token, "YES_UNSEAL_HOLDOUT")
    reg = runner.registry
    prepared = _prepare_qualification(run_id, runner, holdout_override_path)
    trial, contract, governance = (prepared[k] for k in ("trial", "contract", "governance"))
    hyp_id, cid = trial["hypothesis_id"], trial["contract_id"]
    lineage_id, eligibility = prepared["lineage_id"], prepared["eligibility"]
    mod, protocol, params = (prepared[k] for k in ("mod", "protocol", "params"))
    effective_params, policy_kw = prepared["effective_params"], prepared["policy_kw"]
    holdout_override = holdout_override_path is not None
    # No production override is authorized by the batch gate. The legacy
    # branch below remains a seam for pre-governance scratch fixture tests.
    batch = exposure.claim(reg, prepared, runner.repo_root, batch_id, holdout_override=holdout_override)
    h_path = holdout_override_path or (runner.repo_root / contract.holdout_data_path)
    if not h_path.is_file():
        raise FileNotFoundError(f"Holdout dataset not found at '{h_path}'.")
    if batch is not None:
        lineage_id = batch["lineage"]
        exposure.mark_read(reg, batch_id, batch)
    else:
        try:
            reg.reserve_holdout_lineage(lineage_id, run_id)
        except PermissionError as exc:
            raise HoldoutAlreadyUnsealedError(str(exc)) from exc
        reg.mark_holdout_read_started(lineage_id, run_id)
    # Even hashing the protected file is a read. Both claims are already durable.
    holdout_res = None

    # #97: the holdout refit schedule is contract-declared, not caller-chosen.  A model
    # strategy qualifies under `purged_expanding` (fold 0 trained strictly before
    # `holdout_start - (label_horizon + execution_delay + embargo)`, expanding across the
    # window) or `frozen_pre_holdout` (a single pre-holdout fit, never refit on a holdout
    # bar).  Rules strategies choose their own orders, so the prefix only warms them; no
    # refit mode applies and none is silently substituted for one.
    refit_mode = governance.holdout_refit_mode if protocol == "causal_model" else None

    # #95: one reader for the holdout too.  The claim and durable read-start record above
    # stay exactly where they were — the gateway is only handed the already-verified
    # resolution, so no holdout byte (or digest) is touched before the one-shot claim.
    # A production holdout is prefixed with its digest-verified exploratory warmup; the
    # fixture override reads exactly one file and no market gate.
    symbols = effective_params.get("target_symbols")
    if batch is not None:
        resolution = prepared["binding"][1]["resolution"]
        symbols = sorted(set(resolution["symbols"]) - set(resolution["symbols_to_drop"]))
    try:
        if not holdout_override:
            if batch is not None and h_path.resolve() != runner.repo_root.resolve() / contract.holdout_data_path:
                raise exposure.ScopeIncident("Frozen holdout artifact path changed")
            holdout_res = resolve_dataset(contract, runner.repo_root, role="holdout")
            if batch is not None and holdout_res.sha256 != batch["scope"]["dataset_sha256"]:
                raise exposure.ScopeIncident("Frozen holdout artifact digest changed")
            if not holdout_res.eligible_market:
                raise ValueError(f"Holdout dataset for '{cid}' is not market-eligible: {holdout_res.reason}")
        market = MarketDataGateway(runner.repo_root).load(
            contract, ROLE_HOLDOUT, symbols, resolution=holdout_res,
            holdout_override_path=holdout_override_path,
            **({"holdout_scope": batch["scope"]} if batch is not None else {}),
        )
    except exposure.ScopeIncident as exc:
        exposure.record_scope_incident(reg, batch_id, run_id, str(exc))
        raise
    if batch is not None and set(market.assets) != set(symbols):
        raise ValueError("Holdout evaluation universe differs from frozen intent")
    panel_df, ts, assets = market.panel, list(market.ts), list(market.assets)
    n_bars = len(ts)
    # eval_slice covers 100% of the holdout bars.  The warmup prefix is training-only.
    eval_slice = market.eval_slice
    execution_slice = eval_slice
    if protocol == "causal_model" and market.warmup_rows == 0:
        # Fixture override without a prefix: same in-window split qualify always used.
        # Production never reaches this branch (the gateway requires the prefix).
        min_train = max(
            int(contract.label_horizon_bars) + int(contract.execution_delay_bars) + int(contract.embargo_bars) + 4,
            n_bars // 4,
        )
        execution_slice = slice(min_train, n_bars)

    tape = EvaluationKernel().run(
        mod,
        panel_df,
        ts,
        assets,
        contract,
        execution_slice,
        params,
        protocol=protocol,
        policy=policy_kw,
        # Qualification replays an already-recorded trial; for a legacy trial that is
        # the read-only historical replay the freeze permits.  The ACTIVE-hypothesis
        # refusal happened when the trial was created, not here.
        allow_legacy_replay=batch is None,
        legacy_isolated=False,
        refit_mode=refit_mode,
    )
    m = calculate_metrics_from_returns(
        tape.gross_returns, tape.net_returns, tape.turnover, market.bars_per_year
    )
    comparison = None
    artifacts = None
    if batch is not None:
        from warden.evaluation import panel_digest
        from warden.research_intent import benchmark_binding

        candidate, intent = prepared["binding"]
        clock = ts[execution_slice]
        root = reg.db_path.parent / "returns"
        benchmark = prepared["benchmark"]
        if benchmark is not None:
            if holdout_res is None:
                raise ValueError("Frozen holdout comparison requires a resolved dataset identity")
            spec, benchmark_mod, benchmark_protocol, benchmark_sha = benchmark
            comparator = EvaluationKernel().run(
                benchmark_mod, panel_df, ts, assets, contract, execution_slice, spec.parameters,
                protocol=benchmark_protocol, policy=policy_kw, allow_legacy_replay=False,
                legacy_isolated=False,
                refit_mode=governance.holdout_refit_mode if benchmark_protocol == "causal_model" else None)
            if comparator.val_slice != tape.val_slice or comparator.session != tape.session:
                raise ValueError("Frozen holdout comparison clocks differ")
            if benchmark_binding(runner.repo_root, intent["benchmark"]["spec_path"], cid) != intent["benchmark"]:
                raise ValueError("Frozen holdout benchmark code/config changed")
            comparison = incremental.evaluate_pair(
                root=root, run_id=run_id, candidate=candidate, intent=intent, contract=contract,
                panel_sha=panel_digest(panel_df), execution_policy=policy_kw,
                candidate_returns=tape.net_returns, benchmark_returns=comparator.net_returns,
                timestamps=clock, benchmark_causality={
                    "strategy_sha256": benchmark_sha, "protocol": benchmark_protocol,
                    "development_proof": "verified_rg06_pair",
                    "holdout_refit": comparator.model_refit,
                }, phase="holdout", holdout_sha256=holdout_res.sha256)
        else:
            path = root / cid / ".holdout" / run_id / "candidate.parquet"
            from warden_evidence.selection_alignment import utc_ns

            sha = incremental._publish(path, root, tape.net_returns, utc_ns(clock))
            artifacts = {"candidate_path": str(path.resolve()), "candidate_sha256": sha}
        if code_closure(runner.repo_root, candidate.strategy_module)[0] != candidate.strategy_code_sha256:
            raise ValueError("Frozen holdout candidate code changed")

    from warden_evidence.selection_alignment import utc_ns

    eval_net, _, eval_ppy, eval_basis = resolve_evaluation_returns(
        tape.net_returns,
        timestamps_ns=utc_ns(ts[execution_slice]),
        bars_per_year=market.bars_per_year,
        asset_class=contract.asset_class,
    )
    daily_psr = compute_daily_psr(eval_net, periods_per_year=eval_ppy)
    _, daily_max_dd = (
        _cvar_95_and_max_dd(eval_net) if len(eval_net) >= 2 else (0.0, abs(float(m["max_drawdown_pct"])))
    )
    is_v2_trial = (
        trial.get("gate_version") == GATE_VERSION_V2
        or trial.get("verdict") in {STANDALONE_CANDIDATE, OVERLAY_CANDIDATE}
    )
    h_net_sr = float(daily_psr["ann_sharpe"]) if is_v2_trial else float(m["net_sharpe"])
    h_max_dd_pct = float(daily_max_dd) if is_v2_trial else abs(float(m["max_drawdown_pct"]))
    val_sr_for_ratio = float(trial.get("net_sharpe", 0.0))
    if is_v2_trial:
        diag = json.loads(trial.get("diagnostics_json") or "{}")
        raw_s3 = diag.get("v2_stage3")
        v2_s3 = raw_s3 if isinstance(raw_s3, dict) else {}
        raw_metrics = v2_s3.get("metrics")
        v2_metrics = raw_metrics if isinstance(raw_metrics, dict) else {}
        v2_net_daily = (
            v2_metrics.get("net_sharpe_daily")
            if v2_metrics.get("net_sharpe_daily") is not None
            else v2_s3.get("net_sharpe_daily")
        )
        if v2_net_daily is not None:
            val_sr_for_ratio = float(v2_net_daily)
    ratio = float(h_net_sr / max(val_sr_for_ratio, 1e-6))
    # The numeric holdout conjunct is unchanged; the evidence tier decides only
    # whether clearing it may be called market promotion.
    absolute_pass = (
        (h_net_sr > HOLDOUT_SR_FLOOR)
        and (ratio >= HOLDOUT_RATIO_FLOOR)
        and (h_max_dd_pct <= HOLDOUT_MAX_DD_CAP)
    )
    numeric_pass = absolute_pass and (comparison is None or comparison["status"] == "PASS")
    promotion_capped = governance.is_promotion_capped
    promoted = bool(numeric_pass and not promotion_capped)
    if not numeric_pass:
        verdict = REJECTED_ON_HOLDOUT
    elif promotion_capped:
        verdict = PROXY_HOLDOUT_PASS
    else:
        verdict = PROMOTED
    if promotion_capped and verdict == PROMOTED:
        raise RuntimeError("evidence-tier cap violated: a capped tier may never be recorded as promoted")
    qual_id = f"QUAL-{run_id}"

    result = {"qual_id": qual_id, "run_id": run_id, "lineage_id": lineage_id, "holdout_net_sharpe": h_net_sr,
            "holdout_net_sharpe_daily": float(daily_psr["ann_sharpe"]),
            "holdout_max_dd_pct": h_max_dd_pct, "eval_basis": eval_basis,
            "val_to_holdout_ratio": ratio, "promoted": promoted, "verdict": verdict,
            "holdout_override": holdout_override, "data_provenance": eligibility["data_provenance"],
            "evidence_tier": governance.evidence_tier,
            "promotion_capped": promotion_capped,
            "promotion_cap_reason": governance.promotion_cap_reason(),
            "contract_spec_version": governance.spec_version,
            "terminal_equity": tape.terminal_equity,
            "engine_fills_count": len(tape.backtest_result.fills),
            "engine_trades_count": len(tape.backtest_result.trades),
            # #97 observed schedule evidence: what the holdout actually executed.
            "holdout_refit_mode": refit_mode,
            "holdout_warmup_rows": int(market.warmup_rows),
            "holdout_eval_bars": int(market.eval_bars),
            "holdout_model_refit": tape.model_refit}
    if batch is not None:
        if holdout_res is None:
            raise ValueError("Batch qualification requires a resolved dataset identity")
        result.update(batch_id=batch_id, absolute_pass=absolute_pass, comparison=comparison,
                      artifacts=artifacts, holdout_sha256=holdout_res.sha256,
                      scientific_disposition=("QUALIFIED" if numeric_pass else
                          "INCONCLUSIVE" if absolute_pass and comparison is not None
                          and comparison["status"] == "INCONCLUSIVE" else "REJECTED"))
    with reg._connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if batch is not None:
            exposure.finalize(conn, batch_id, result)
        conn.execute("INSERT INTO qualifications VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                     (qual_id, run_id, cid, hyp_id, lineage_id, m["gross_sharpe"], h_net_sr, h_max_dd_pct, ratio, "HUMAN_OPERATOR", time.time()))
        conn.execute("UPDATE hypotheses SET status = ? WHERE hypothesis_id = ?", (verdict, hyp_id))
        updated = conn.execute("UPDATE holdout_claims SET state=?,finalized_at=? WHERE lineage_id=? AND run_id=? AND state='READ_STARTED'",
                     (verdict, time.time(), lineage_id, run_id)).rowcount
        if updated != 1:
            raise ValueError("Missing matching holdout read-start")
    return result


_NS_PER_DAY = 86_400_000_000_000


def _normalize_run_ids(run_ids: Sequence[str]) -> list[str]:
    cleaned = [str(r).strip() for r in run_ids if str(r).strip()]
    if len(set(cleaned)) != len(cleaned):
        raise ValueError("Portfolio batch run_ids must be distinct (duplicates provided).")
    if len(cleaned) < PORTFOLIO_MIN_SLEEVES:
        raise ValueError(
            f"Portfolio batch requires at least {PORTFOLIO_MIN_SLEEVES} distinct sleeves, "
            f"got {len(cleaned)}."
        )
    return sorted(cleaned)


def _daily_stream_with_ns(
    returns: np.ndarray,
    timestamps_ns: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, dict[Any, int]]:
    from warden_evidence.selection_alignment import compound_by_utc_day, utc_days

    days, daily = compound_by_utc_day(timestamps_ns, returns)
    day_keys = utc_days(timestamps_ns)
    uniq_days, first_idx = np.unique(day_keys, return_index=True)
    floored_ns = (timestamps_ns // _NS_PER_DAY) * _NS_PER_DAY
    day_to_ns = {
        k: int(v) for k, v in zip(uniq_days.tolist(), floored_ns[first_idx].tolist(), strict=True)
    }
    return days, daily, day_to_ns


def _load_exploratory_daily_returns(trial: dict[str, Any], reg) -> tuple[np.ndarray | None, np.ndarray]:
    run_id = str(trial["run_id"])
    raw_json = trial.get("returns_json") or ""
    if not raw_json or raw_json == "[]":
        raise ValueError(f"Trial '{run_id}' has no recorded validation return vector.")
    returns = np.asarray(json.loads(raw_json), dtype=float)
    if returns.ndim != 1 or len(returns) == 0 or not np.isfinite(returns).all():
        raise ValueError(f"Trial '{run_id}' has invalid validation returns.")
    stamps_ns = None
    parquet_path = trial.get("returns_parquet_path") or ""
    if parquet_path:
        from warden_evidence.return_artifacts import read_return_stream

        stream = read_return_stream(
            Path(parquet_path),
            reg.db_path.parent / "returns",
            expected_sha256=(trial.get("returns_sha256") or None),
        )
        stamps_ns = stream.timestamps_ns
        if stamps_ns is not None and len(stamps_ns) != len(returns):
            raise ValueError(f"Trial '{run_id}' artifact timestamps disagree with recorded returns.")
    if stamps_ns is not None:
        from warden_evidence.selection_alignment import compound_by_utc_day

        days, daily = compound_by_utc_day(stamps_ns, returns)
        return days, daily
    return None, returns


def _align_sleeve_daily_streams(
    streams_by_run: Mapping[str, tuple[np.ndarray | None, np.ndarray]],
) -> tuple[np.ndarray | None, dict[str, np.ndarray]]:
    run_ids = sorted(streams_by_run)
    has_days = [streams_by_run[rid][0] is not None for rid in run_ids]
    if all(has_days):
        # Union of UTC days within the overlapping calendar span [max(start_i), min(end_i)]
        # with 0.0 on closed-market days for non-24/7 venues so 24/7 crypto weekend returns
        # and crashes are never erased when combined with 5d/wk equity/FX sleeves.
        dated: dict[str, np.ndarray] = {}
        for rid in run_ids:
            days = streams_by_run[rid][0]
            if days is None or len(days) == 0:
                raise ValueError("Portfolio sleeve daily timestamp stream is empty.")
            dated[rid] = days
        start_day = max(days[0] for days in dated.values())
        end_day = min(days[-1] for days in dated.values())
        union_parts = []
        for rid in run_ids:
            d_arr = streams_by_run[rid][0]
            assert d_arr is not None
            union_parts.append(d_arr[(d_arr >= start_day) & (d_arr <= end_day)])
        shared = np.unique(np.concatenate(union_parts)) if union_parts else np.empty(0, dtype=np.int64)
        if len(shared) < PORTFOLIO_MIN_OVERLAP_DAYS:
            raise ValueError(
                f"Insufficient overlapping UTC days across portfolio sleeves "
                f"({len(shared)} < {PORTFOLIO_MIN_OVERLAP_DAYS})."
            )
        aligned = {}
        for rid in run_ids:
            days, daily = streams_by_run[rid]
            assert days is not None
            in_span = (days >= start_day) & (days <= end_day)
            vec = np.zeros(len(shared), dtype=float)
            pos = np.searchsorted(shared, days[in_span])
            vec[pos] = daily[in_span]
            aligned[rid] = vec
        return shared, aligned
    if any(has_days):
        raise ValueError("Cannot align mixed timestamped and timestamp-less sleeve return streams.")
    lengths = {len(streams_by_run[rid][1]) for rid in run_ids}
    if len(lengths) != 1 or next(iter(lengths)) < PORTFOLIO_MIN_OVERLAP_DAYS:
        raise ValueError(
            f"Timestamp-less sleeve return streams must share equal length >= {PORTFOLIO_MIN_OVERLAP_DAYS}."
        )
    return None, {rid: streams_by_run[rid][1] for rid in run_ids}


def _prepare_portfolio_qualification(
    run_ids: Sequence[str],
    runner: ExperimentRunner,
    *,
    weights: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Pre-holdout validation of constituent sleeves, orthogonality, and risk-parity weights."""
    sorted_ids = _normalize_run_ids(run_ids)
    prepared: dict[str, dict[str, Any]] = {}
    seen_lineages: dict[str, str] = {}
    streams: dict[str, tuple[np.ndarray | None, np.ndarray]] = {}
    asset_classes: list[str] = []
    leverage_caps: list[float] = []

    for rid in sorted_ids:
        prep = _prepare_qualification(rid, runner, allow_sleeve=True)
        lid = prep["lineage_id"]
        if lid in seen_lineages:
            raise ValueError(
                f"Portfolio sleeves '{seen_lineages[lid]}' and '{rid}' share lineage '{lid}'; "
                "constituent sleeves must belong to distinct lineages."
            )
        if prep["binding"] is not None:
            _cand, intent_doc = prep["binding"]
            if intent_doc["plan"].get("purpose") == "incremental" or intent_doc.get("benchmark"):
                raise ValueError(
                    f"Portfolio sleeve '{rid}' has incremental RG-06 benchmark intent; "
                    "paired incremental candidates must qualify via a paired holdout batch."
                )
        seen_lineages[lid] = rid
        prepared[rid] = prep
        streams[rid] = _load_exploratory_daily_returns(prep["trial"], runner.registry)
        asset_classes.append(str(prep["contract"].asset_class))
        leverage_caps.append(float(prep["governance"].max_gross_leverage))

    _, aligned_val = _align_sleeve_daily_streams(streams)
    periods_per_year = (
        365
        if any(daily_periods_per_year(ac) == 365 for ac in asset_classes)
        else 252
    )
    max_gross_weight = min(1.0, min(leverage_caps)) if leverage_caps else 1.0
    risk_parity = compute_portfolio_risk_parity(
        aligned_val,
        periods_per_year=periods_per_year,
        weights=weights,
        max_gross_weight=max_gross_weight,
    )
    if float(risk_parity["val_portfolio_sharpe_daily"]) <= 0.0:
        raise ValueError(
            "Combined exploratory portfolio has non-positive validation Net Sharpe "
            f"({risk_parity['val_portfolio_sharpe_daily']:.3f}); cannot qualify."
        )
    return {
        "run_ids": sorted_ids,
        "prepared": prepared,
        "risk_parity": risk_parity,
    }


def describe_portfolio_batch(run_ids: Sequence[str], runner: ExperimentRunner) -> dict[str, Any]:
    bundle = _prepare_portfolio_qualification(run_ids, runner)
    return exposure.describe_portfolio(
        runner.registry, bundle["prepared"], bundle["risk_parity"], runner.repo_root
    )


def authorize_portfolio_batch(
    run_ids: Sequence[str],
    runner: ExperimentRunner,
    approval: dict[str, Any],
    principal: str,
    human_confirm_token: str,
) -> dict[str, Any]:
    _human_gate(human_confirm_token, "YES_AUTHORIZE_PORTFOLIO_BATCH")
    bundle = _prepare_portfolio_qualification(run_ids, runner)
    return exposure.authorize_portfolio(
        runner.registry,
        bundle["prepared"],
        bundle["risk_parity"],
        runner.repo_root,
        approval,
        principal,
    )


def qualify_portfolio(
    run_ids: Sequence[str] | None,
    human_confirm_token: str,
    runner: ExperimentRunner,
    *,
    batch_id: str | None = None,
) -> dict[str, Any]:
    """Human-only one-shot holdout qualification of a frozen multi-sleeve RG-08 portfolio batch."""
    _human_gate(human_confirm_token, "YES_UNSEAL_HOLDOUT")
    reg = runner.registry
    resolved_ids = list(run_ids) if run_ids else []
    if not resolved_ids:
        if not batch_id:
            raise ValueError(
                "Portfolio qualification requires --run-ids and an authorized frozen --batch-id."
            )
        resolved_ids = exposure.portfolio_batch_run_ids(reg, batch_id)

    bundle = _prepare_portfolio_qualification(resolved_ids, runner)
    sorted_ids = bundle["run_ids"]
    prepared = bundle["prepared"]
    risk_parity = bundle["risk_parity"]

    doc = exposure.claim_portfolio(reg, prepared, risk_parity, runner.repo_root, batch_id)
    assert batch_id is not None
    for sleeve_doc in doc["sleeves"]:
        contract = prepared[sleeve_doc["run_id"]]["contract"]
        h_path = runner.repo_root / contract.holdout_data_path
        if not h_path.is_file():
            raise FileNotFoundError(f"Holdout dataset not found at '{h_path}'.")
    exposure.mark_portfolio_read(reg, batch_id, doc)

    from warden_evidence.selection_alignment import utc_ns

    root = reg.db_path.parent / "returns"
    holdout_daily_streams: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    day_to_ns_merged: dict[Any, int] = {}
    sleeve_results: dict[str, dict[str, Any]] = {}

    for sleeve_doc in doc["sleeves"]:
        rid = sleeve_doc["run_id"]
        prep = prepared[rid]
        contract, governance = prep["contract"], prep["governance"]
        mod, protocol, params = prep["mod"], prep["protocol"], prep["params"]
        policy_kw = prep["policy_kw"]
        candidate, intent = prep["binding"]
        cid = contract.contract_id
        h_path = runner.repo_root / contract.holdout_data_path
        resolution = intent["resolution"]
        symbols = sorted(set(resolution["symbols"]) - set(resolution["symbols_to_drop"]))
        refit_mode = governance.holdout_refit_mode if protocol == "causal_model" else None

        try:
            if h_path.resolve() != runner.repo_root.resolve() / contract.holdout_data_path:
                raise exposure.ScopeIncident(f"Frozen holdout artifact path changed for '{cid}'")
            holdout_res = resolve_dataset(contract, runner.repo_root, role="holdout")
            if holdout_res.sha256 != sleeve_doc["scope"]["dataset_sha256"]:
                raise exposure.ScopeIncident(f"Frozen holdout artifact digest changed for '{cid}'")
            if not holdout_res.eligible_market:
                raise ValueError(
                    f"Holdout dataset for '{cid}' is not market-eligible: {holdout_res.reason}"
                )
            market = MarketDataGateway(runner.repo_root).load(
                contract,
                ROLE_HOLDOUT,
                symbols,
                resolution=holdout_res,
                holdout_scope=sleeve_doc["scope"],
            )
        except exposure.ScopeIncident as exc:
            exposure.record_portfolio_scope_incident(reg, batch_id, sorted_ids, str(exc))
            raise

        if set(market.assets) != set(symbols):
            raise ValueError(f"Holdout evaluation universe differs from frozen intent for '{rid}'")
        panel_df, ts, assets = market.panel, list(market.ts), list(market.assets)
        execution_slice = market.eval_slice
        tape = EvaluationKernel().run(
            mod,
            panel_df,
            ts,
            assets,
            contract,
            execution_slice,
            params,
            protocol=protocol,
            policy=policy_kw,
            allow_legacy_replay=False,
            legacy_isolated=False,
            refit_mode=refit_mode,
        )
        if code_closure(runner.repo_root, candidate.strategy_module)[0] != candidate.strategy_code_sha256:
            raise ValueError(f"Frozen holdout candidate code changed for '{rid}'")

        m = calculate_metrics_from_returns(
            tape.gross_returns, tape.net_returns, tape.turnover, market.bars_per_year
        )
        clock_ns = utc_ns(ts[execution_slice])
        days, daily_ret, day_map = _daily_stream_with_ns(tape.net_returns, clock_ns)
        holdout_daily_streams[rid] = (days, daily_ret)
        day_to_ns_merged.update(day_map)

        art_path = root / cid / ".holdout" / batch_id / f"{rid}.parquet"
        art_sha = incremental._publish(art_path, root, tape.net_returns, clock_ns)
        sleeve_results[rid] = {
            "run_id": rid,
            "hypothesis_id": candidate.hypothesis_id,
            "contract_id": cid,
            "lineage_id": sleeve_doc["lineage"],
            "stage3_verdict": sleeve_doc["verdict"],
            "weight": float(sleeve_doc["weight"]),
            "holdout_gross_sharpe": float(m["gross_sharpe"]),
            "holdout_net_sharpe": float(m["net_sharpe"]),
            "holdout_sha256": holdout_res.sha256,
            "artifact_path": str(art_path.resolve()),
            "artifact_sha256": art_sha,
            "terminal_equity": float(tape.terminal_equity),
            "engine_fills_count": len(tape.backtest_result.fills),
            "engine_trades_count": len(tape.backtest_result.trades),
            "holdout_refit_mode": refit_mode,
            "holdout_warmup_rows": int(market.warmup_rows),
            "holdout_eval_bars": int(market.eval_bars),
            "holdout_model_refit": tape.model_refit,
            "evidence_tier": governance.evidence_tier,
        }

    shared_days, aligned_holdout = _align_sleeve_daily_streams(holdout_daily_streams)
    assert shared_days is not None
    shared_day_ns = np.asarray([day_to_ns_merged[d] for d in shared_days.tolist()], dtype=np.int64)

    cap_reasons = [
        prepared[rid]["governance"].promotion_cap_reason()
        for rid in sorted_ids
        if prepared[rid]["governance"].is_promotion_capped
    ]
    promotion_capped = bool(cap_reasons)
    periods_per_year = int(doc["risk_parity"]["periods_per_year"])
    val_port_sr = float(doc["risk_parity"]["val_portfolio_sharpe_daily"])

    eval_out = evaluate_portfolio_holdout_v2(
        aligned_holdout,
        doc["weights"],
        val_port_sr,
        periods_per_year=periods_per_year,
        sr_floor=HOLDOUT_SR_FLOOR,
        ratio_floor=HOLDOUT_RATIO_FLOOR,
        max_dd_cap=HOLDOUT_MAX_DD_CAP,
        min_positive_sleeve_frac=PORTFOLIO_MIN_POSITIVE_SLEEVE_FRAC,
        promotion_capped=promotion_capped,
    )
    if promotion_capped and eval_out["verdict"] == PROMOTED:
        raise RuntimeError(
            "evidence-tier cap violated: a capped portfolio tier may never be recorded as promoted"
        )

    for rid in sorted_ids:
        s_stat = eval_out["sleeve_stats"][rid]
        sleeve_results[rid].update(
            holdout_net_sharpe_daily=float(s_stat["holdout_net_sharpe_daily"]),
            holdout_max_dd_pct=float(s_stat["holdout_max_dd_pct"]),
            holdout_positive=bool(s_stat["positive"]),
        )

    port_path = root / "PORTFOLIO" / ".holdout" / batch_id / "portfolio.parquet"
    port_sha = incremental._publish(port_path, root, eval_out["portfolio_daily_returns"], shared_day_ns)

    verdict = eval_out["verdict"]
    result: dict[str, Any] = {
        "portfolio_batch_id": batch_id,
        "run_ids": sorted_ids,
        "weights": doc["weights"],
        "risk_parity": doc["risk_parity"],
        "val_portfolio_sharpe_daily": val_port_sr,
        "holdout_net_sharpe": eval_out["holdout_net_sharpe_daily"],
        "holdout_net_sharpe_daily": eval_out["holdout_net_sharpe_daily"],
        "holdout_max_dd_pct": eval_out["holdout_max_dd_pct"],
        "val_to_holdout_ratio": eval_out["val_to_holdout_ratio"],
        "holdout_shared_days": eval_out["holdout_shared_days"],
        "periods_per_year": periods_per_year,
        "sleeve_count": len(sorted_ids),
        "positive_sleeve_count": eval_out["positive_sleeve_count"],
        "positive_sleeve_frac": eval_out["positive_sleeve_frac"],
        "checks": eval_out["checks"],
        "failed_checks": eval_out["failed_checks"],
        "numeric_pass": eval_out["numeric_pass"],
        "promotion_capped": promotion_capped,
        "promotion_cap_reasons": cap_reasons,
        "promoted": eval_out["promoted"],
        "verdict": verdict,
        "scientific_disposition": "QUALIFIED" if eval_out["numeric_pass"] else "REJECTED",
        "sleeves": sleeve_results,
        "artifacts": {
            "portfolio_path": str(port_path.resolve()),
            "portfolio_sha256": port_sha,
            "sleeves": {
                rid: {
                    "path": sleeve_results[rid]["artifact_path"],
                    "sha256": sleeve_results[rid]["artifact_sha256"],
                }
                for rid in sorted_ids
            },
        },
    }

    now = time.time()
    with reg._connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        exposure.finalize_portfolio(conn, batch_id, result)
        for sleeve_doc in doc["sleeves"]:
            rid = sleeve_doc["run_id"]
            s_res = sleeve_results[rid]
            qual_id = f"QUAL-PORT-{batch_id[:12]}-{rid}"
            conn.execute(
                "INSERT INTO qualifications VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    qual_id,
                    rid,
                    s_res["contract_id"],
                    s_res["hypothesis_id"],
                    sleeve_doc["lineage"],
                    s_res["holdout_gross_sharpe"],
                    s_res["holdout_net_sharpe_daily"],
                    s_res["holdout_max_dd_pct"],
                    eval_out["val_to_holdout_ratio"],
                    "HUMAN_OPERATOR",
                    now,
                ),
            )
            conn.execute(
                "UPDATE hypotheses SET status = ? WHERE hypothesis_id = ?",
                (verdict, s_res["hypothesis_id"]),
            )
            updated = conn.execute(
                "UPDATE holdout_claims SET state=?,finalized_at=? "
                "WHERE lineage_id=? AND run_id=? AND state='READ_STARTED'",
                (verdict, now, sleeve_doc["lineage"], rid),
            ).rowcount
            if updated != 1:
                raise ValueError(f"Missing matching holdout read-start for sleeve '{rid}'")
    return result
