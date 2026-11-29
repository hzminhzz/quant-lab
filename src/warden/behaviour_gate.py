"""Admission gate: a rules candidate must show it trades before it may spend the one-shot screen.

The behavioural preflight (`scripts/preflight_behaviour.py`) writes a report next to the spec it ran
against. This module is the check that makes that report load-bearing: `run_stage1_screen` calls
`require_behaviour_receipt` before it reserves the screen slot, so a candidate that has never placed an
order on the shipped clock cannot consume the only scientific read the hypothesis gets.

It is scoped to the protocol that can produce the evidence. A model candidate (`pipeline` +
`build_estimator`) cannot be exercised by a rules fixture, so the gate records `not_applicable` against
its protocol rather than pretending to have checked it — a named gap, not a silent pass.

The receipt is bound to the module's **recomputed** bytes: a report from an earlier revision of the same
path is refused, which is the ordinary way this evidence would go stale.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

REQUIRED_CHECKS = ("real_train", "synthetic_clock")
RECEIPT_SUFFIX = ".behaviour.json"
PROTOCOL_KIND = "BEHAVIOURAL"


def receipt_path_for(spec_path: Path) -> Path:
    """The report belongs beside the spec, so a committed spec carries its evidence."""
    spec_path = Path(spec_path)
    return spec_path.with_name(spec_path.stem + RECEIPT_SUFFIX)


def _digest(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require_behaviour_receipt(
    *, spec_path: Path, module_path: Path, protocol: str, family: str
) -> dict[str, Any]:
    """Refuse a rules candidate without a passing behavioural report for its exact module bytes."""
    if protocol != "causal_rules":
        return {"status": "not_applicable", "protocol": protocol, "family": family}

    path = receipt_path_for(spec_path)
    if not path.is_file():
        raise ValueError(
            "rules candidate has no behavioural preflight receipt at "
            f"{path}; run `uv run --frozen python scripts/preflight_behaviour.py {spec_path} "
            "--json > " + str(path) + "` (drop the trailing sentinel line) before screening"
        )
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"behavioural receipt is unreadable: {exc}") from exc
    if not isinstance(report, dict):
        raise TypeError(f"behavioural receipt must be a JSON object, got {type(report).__name__}")
    if report.get("kind") != PROTOCOL_KIND:
        raise ValueError("behavioural receipt must be the BEHAVIOURAL report from preflight_behaviour")
    if report.get("ok") is not True:
        raise ValueError("behavioural receipt did not pass; fix the module rather than screening it")
    checks = report.get("checks")
    if not isinstance(checks, dict):
        raise TypeError("behavioural receipt must carry a checks object")
    missing = [name for name in REQUIRED_CHECKS if name not in checks]
    if missing:
        raise ValueError(f"behavioural receipt is missing required checks: {missing}")
    failed = [name for name in REQUIRED_CHECKS if not (checks[name] or {}).get("ok")]
    if failed:
        raise ValueError(f"behavioural receipt records failed checks: {failed}")
    actual = _digest(module_path)
    if report.get("strategy_source_sha256") != actual:
        raise ValueError(
            "behavioural receipt is for different module bytes "
            f"({str(report.get('strategy_source_sha256'))[:12]} != {actual[:12]}); re-run the preflight "
            "against the module you are screening"
        )
    return {
        "status": "verified",
        "source": "preflight_behaviour/v1",
        "receipt": str(path),
        "module_sha256": actual,
        "checks": list(REQUIRED_CHECKS),
    }
