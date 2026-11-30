"""Generate a deterministic, live-introspected Repository Atlas at ``.repomix/REPO_ATLAS.md``.

Reads only source code, ``contracts/*.yaml``, ``contracts/datasets/*.json``,
``contracts/attestations/*.json``, and a disposable temp SQLite ``ResearchRegistry``
(never touches ``data/holdout/`` or live ``registry/registry.db``).
"""

from __future__ import annotations

import ast
import json
import sqlite3
import sys
import tempfile
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
ATLAS_PATH = REPO_ROOT / ".repomix" / "REPO_ATLAS.md"


def _contracts_section(repo: Path) -> list[str]:
    lines = [
        "## 1. Active Contracts × Dataset Manifests × Attestations",
        "",
        "| Contract ID | Spec | Freq | Val Window | Holdout Start | Selection Group | Tier | Manifest Coverage | Attestation |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    contracts_dir = repo / "contracts"
    for ypath in sorted(contracts_dir.glob("*.yaml")):
        raw = yaml.safe_load(ypath.read_text(encoding="utf-8")) or {}
        cid = str(raw.get("contract_id") or ypath.stem)
        spec_v = f"v{raw.get('spec_version', 1)}"
        freq = str(raw.get("frequency", "?"))
        v_start = str(raw.get("val_start", ""))[:10]
        v_end = str(raw.get("val_end", ""))[:10]
        h_start = str(raw.get("holdout_start", ""))[:10]
        sel_grp = str(raw.get("selection_group_id") or "-")
        tier = str(raw.get("evidence_tier") or "legacy/unset")
        dataset_key = str(raw.get("dataset_id") or cid)

        mpath = contracts_dir / "datasets" / f"{dataset_key}.json"
        if mpath.is_file():
            m = json.loads(mpath.read_text(encoding="utf-8"))
            cov = m.get("coverage") or {}
            cmin = str(cov.get("min", ""))[:10]
            cmax = str(cov.get("max", ""))[:10]
            cov_str = f"{dataset_key} ({cmin}..{cmax})" if cmin or cmax else dataset_key
        else:
            cov_str = f"MISSING ({dataset_key}.json)"

        apath = contracts_dir / "attestations" / f"{cid}.json"
        if apath.is_file():
            att = json.loads(apath.read_text(encoding="utf-8"))
            att_str = str(att.get("verdict") or att.get("state") or "present")
        else:
            att_str = "grandfathered" if spec_v == "v1" else "MISSING"

        lines.append(
            f"| `{cid}` | {spec_v} | {freq} | {v_start}..{v_end} | {h_start} | "
            f"`{sel_grp}` | `{tier}` | {cov_str} | `{att_str}` |"
        )
    lines.append("")
    return lines


def _schema_section() -> list[str]:
    from warden.registry import SCHEMA_VERSION, ResearchRegistry

    with tempfile.TemporaryDirectory(prefix="atlas_reg_") as tmp:
        db_path = Path(tmp) / "registry.db"
        ResearchRegistry(db_path)
        with sqlite3.connect(db_path) as conn:
            uv = int(conn.execute("PRAGMA user_version").fetchone()[0])
            tables = sorted(
                r[0]
                for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
                if not r[0].startswith("sqlite_")
            )
            triggers = {
                r[0]
                for r in conn.execute("SELECT tbl_name FROM sqlite_master WHERE type='trigger'")
            }
            lines = [
                f"## 2. SQLite Ledger Schema (`SCHEMA_VERSION = {SCHEMA_VERSION}`, verified `user_version = {uv}`)",
                "",
                "| Table | Columns | Append-Only Triggers |",
                "|---|---|---|",
            ]
            for tbl in tables:
                cols = conn.execute(f"PRAGMA table_info({tbl})").fetchall()
                has_trig = "yes" if tbl in triggers else "no"
                lines.append(f"| `{tbl}` | {len(cols)} | {has_trig} |")
    lines.append("")
    return lines


def _policy_cli_section() -> list[str]:
    from warden import cli, policy

    allowed = sorted(policy.ALLOWED)
    approval = sorted(policy.APPROVAL)
    mutating = sorted(cli.MUTATING_COMMANDS)
    lines = [
        "## 3. CLI & Policy Authority Matrix",
        "",
        f"- **Read-only (`policy.ALLOWED`, {len(allowed)}):** "
        + ", ".join(f"`{c}`" for c in allowed),
        f"- **Human-gated (`policy.APPROVAL`, {len(approval)}):** "
        + ", ".join(f"`{c}`" for c in approval),
        f"- **Leased mutating (`cli.MUTATING_COMMANDS`, {len(mutating)}):** "
        + ", ".join(f"`{c}`" for c in mutating),
        "",
    ]
    return lines


def _module_section(repo: Path) -> list[str]:
    src_root = repo / "src"
    lines = [
        "## 4. Core Source Modules (`src/warden*`)",
        "",
        "| Module | Lines | Summary | Internal `warden*` Imports |",
        "|---|---|---|---|",
    ]
    for pkg in ("warden", "warden_ops", "warden_evidence"):
        pkg_dir = src_root / pkg
        if not pkg_dir.is_dir():
            continue
        for py_path in sorted(pkg_dir.rglob("*.py")):
            rel = py_path.relative_to(repo).as_posix()
            text = py_path.read_text(encoding="utf-8")
            n_lines = len(text.splitlines())
            try:
                tree = ast.parse(text)
                doc = (ast.get_docstring(tree) or "").splitlines()[0].strip() if ast.get_docstring(tree) else "-"
                imps: set[str] = set()
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for a in node.names:
                            if a.name.startswith("warden"):
                                imps.add(a.name)
                    elif isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("warden"):
                        imps.add(node.module)
                imp_str = ", ".join(f"`{m}`" for m in sorted(imps)[:6])
                if len(imps) > 6:
                    imp_str += f" (+{len(imps) - 6})"
            except SyntaxError:
                doc, imp_str = "(syntax error)", "-"
            doc = doc.replace("|", "/")[:90]
            lines.append(f"| `{rel}` | {n_lines} | {doc} | {imp_str or '-'} |")
    lines.append("")
    return lines


def build_atlas(repo: Path = REPO_ROOT, out_path: Path = ATLAS_PATH) -> Path:
    src_str = str((repo / "src").resolve())
    if src_str not in sys.path:
        sys.path.insert(0, src_str)

    sections = [
        "# Quant-Lab Compiled Repository Atlas",
        "",
        "> Auto-generated by `scripts/aistudio/build_atlas.py` from live source, contracts, and DDL.",
        "> **Do not hand-edit.** Refresh via `uv run --frozen python scripts/aistudio/build_atlas.py`.",
        "",
        *_contracts_section(repo),
        *_schema_section(),
        *_policy_cli_section(),
        *_module_section(repo),
    ]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(sections), encoding="utf-8")
    return out_path


if __name__ == "__main__":
    written = build_atlas()
    print(f"Wrote {written} ({written.stat().st_size} bytes)")
