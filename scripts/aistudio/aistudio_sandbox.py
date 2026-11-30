"""AI Studio sandbox bootstrap, synthetic market/ledger generators, and PR-handoff verifier.

Designed to run inside Google AI Studio's Python execution sandbox after unpacking a
``--parsable-style`` Repomix XML bundle, with zero required third-party packages.
"""

from __future__ import annotations

import ast
import hashlib
import importlib
import math
import random
import sqlite3
import sys
import tempfile
import xml.etree.ElementTree as ET
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any


def unpack_repomix(xml_path: str | Path, dest: str | Path = "/tmp/quant-lab") -> dict[str, Any]:
    """Extract all ``<file path="...">`` nodes from a Repomix XML into ``dest``."""
    src = Path(xml_path)
    out_root = Path(dest)
    tree = ET.parse(src)
    root = tree.getroot()

    written = 0
    for node in root.findall(".//file"):
        rel = node.attrib.get("path", "").strip()
        if not rel:
            continue
        target = (out_root / rel).resolve()
        if not target.is_relative_to(out_root.resolve()):
            raise ValueError(f"Unsafe relative path in Repomix XML: {rel!r}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(node.text or "", encoding="utf-8")
        written += 1

    return {"dest": str(out_root.resolve()), "files_written": written}


def probe_env() -> dict[str, Any]:
    """Report available Python packages in the current execution sandbox."""
    packages = (
        "numpy",
        "scipy",
        "pandas",
        "polars",
        "pyarrow",
        "pydantic",
        "yaml",
        "pytest",
        "ml4t.backtest",
        "ml4t.diagnostic",
    )
    available: dict[str, str | None] = {}
    for pkg in packages:
        try:
            mod = importlib.import_module(pkg)
            available[pkg] = str(getattr(mod, "__version__", "installed"))
        except ImportError:
            available[pkg] = None
    return {
        "python": sys.version.split()[0],
        "packages": available,
    }


def bootstrap(xml_path: str | Path, dest: str | Path = "/tmp/quant-lab") -> dict[str, Any]:
    """Unpack Repomix XML, wire ``sys.path``, and return environment capabilities."""
    unpacked = unpack_repomix(xml_path, dest=dest)
    out_root = Path(dest).resolve()
    for sub in (out_root / "src", out_root / "scripts" / "aistudio", out_root):
        s = str(sub)
        if s not in sys.path:
            sys.path.insert(0, s)
    return {**unpacked, "env": probe_env()}


def _freq_step(freq: str) -> tuple[timedelta, int]:
    mapping = {
        "1d": (timedelta(days=1), 1),
        "4h": (timedelta(hours=4), 6),
        "1h": (timedelta(hours=1), 24),
        "1m": (timedelta(minutes=1), 1440),
    }
    if freq not in mapping:
        raise ValueError(f"Unsupported frequency {freq!r}; choose from {sorted(mapping)}")
    return mapping[freq]


def make_synthetic_panel(
    *,
    freq: str = "4h",
    n_days: int = 365,
    assets: tuple[str, ...] = ("AAA", "BBB", "CCC"),
    regime: str = "orthogonal",
    seed: int = 42,
    start: str = "2024-01-01T00:00:00Z",
    out_parquet: str | Path | None = None,
) -> Any:
    """Generate a deterministic synthetic OHLCV + funding panel for AI Studio tests.

    Regimes:
      - ``"orthogonal"``: independent positive-drift streams per asset.
      - ``"correlated"``: second asset ~0.65 correlated with first asset.
      - ``"lottery"``: 3% tail spike days with zero median edge.
      - ``"sparse_alpha"``: active ~20% of days with positive edge.

    Returns a ``polars.DataFrame`` if polars is installed, else ``pandas.DataFrame`` or ``list[dict]``.
    """
    step, bars_per_day = _freq_step(freq)
    n_bars = int(n_days) * bars_per_day
    t0 = datetime.fromisoformat(start).astimezone(UTC)
    rng = random.Random(seed)
    scale = 1.0 / math.sqrt(bars_per_day)

    base_z = [rng.gauss(0.0, 1.0) for _ in range(n_bars)]
    rows: list[dict[str, Any]] = []

    for idx, asset in enumerate(assets):
        price = 100.0 + 25.0 * idx
        for b in range(n_bars):
            ts = t0 + step * b
            z_own = rng.gauss(0.0, 1.0)
            if idx == 0:
                z = base_z[b]
            elif regime == "correlated" and idx == 1:
                z = 0.65 * base_z[b] + math.sqrt(1.0 - 0.65**2) * z_own
            else:
                z = z_own

            if regime == "lottery":
                ret = 0.08 if (b % 33 == 0 and idx == 0) else (-0.002 + 0.005 * scale * z)
            elif regime == "sparse_alpha":
                active = (b % 5) == 0
                ret = (0.0025 * scale + 0.006 * scale * z) if active else (0.001 * scale * z)
            else:
                mu = (0.0006 + 0.0002 * idx) / bars_per_day
                sd = (0.006 + 0.002 * idx) * scale
                ret = mu + sd * z

            close = max(1e-6, price * (1.0 + ret))
            rows.append(
                {
                    "timestamp": ts,
                    "asset": asset,
                    "open": price,
                    "high": max(price, close) * 1.001,
                    "low": min(price, close) * 0.999,
                    "close": close,
                    "volume": 1_000_000.0,
                    "funding_rate": 0.0001 if (b % (8 * max(1, bars_per_day // 24)) == 0) else 0.0,
                }
            )
            price = close

    out_obj: Any = rows
    try:
        import polars as pl

        df = (
            pl.DataFrame(rows)
            .sort(["timestamp", "asset"])
            .with_columns(pl.col("timestamp").cast(pl.Datetime("us", "UTC")))
        )
        if out_parquet is not None:
            Path(out_parquet).parent.mkdir(parents=True, exist_ok=True)
            df.write_parquet(out_parquet)
        return df
    except ImportError:
        pass

    try:
        import pandas as pd

        df_pd = pd.DataFrame(rows).sort_values(["timestamp", "asset"]).reset_index(drop=True)
        if out_parquet is not None:
            Path(out_parquet).parent.mkdir(parents=True, exist_ok=True)
            df_pd.to_parquet(out_parquet, index=False)
        return df_pd
    except ImportError:
        return out_obj


def make_synthetic_registry(db_path: str | Path | None = None) -> tuple[Path, Any]:
    """Create a fresh disposable ``ResearchRegistry`` on disk (or temp path)."""
    from warden.registry import ResearchRegistry

    target = (
        Path(db_path)
        if db_path is not None
        else Path(tempfile.mkdtemp(prefix="aistudio_reg_")) / "registry.db"
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    return target, ResearchRegistry(target)


def check_sqlite_schema(db_path: str | Path) -> dict[str, Any]:
    """Inspect tables, triggers, and ``PRAGMA user_version`` on a SQLite registry."""
    with sqlite3.connect(db_path) as conn:
        uv = int(conn.execute("PRAGMA user_version").fetchone()[0])
        tables = sorted(
            r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        )
        triggers = sorted(
            r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='trigger'")
        )
    return {"user_version": uv, "tables": tables, "triggers": triggers}


def verify_handoff(xml_text: str, *, base_dir: str | Path = "/tmp/quant-lab") -> dict[str, Any]:
    """Validate a ``<pr_handoff>`` XML against unpacked files before emitting it.

    Checks:
      1. XML parses cleanly.
      2. Every ``action="edit"`` ``<search>`` block appears **exactly once** in ``base_dir/<path>``.
      3. Every resulting ``.py`` file (both edited and created) passes ``ast.parse``.
    """
    root = ET.fromstring(xml_text)
    base = Path(base_dir)
    checked_files: list[str] = []
    errors: list[str] = []

    for fnode in root.findall("./files/file"):
        rel = fnode.attrib["path"]
        action = fnode.attrib.get("action", "edit")
        target = base / rel

        if action == "create":
            cnode = fnode.find("content")
            content = (cnode.text if cnode is not None else "") or ""
            if rel.endswith(".py"):
                try:
                    ast.parse(content, filename=rel)
                except SyntaxError as exc:
                    errors.append(f"{rel}: SyntaxError in created file: {exc}")
            checked_files.append(rel)
            continue

        if not target.is_file():
            errors.append(f"{rel}: target file not found under {base}")
            continue
        text = target.read_text(encoding="utf-8")
        for idx, hnode in enumerate(fnode.findall("hunk"), start=1):
            search = hnode.findtext("search") or ""
            replace = hnode.findtext("replace") or ""
            count = text.count(search)
            if count != 1:
                errors.append(f"{rel} hunk #{idx}: expected 1 match for <search>, found {count}")
            else:
                text = text.replace(search, replace, 1)
        if rel.endswith(".py"):
            try:
                ast.parse(text, filename=rel)
            except SyntaxError as exc:
                errors.append(f"{rel}: SyntaxError after applying hunks: {exc}")
        checked_files.append(rel)

    digest = hashlib.sha256(xml_text.encode("utf-8")).hexdigest()[:12]
    return {
        "ok": not errors,
        "checked_files": checked_files,
        "errors": errors,
        "handoff_sha256_prefix": digest,
    }
