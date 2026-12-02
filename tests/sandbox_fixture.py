"""Synthetic sandbox inputs shared by compiler and promotion behavioral contracts."""
from __future__ import annotations

import hashlib
import hmac
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import polars as pl
import pytest
from committed_lake_fixture import commit_fixture
from warden.compile import compile_data_requirement

START = datetime(2021, 1, 1, tzinfo=UTC)
FENCE = datetime(2021, 1, 4, tzinfo=UTC)
POLICY_REL = "contracts/policy/venue_policy.yaml"
MANIFEST_FILE = ".warden_manifest.sha256"


def minute_rows(total_minutes: int, base_cents: int = 10_000) -> list[dict]:
    """A deterministic integer-cent walk over *absolute* minute indices.

    Dispersed enough that the MAD return gate is meaningful (a near-constant series makes
    every z-score infinite) and large enough that a two-bar holding clears the fixture's cost
    hurdle, and hand-checkable: ``open_i == close_{i-1}``, high/low are the bar's own
    extremes and volume cycles 1..3.
    """
    closes = [base_cents]
    for index in range(1, total_minutes):
        # +/-7 cents on a 100.00 price is +/-7bp per minute: dispersed enough for the MAD gate
        # and large enough that a two-bar holding clears the fixture's cost hurdle.
        step = ((index * 1103515245 + 12345) >> 8) % 15 - 7
        closes.append(closes[-1] + (step if step else (1 if index % 2 else -1)))
    rows = []
    for index, close in enumerate(closes):
        previous = closes[index - 1] if index else close
        rows.append(
            {
                "open": previous / 100.0,
                "high": (max(previous, close) + 1) / 100.0,
                "low": (min(previous, close) - 1) / 100.0,
                "close": close / 100.0,
                "volume": float(1 + index % 3),
            }
        )
    return rows


def minute_frame(
    symbol: str, first: datetime, minutes: int, *, first_index: int = 0, base_cents: int = 10_000
) -> pl.DataFrame:
    rows = minute_rows(first_index + minutes, base_cents)[first_index: first_index + minutes]
    return pl.DataFrame(
        [{"timestamp": first + timedelta(minutes=index), "asset": symbol, **row}
         for index, row in enumerate(rows)]
    )


def make_lake(
    root: Path,
    *,
    symbols: tuple[str, ...] = ("EURUSD", "GBPUSD"),
    days: tuple[str, ...] = ("01", "02", "03"),
    per_day: int = 60 * 24,
    partitions: tuple[str, ...] | None = None,
    asset_class: str = "fx",
    cadence: str = "minute",
    acceptance: bool = True,
    catalog_identity: str = "lane-j-fixture-catalog",
) -> Path:
    """A synthetic minute lake: ``<key>/year=/month=/day=/part-0.parquet`` plus metadata."""
    (root / ".catalog").mkdir(parents=True, exist_ok=True)
    (root / ".metadata").mkdir(parents=True, exist_ok=True)
    entries = []
    for symbol in symbols:
        key = f"forex_{cadence}_{symbol}" if asset_class == "fx" else f"crypto_futures_ohlcv_{cadence}_HYPERLIQUID_{symbol}_PERP"
        entry_partitions: list[str] = []
        cursor = START
        if partitions is not None:
            for partition in partitions:
                path = root / key / partition / "part-0.parquet"
                path.parent.mkdir(parents=True, exist_ok=True)
                minute_frame(symbol, START, per_day).write_parquet(path)
                entry_partitions.append(f"{key}/{partition}")
        else:
            for offset, day in enumerate(days):
                relative = f"year=2021/month=01/day={day}"
                path = root / key / relative / "part-0.parquet"
                path.parent.mkdir(parents=True, exist_ok=True)
                minute_frame(symbol, cursor, per_day, first_index=offset * per_day).write_parquet(path)
                entry_partitions.append(f"{key}/{relative}")
                cursor += timedelta(days=1)
        if partitions is not None:
            cursor = START + timedelta(days=len(partitions))
        entries.append(
            {
                "dataset_key": key,
                "asset_class": asset_class,
                "sub_family": "g10_fx" if asset_class == "fx" else "majors",
                "frequency": cadence,
                "entry_identity": hashlib.sha256(f"{key}:entry".encode()).hexdigest(),
                "consumer_identity": hashlib.sha256(f"{key}:consumer".encode()).hexdigest(),
                "acceptance": {
                    "present": acceptance,
                    "relative_path": f".acceptance/{key}/dataset.json",
                    "sha256": hashlib.sha256(f"{key}:acceptance".encode()).hexdigest() if acceptance else None,
                },
            }
        )
        (root / ".metadata" / f"{key}.json").write_text(
            json.dumps(
                {
                    "dataset_key": key,
                    "first_timestamp": START.isoformat(),
                    "last_timestamp": (cursor - timedelta(minutes=1)).isoformat(),
                    "partitions": entry_partitions,
                }
            ),
            encoding="utf-8",
        )
    (root / ".catalog" / "research-dataset-catalog.json").write_text(
        json.dumps(
            {
                "schema_version": 2,
                "catalog_identity": catalog_identity,
                "consumer_contract": "fixture",
                "policy_identity": "fixture",
                "resolutions": [],
                "entries": entries,
            },
            indent=1,
        ),
        encoding="utf-8",
    )
    commit_fixture(root)
    return root


def data_requirement(**overrides) -> dict:
    document = {
        "asset_class": "fx",
        "frequency": "1h",
        "symbols": ["EURUSD"],
        "min_start": START.isoformat(),
        "price_basis": "ohlcv",
        "execution_mode": "NEXT_BAR",
    }
    document.update(overrides)
    return document


def compile_artifact(repo: Path, lake: Path, requirement: dict | None = None, **kwargs):
    from warden.market_data import read_parquet_bytes

    return compile_data_requirement(
        requirement or data_requirement(),
        repo_root=repo,
        lake_root=lake,
        parquet_reader=read_parquet_bytes,
        **kwargs,
    )


def file_tree(root: Path) -> dict[str, bytes]:
    """Every file in the fixture repo except the CLI's own audit trail of the attempt."""
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file() and not path.relative_to(root).as_posix().startswith(".workspace/audit/")
    }


def sign_repo(repo: Path, monkeypatch: pytest.MonkeyPatch, *, fixture_key: str) -> None:
    """Sign only the protected files in a disposable synthetic repository."""
    from warden_ops.integrity import generate_manifest

    monkeypatch.setenv("WARDEN_HUMAN_SIGNING_KEY", fixture_key)
    content = generate_manifest(repo)
    digest = hmac.new(fixture_key.encode(), content.encode(), hashlib.sha256).hexdigest()
    (repo / f"{MANIFEST_FILE}.sig").write_text(digest + "\n", encoding="ascii")


def write_policy(
    repo: Path, monkeypatch: pytest.MonkeyPatch, document: str, *, fixture_key: str
) -> Path:
    policy = repo / POLICY_REL
    policy.parent.mkdir(parents=True, exist_ok=True)
    policy.write_text(document, encoding="utf-8")
    sign_repo(repo, monkeypatch, fixture_key=fixture_key)
    return policy


def make_workspace(
    root: Path, monkeypatch: pytest.MonkeyPatch, *, policy: str, fixture_key: str,
    symbols: tuple[str, ...] = ("EURUSD", "GBPUSD"),
    catalog_identity: str = "lane-j-fixture-catalog",
) -> tuple[Path, Path]:
    repo = root / "repo"
    repo.mkdir()
    lake = make_lake(root / "lake", symbols=symbols, catalog_identity=catalog_identity)
    write_policy(repo, monkeypatch, policy, fixture_key=fixture_key)
    return repo, lake


def last_json(capsys: pytest.CaptureFixture[str]) -> dict:
    """The one JSON envelope a ``--json`` run prints (sentinels and prose are not JSON)."""
    out = capsys.readouterr().out
    start = out.find("{")
    if start < 0:
        raise AssertionError(f"no JSON envelope in output: {out!r}")
    payload, _end = json.JSONDecoder().raw_decode(out[start:])
    return payload
