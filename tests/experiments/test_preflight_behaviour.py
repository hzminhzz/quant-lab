"""The behavioural preflight must be able to go red, or it is decoration.

Each test here is a negative control for one half of the check: a module that never trades, and a module
that trades but never flattens. Both are the shapes of the two defects that reached a scored run — a
session keyed on the local calendar day (no entry on a 24-hour grid) and a missing flatten.
"""

from __future__ import annotations

import importlib.util
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

from ml4t.backtest import Strategy

REPO_ROOT = Path(__file__).resolve().parents[2]
R03 = REPO_ROOT / "strategies" / "candidates" / "r03_es_noise_area.py"


def _load_script(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


PREFLIGHT = _load_script("preflight_behaviour", REPO_ROOT / "scripts" / "preflight_behaviour.py")
R03_MODULE = _load_script("r03_under_preflight", R03)


def _contract():
    from warden.contracts import EvaluationContract

    val_start = datetime(2024, 1, 1, tzinfo=UTC)
    return EvaluationContract(
        contract_id="SANDBOX_INDICES_1M_7381EF383C",
        asset_class="indices",
        frequency="1m",
        bars_per_year=375_429,
        exploratory_data_path="data/exploratory/sandbox/preflight_test.parquet",
        holdout_data_path="data/exploratory/sandbox/preflight_test_holdout.parquet",
        train_start=val_start - timedelta(days=30),
        val_start=val_start,
        val_end=val_start + timedelta(days=60),
        holdout_start=val_start + timedelta(days=60),
        holdout_end=val_start + timedelta(days=90),
        n_folds=4,
        label_horizon_bars=1,
        embargo_bars=1,
        execution_delay_bars=1,
        taker_fee_bps=0.5,
        slippage_bps=1.5,
        execution_mode="NEXT_BAR",
    )


class _NeverTrades(Strategy):
    def __init__(self) -> None:
        super().__init__()

    def on_data(self, timestamp, data, context, broker) -> None:
        return None


def test_a_module_that_never_trades_fails_the_synthetic_clock() -> None:
    stub = SimpleNamespace(configure_strategy=lambda contract, params: _NeverTrades())
    report = PREFLIGHT.check_synthetic_clock(_contract(), stub, {})
    assert report["ok"] is False
    assert report["bars_holding"] == 0
    assert "no position on a breakout day" in report["detail"]


def test_a_module_that_trades_but_never_flattens_fails_the_synthetic_clock(monkeypatch) -> None:
    # Real module, one constant moved past the end of the session: it enters and never exits.
    monkeypatch.setattr(R03_MODULE, "FLATTEN_DECISION_MINUTE", 10_000)
    report = PREFLIGHT.check_synthetic_clock(_contract(), R03_MODULE, {})
    assert report["bars_holding"] > 0, "the breakout day must still produce an entry"
    assert report["flat_after_session"] is False
    assert report["ok"] is False


def test_the_shipped_module_passes_the_synthetic_clock() -> None:
    report = PREFLIGHT.check_synthetic_clock(_contract(), R03_MODULE, {})
    assert report["ok"] is True, report["detail"]
    assert report["entries"] >= 1
    assert report["max_gross"] <= 1.0


def test_main_write_receipt_writes_pure_json_with_slice_sha(tmp_path: Path, monkeypatch) -> None:
    import json

    spec = tmp_path / "hyp_test.yaml"
    spec.write_text("hypothesis_id: HYP-TEST\n", encoding="utf-8")
    fake_report = {
        "kind": "BEHAVIOURAL",
        "contract_id": "SANDBOX",
        "hypothesis_id": "HYP-TEST",
        "strategy_module": "strategies/candidates/r03_es_noise_area.py",
        "strategy_source_sha256": "1" * 64,
        "strategy_code_sha256": "2" * 64,
        "params_sha256": "3" * 64,
        "slice_sha256": "4" * 64,
        "checks": {"synthetic_clock": {"ok": True}, "real_train": {"ok": True}},
        "ok": True,
    }
    monkeypatch.setattr(PREFLIGHT, "preflight", lambda *a, **kw: fake_report)
    rc = PREFLIGHT.main([str(spec), "--write-receipt", "--slice-sha256", "4" * 64])
    assert rc == 0
    receipt = spec.with_name("hyp_test.behaviour.json")
    assert receipt.is_file()
    parsed = json.loads(receipt.read_text(encoding="utf-8"))
    assert parsed == fake_report


def _crypto_4h_contract():
    from warden.contracts import EvaluationContract

    val_start = datetime(2025, 1, 1, tzinfo=UTC)
    return EvaluationContract(
        contract_id="CRYPTO_PERPS_4H_V1",
        asset_class="crypto_perps",
        frequency="4h",
        bars_per_year=2190,
        exploratory_data_path="data/exploratory/crypto_perps_4h.parquet",
        holdout_data_path="data/holdout/crypto_perps_4h.parquet",
        train_start=val_start - timedelta(days=365),
        val_start=val_start,
        val_end=val_start + timedelta(days=181),
        holdout_start=val_start + timedelta(days=181),
        holdout_end=val_start + timedelta(days=365),
        n_folds=4,
        label_horizon_bars=2,
        embargo_bars=1,
        execution_delay_bars=1,
        taker_fee_bps=4.0,
        slippage_bps=2.0,
        funding_bps_per_8h=1.0,
        execution_mode="NEXT_BAR",
    )


def test_signal_topk_template_passes_synthetic_clock_on_crypto_perps_4h() -> None:
    from warden.strategy_loader import load_module_from_path

    mod = load_module_from_path(REPO_ROOT / "strategies" / "templates" / "signal_topk_template.py")
    report = PREFLIGHT.check_synthetic_clock(
        _crypto_4h_contract(),
        mod,
        {"lookback_bars": 42, "rebalance_cadence_bars": 18, "top_k": 2},
    )
    assert report["ok"] is True, report["detail"]
    assert report["session_flatten_applicable"] is False
    assert report["entries"] >= 1
    assert report["max_gross"] <= 1.0


def test_signal_event_template_passes_synthetic_clock_on_crypto_perps_4h() -> None:
    from warden.strategy_loader import load_module_from_path

    mod = load_module_from_path(REPO_ROOT / "strategies" / "templates" / "signal_event_template.py")
    report = PREFLIGHT.check_synthetic_clock(
        _crypto_4h_contract(),
        mod,
        {"clv_threshold": 0.85, "volume_ratio_threshold": 2.0, "volume_window_bars": 10, "hold_bars": 4, "weight": 0.20},
    )
    assert report["ok"] is True, report["detail"]
    assert report["session_flatten_applicable"] is False
    assert report["entries"] >= 1
    assert report["max_gross"] <= 1.0
