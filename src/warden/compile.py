"""Compile a ``compile_required`` :class:`DataRequirement` into a sandbox artifact (#117).

Lane I answers *which* data a strategy needs and whether an existing signed contract
already carries it.  This module is the write path it deliberately leaves out: when the
answer is ``compile_required``, one fenced exploratory Parquet, one v2 sandbox contract
and one dataset manifest are produced — and nothing else.

What a compile is allowed to decide, and what it may not:

=====================  ==========================================================
signed venue policy    costs, leverage, fences (train/val/holdout), the
                       ``selection_group_id``.  Injected; never overridable.
requirement            asset class, sub-family, symbol basket, frequency,
                       ``min_start``, price basis, execution mode.
this module            deterministic mechanics only (labels, embargo, delay,
                       folds, bars per year, quality tolerances), each recorded
                       in the manifest so a reviewer can diff them.
=====================  ==========================================================

The fence is the whole point.  ``holdout_start`` is the wall: a compile reads only raw
partitions that end at or before it (names first, bytes second), asserts that no input row
reaches it, requires the fence to sit on the target bar grid, and then proves that every
emitted bar *closes* at or before it.  A fence that would straddle one bar is a refusal —
silently truncating the trailing bucket is exactly the leak this ticket exists to stop.

Write-once: the three artifacts are created with ``O_EXCL`` and never overwritten.  A
second compile of the same requirement re-verifies the recorded Parquet digest, the raw
Merkle root (recomputed over the exact input files), the spec digest, the policy digest,
the fence and the contract bytes; identical evidence reuses the artifact and changes no
byte, anything else raises :class:`CompileWriteOnce` naming the field that moved.
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path, PurePosixPath
from typing import Any

import polars as pl
import yaml

from warden.contracts import FREQUENCY_BAR_DURATION, EvaluationContract, canonical_json
from warden.resolve import (
    DECISION_COMPILE_REQUIRED,
    DECISION_FAIL_CLOSED,
    DECISION_REUSE_SIGNED,
    DataRequirement,
    ResolutionReport,
    generation_leaf_path,
    load_requirement,
    resolve_data_requirement,
    resolve_auxiliary_generation,
)
from warden_evidence.dataset_builder.build import build_dataset
from warden_evidence.dataset_builder.containment import (
    LocalRawFileSystem,
)
from warden_evidence.dataset_builder.merkle import merkle_sha256
from warden_evidence.dataset_builder.spec import parse_dataset_spec
from warden_ops.venue_policy import (
    VenuePolicy,
    VenuePolicyError,
    load_venue_policy,
    require_selection_group,
)

__all__ = [
    "ARTIFACT_CONTRACT",
    "POLICY_OWNED_KEYS",
    "CompileError",
    "CompileFenceError",
    "CompileGap",
    "CompileNotRequired",
    "CompileRefused",
    "CompileWriteOnce",
    "CompiledArtifact",
    "compile_data_requirement",
    "verify_training_requirement",
]

#: Tensor the manifest's ``sandbox`` block is written under.  Promotion (lane K) validates
#: this exact version; a different schema is a different artifact contract.
ARTIFACT_SCHEMA = "spec109.sandbox-artifact.v1"

#: Keys that belong to the signed venue policy.  An agent-supplied value for any of them is
#: refused *before* the first read: the policy is the evaluator's, not the researcher's.
#: Only keys the policy actually carries belong here — ``min_expected_move_to_cost_ratio`` is
#: a contract dataclass default the compiler never sets, so it is refused as a non-knob
#: rather than described as policy-owned (review B2).
POLICY_OWNED_KEYS = frozenset(
    {
        "taker_fee_bps",
        "slippage_bps",
        "funding_bps_per_8h",
        "allow_leverage",
        "max_gross_leverage",
        "train_start",
        "val_start",
        "val_end",
        "holdout_start",
        "holdout_end",
        "selection_group_id",
        "selection_groups",
        "policy_sha256",
    }
)

#: Canonical exploratory roots.  The dataset lives under ``data/``; the contract and its
#: manifest share the one sandbox namespace so a reader can tell them from production
#: evidence by path alone, and so a compile never invalidates the human-signed manifest.
PARQUET_DIR = "data/exploratory/sandbox"
SANDBOX_CONTRACTS_DIR = "contracts/sandbox"
SANDBOX_MANIFEST_DIR = "contracts/sandbox/datasets"
HOLDOUT_DIR = "data/holdout/sandbox"
SANDBOX_README = "contracts/sandbox/README.md"

#: Percent move a single target bar may carry before the gate refuses the panel.  These are
#: *data-quality* tolerances (a compiled artifact never silently accepts a broken feed), by
#: target frequency, not research policy.
MAX_ABS_BAR_RETURN = {
    "1m": 0.02,
    "5m": 0.02,
    "15m": 0.05,
    "30m": 0.05,
    "1h": 0.10,
    "4h": 0.20,
    # A new 12h cadence retains the stricter existing intraday ceiling.
    "12h": 0.20,
    "1d": 0.25,
}
#: A market domain whose bar returns are legitimately fatter than the generic table, in
#: the same data-quality sense: these are tolerances for a broken feed, not a research
#: policy.  An equity index quotes through halts and reopening repricings, so a 1m bar can
#: carry a real multi-percent move (observed maximum on the committed index proxy is 7.33%,
#: 2020-03-16); ES price limits bound a genuine one-minute move well under 10%, and a feed
#: scaling error is far above it.  Keeping the generic 2% would silently force the genuine
#: crash bars to be dropped as "anomalies", which is the opposite of data quality.
MAX_ABS_BAR_RETURN_BY_DOMAIN: dict[tuple[str, str], float] = {("indices", "1m"): 0.10}
#: MAD return-outlier threshold in robust standard deviations.
MAD_THRESHOLD = 8.0
#: Share of bars that may sit beyond that threshold.  Intraday equity-index returns are
#: fat-tailed by construction (the committed proxy runs ~1.1% of bars past 8 robust sigma),
#: so a count-based refusal would reject every honest session feed while a broken one would
#: exceed this share by orders of magnitude.  Zero elsewhere keeps the historic strictness.
MAD_OUTLIER_RATE_BY_DOMAIN: dict[tuple[str, str], float] = {("indices", "1m"): 0.02}
#: Fraction of the declared window the source grid must actually carry.  A 24/7 venue is
#: near-total; a five-session market week is 5/7 = 0.714, so 0.60 leaves holidays on top.
MIN_COVERAGE = {"crypto_perps": 0.98, "default": 0.60}
#: ML4T ``FeedSpec`` calendar per asset class.  Recorded, never used to shift a bar: a
#: compiled artifact declares no ``daily_roll_anchor``, so the UTC grid is the bar grid.
SESSION_CALENDAR = {
    "crypto_perps": "CRYPTO",
    "fx": "FX_24x5",
    "indices": "CME_Equity",
    "metals": "CME_FX",
    "commodities": "24/7",
    "multi_asset": "24/7",
}
#: Declared simulation mechanics.  A requirement cannot choose these (it has no field for
#: them) and the policy does not own them; the manifest records them verbatim so a reviewer
#: reads the same numbers the contract was frozen with.
MECHANICS = {
    "n_folds": 4,
    "label_horizon_bars": 1,
    "embargo_bars": 1,
    "execution_delay_bars": 1,
}


class CompileError(ValueError):
    """The compile could not produce an artifact."""


class CompileRefused(CompileError):
    """The request is refused before the first read or write (policy, override, input)."""


class CompileGap(CompileError):
    """The resolver answered ``fail_closed``: the requirement is not satisfiable."""

    def __init__(self, report: ResolutionReport) -> None:
        self.report = report
        gap = report.gap or {}
        super().__init__(
            f"data requirement is not satisfiable: {report.reason}: "
            f"{gap.get('detail', 'no detail')}"
        )


class CompileNotRequired(CompileError):
    """The resolver answered ``reuse_signed``: there is nothing to compile."""

    def __init__(self, report: ResolutionReport) -> None:
        self.report = report
        matched = report.matched_contract or {}
        super().__init__(
            f"a signed contract already carries this requirement "
            f"({matched.get('contract_id')}, {report.reason}); nothing to compile"
        )


class CompileFenceError(CompileError):
    """The fence cannot be held: a bar, a partition or the window would cross it."""


class CompileWriteOnce(CompileError):
    """The artifact exists and its evidence is not identical; write-once refuses the write."""


#: What lane K must validate on a compiled artifact before promoting it, in the manifest's
#: own vocabulary.  Exposed as data (not prose alone) so a promotion test can assert it.
ARTIFACT_CONTRACT: dict[str, Any] = {
    "schema": ARTIFACT_SCHEMA,
    "qualification_eligible": False,
    "paths": {
        "parquet": f"{PARQUET_DIR}/<dataset_id>.parquet",
        "contract": f"{SANDBOX_CONTRACTS_DIR}/<contract_id lower>.yaml",
        "manifest": f"{SANDBOX_MANIFEST_DIR}/<CONTRACT_ID>.json",
        "holdout": f"{HOLDOUT_DIR}/<dataset_id>.parquet (declared, never written)",
    },
    "manifest_fields": {
        "sha256": "SHA-256 of the Parquet bytes; equals the contract's data_snapshot_sha256",
        "spec_sha256": "digest of the compiled DatasetSpec (recompilation identity)",
        "raw_inputs_merkle_sha256": "Merkle root over the exact raw files read",
        "raw_inputs": "one {path, bytes, sha256} record per raw file read",
        "dataset.assets": "the compiled basket, sorted",
        "dataset.first_bar": "first emitted bar label (UTC)",
        "dataset.last_bar": "last emitted bar label; + one interval must be <= the fence",
        "dataset.price_basis": "the requirement's price basis",
        "sandbox.requirement": "the normalised requirement the artifact was compiled for",
        "sandbox.requirement_sha256": "digest of that requirement",
        "sandbox.policy.sha256": "digest of the signed venue policy injected",
        "sandbox.policy.rules": "the cost/leverage floors the contract was frozen with",
        "sandbox.policy.selection_group_id": "the policy-derived search-debt group",
        "sandbox.fence": (
            "holdout_start, the grid, the last bar close, the fence state and "
            "partition_policy (a straddling partition is excluded whole, never sliced)"
        ),
        "sandbox.lake.excluded_partitions": (
            "partitions not read: before the window, at or after the fence, or straddling it"
        ),
        "sandbox.lake.catalog_identity": "lake catalogue provenance",
        "sandbox.lake.acceptance": "per-store acceptance identity from the catalogue",
        "sandbox.contract_sha256": (
            "SHA-256 of the compiled contract document; the contract pins this manifest's "
            "Parquet digest, so it is built from that digest and recorded here — promotion "
            "compares it to the bytes it copies, which binds every contract field to the "
            "compile (not just the Parquet pin)"
        ),
        "sandbox.contract_spec_hash": (
            "derived: load the sandbox contract and call spec_hash() — the contract's own bytes "
            "are pinned by sandbox.contract_sha256"
        ),
    },
    "promotion_requires": [
        "the sandbox contract and this manifest still exist at their recorded paths",
        "the Parquet digest, raw-input Merkle root and spec digest still match",
        "the lake catalogue provenance still resolves for every recorded dataset_key",
        "sandbox.policy.sha256 equals the current signed venue policy digest",
        "the contract is unexpired and sandbox.fence.holdout_start is still the fence",
        "the contract is not already promoted (one promotion per contract id)",
    ],
}


@dataclass(frozen=True)
class CompiledArtifact:
    """One compiled sandbox artifact, described by every digest that binds it."""

    contract_id: str
    dataset_id: str
    requirement: dict[str, Any]
    requirement_sha256: str
    parquet_path: str
    parquet_sha256: str
    contract_path: str
    contract_sha256: str
    contract_spec_hash: str
    manifest_path: str
    manifest_sha256: str
    spec_sha256: str
    raw_inputs_merkle_sha256: str
    raw_inputs: tuple[dict[str, Any], ...]
    policy_sha256: str
    selection_group_id: str
    fence: str
    window_start: str
    first_bar: str
    last_bar: str
    last_bar_close: str
    rows: int
    assets: tuple[str, ...]
    frequency: str
    source_frequency: str
    price_basis: str
    lake: dict[str, Any] = field(default_factory=dict)
    reused: bool = False

    def to_dict(self) -> dict[str, Any]:
        payload = {
            "contract_id": self.contract_id,
            "dataset_id": self.dataset_id,
            "decision": DECISION_COMPILE_REQUIRED,
            "requirement": self.requirement,
            "requirement_sha256": self.requirement_sha256,
            "parquet_path": self.parquet_path,
            "parquet_sha256": self.parquet_sha256,
            "contract_path": self.contract_path,
            "contract_sha256": self.contract_sha256,
            "contract_spec_hash": self.contract_spec_hash,
            "manifest_path": self.manifest_path,
            "manifest_sha256": self.manifest_sha256,
            "spec_sha256": self.spec_sha256,
            "raw_inputs_merkle_sha256": self.raw_inputs_merkle_sha256,
            "raw_inputs": [dict(record) for record in self.raw_inputs],
            "policy_sha256": self.policy_sha256,
            "selection_group_id": self.selection_group_id,
            "fence": self.fence,
            "window_start": self.window_start,
            "first_bar": self.first_bar,
            "last_bar": self.last_bar,
            "last_bar_close": self.last_bar_close,
            "rows": self.rows,
            "assets": list(self.assets),
            "frequency": self.frequency,
            "source_frequency": self.source_frequency,
            "price_basis": self.price_basis,
            "lake": dict(self.lake),
            "reused": self.reused,
            "qualification_eligible": False,
        }
        return payload


# ---------------------------------------------------------------------------
# refusals that must precede every read and write
# ---------------------------------------------------------------------------


def _refuse_overrides(overrides: Mapping[str, Any] | None) -> None:
    """Refuse an agent-supplied value for anything the signed policy (or nobody) owns."""
    if not overrides:
        return
    named = sorted(str(key) for key in overrides)
    owned = [key for key in named if key in POLICY_OWNED_KEYS]
    if owned:
        raise CompileRefused(
            f"override(s) {owned} belong to the signed venue policy: costs, leverage, fences "
            "and selection_group_id are injected from contracts/policy/venue_policy.yaml, and "
            "an agent-supplied value is refused before any file is written"
        )
    raise CompileRefused(
        f"override(s) {named} are not compile knobs: a compiled artifact's mechanics are "
        "fixed by the requirement and the signed venue policy; nothing was written"
    )


def _trusted_policy(root: Path, report: ResolutionReport) -> VenuePolicy:
    """The one signed policy, or a refusal — never a default and never a caller's object."""
    try:
        policy = load_venue_policy(root)
    except VenuePolicyError as exc:
        raise CompileRefused(
            f"cannot inject standards: the signed venue policy is not trusted ({exc})"
        ) from exc
    recorded = report.to_dict()["policy"]
    if recorded.get("sha256") and recorded["sha256"] != policy.sha256:
        raise CompileRefused(
            "the resolution report was produced under a different policy digest "
            f"({recorded['sha256'][:12]}... != {policy.sha256[:12]}...); re-resolve and compile "
            "under one policy"
        )
    return policy


# ---------------------------------------------------------------------------
# window and fence arithmetic
# ---------------------------------------------------------------------------


def _interval(frequency: str) -> timedelta:
    return FREQUENCY_BAR_DURATION[frequency]


def _align_up(start: datetime, frequency: str) -> datetime:
    """Round ``start`` up to the target bar grid (a lower bound may only move later)."""
    seconds = int(_interval(frequency).total_seconds())
    epoch = int(start.timestamp())
    remainder = epoch % seconds
    return start if remainder == 0 else start + timedelta(seconds=seconds - remainder)


def _window(requirement: DataRequirement, policy: VenuePolicy, *, training_only: bool = False) -> tuple[datetime, datetime]:
    """Use the authenticated policy; training verification narrows the fence to val_start."""
    frequency = requirement.frequency
    fence = policy.val_start if training_only else policy.holdout_start
    interval = _interval(frequency)
    if int(fence.timestamp()) % int(interval.total_seconds()):
        raise CompileFenceError(
            f"the holdout fence {fence.isoformat()} is not on the {frequency} bar grid "
            f"({int(interval.total_seconds())}s): the last emitted bar would straddle the fence, "
            "and a compile refuses to truncate it"
        )
    start = _align_up(requirement.min_start, frequency)
    if start >= fence:
        raise CompileFenceError(
            f"the compiled window start {start.isoformat()} is at or after the holdout fence "
            f"{fence.isoformat()}: no bar can be emitted before the fence"
        )
    if start >= policy.val_start:
        raise CompileRefused(
            f"min_start {requirement.min_start.isoformat()} compiles to {start.isoformat()}, at or "
            f"after the policy val_start {policy.val_start.isoformat()}: the artifact would hold "
            "no training bar"
        )
    return start, fence


# ---------------------------------------------------------------------------
# lake reading plan: which partitions may be opened, decided by name first
# ---------------------------------------------------------------------------


def _partition_bounds(values: Mapping[str, int]) -> tuple[datetime, datetime] | None:
    year = values.get("year")
    month = values.get("month")
    day = values.get("day")
    if year is None:
        return None
    if month is None:
        return datetime(year, 1, 1, tzinfo=UTC), datetime(year + 1, 1, 1, tzinfo=UTC)
    if day is None:
        start = datetime(year, month, 1, tzinfo=UTC)
        return start, (datetime(year + 1, 1, 1, tzinfo=UTC) if month == 12
                       else datetime(year, month + 1, 1, tzinfo=UTC))
    start = datetime(year, month, day, tzinfo=UTC)
    return start, start + timedelta(days=1)


def _catalogue_provenance(
    lake_root: Path, dataset_keys: Iterable[str]
) -> dict[str, Any]:
    """The catalogue facts a promotion must be able to re-check, per store."""
    catalog_path = lake_root / ".catalog" / "research-dataset-catalog.json"
    payload: dict[str, Any] = {
        "catalog_identity": None,
        "acceptance": {},
        "stores": [],
    }
    try:
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        payload["reason"] = f"catalogue unreadable: {exc}"
        return payload
    entries = {
        str(item.get("dataset_key")): item
        for item in catalog.get("entries") or []
        if isinstance(item, dict) and item.get("dataset_key")
    }
    payload["catalog_identity"] = catalog.get("catalog_identity")
    keys = sorted(set(dataset_keys))
    payload["stores"] = keys
    for key in keys:
        entry = entries.get(key)
        if entry is None:
            payload["acceptance"][key] = {"present": False, "reason": "not in the catalogue"}
            continue
        acceptance = entry.get("acceptance")
        if not isinstance(acceptance, Mapping):
            acceptance = entry.get("evidence", {}).get("acceptance", {})
        payload["acceptance"][key] = {
            "present": bool(acceptance.get("present")),
            "relative_path": acceptance.get("relative_path"),
            "sha256": acceptance.get("sha256"),
            "entry_identity": entry.get("entry_identity"),
            "consumer_identity": entry.get("consumer_identity"),
            "qualification": entry.get("qualification"),
            "tier": entry.get("tier"),
        }
    return payload


#: Public name for the catalogue reader a promotion re-checks (#118): a compile and a
#: promotion must read lake provenance through one function, or two readers can disagree.
catalogue_provenance = _catalogue_provenance


# ---------------------------------------------------------------------------
# the plan: everything decided before a file is created
# ---------------------------------------------------------------------------


def _bars_per_year(requirement: DataRequirement) -> int:
    """Bars per year from the declared calendar: 24/7 for perps, a 5-session week elsewhere."""
    seconds_per_year = 365 * 24 * 3600
    if requirement.asset_class != "crypto_perps":
        seconds_per_year = int(seconds_per_year * 5 / 7)
    return max(1, round(seconds_per_year / int(_interval(requirement.frequency).total_seconds())))


@dataclass(frozen=True)
class _Plan:
    requirement: DataRequirement
    report: ResolutionReport
    policy: VenuePolicy
    group: str
    dataset_id: str
    contract_id: str
    spec: Any
    #: The contract *before* its dataset pin: the pin is the digest of the bytes this compile
    #: publishes, so the bytes can only be frozen after the build (see `_pinned_contract`).
    contract_template: EvaluationContract
    parquet_path: str
    manifest_path: str
    contract_path: str
    window_start: datetime
    fence: datetime
    lake_root: Path
    dataset_keys: dict[str, str]
    input_paths: tuple[PurePosixPath, ...]
    sandbox_block: dict[str, Any]
    input_digests: dict[str, str]

    @property
    def requirement_sha256(self) -> str:
        return _digest(self.requirement.canonical_payload())


def _digest(payload: Any) -> str:
    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


def _readme_text() -> str:
    return f"""# Sandbox Contracts (`{SANDBOX_CONTRACTS_DIR}/`)

Agent-writable **exploratory** evaluation contracts and their dataset manifests
(`{SANDBOX_MANIFEST_DIR}/`), compiled by `warden data compile` from a declarative
`DataRequirement` (#117).

This namespace does **not** qualify.  Enforced by Warden:

- `warden check-worktree` does not seal `{SANDBOX_CONTRACTS_DIR}/*.yaml` or
  `{SANDBOX_MANIFEST_DIR}/*.json`, so compiling does not invalidate (or re-sign) the
  human manifest.  Compiles therefore stay cheap; promotion re-validates every digest.
- A sandbox contract runs the ordinary pipeline (`register-hypothesis`, `verify`, `screen`,
  `backtest`, `advance`) with no production signing.  Its dataset is `unknown` provenance,
  so a Stage 3 verdict is `NON_PROMOTABLE`: observed market history, no attested origin.
- Production wins a name clash: `contracts/<id>.yaml` is always resolved before
  `{SANDBOX_CONTRACTS_DIR}/<id>.yaml`.
- A sandbox contract is **sealed to its artifact**: register, verify, screen, backtest and
  advance re-check its costs, leverage, fences, mechanics and dataset pin against the
  compile-time manifest and the signed policy, and refuse an edited document (exit 2).
- `warden qualify` hard-refuses any contract resolved from this namespace.  Promotion into
  `contracts/` + `contracts/datasets/`, plus the human re-sign, is a separate step.
- Each artifact is write-once: the Parquet digest, the raw-input Merkle root, the policy
  digest, the fence and the contract bytes are re-checked before a second compile reuses
  it; anything that moved is refused rather than overwritten.
"""


def _create_exclusive(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    try:
        fd = os.open(path, flags, 0o644)
    except FileExistsError as exc:
        raise CompileWriteOnce(f"{path.as_posix()} already exists; write-once refuses it") from exc
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
    except BaseException:
        path.unlink(missing_ok=True)
        raise


def _plan(
    requirement: DataRequirement,
    report: ResolutionReport,
    policy: VenuePolicy,
    root: Path,
    *,
    training_only: bool = False,
) -> _Plan:
    payload = report.to_dict()
    group = report.selection_group_id or require_selection_group(
        policy, requirement.asset_class, requirement.frequency
    )
    lake_root_text = payload["lake"].get("root")
    if not lake_root_text:
        raise CompileRefused(
            f"the lake root is unknown ({payload['lake'].get('reason')}); a compile has no "
            "store to read"
        )
    lake_root = Path(lake_root_text)
    lake_symbols = payload["lake"]["symbols"]
    basket = tuple(sorted(payload["available_symbols"]))
    if not basket:
        raise CompileRefused("the resolver reported no basket for a compile_required decision")

    requested_start, fence = _window(requirement, policy, training_only=training_only)
    dataset_keys: dict[str, str] = {}
    per_symbol: dict[str, list[tuple[PurePosixPath, datetime]]] = {}
    starts: dict[str, datetime] = {}
    excluded: list[str] = []
    input_digests: dict[str, str] = {}
    for symbol in basket:
        entry = lake_symbols.get(symbol)
        if not entry or not entry.get("dataset_key"):
            raise CompileRefused(
                f"the lake cannot name a store for {symbol}; a compile reads stores, not symbols"
            )
        key = str(entry["dataset_key"])
        dataset_keys[symbol] = key
        generation = entry["generation"]
        intervals = generation.get("eligible_intervals")
        if intervals is not None and not any(
                datetime.fromisoformat(lo) <= requested_start and fence <= datetime.fromisoformat(hi)
                for lo, hi in intervals):
            raise CompileRefused(f"{symbol}: requested window lacks producer interval acceptance")
        readable, skipped, straddled = [], [], []
        for leaf in generation["partitions"]:
            path = generation_leaf_path(key, generation, leaf)
            parts = PurePosixPath(leaf["path"]).parts[:-1]
            partition_symbols = [part.removeprefix("symbol=") for part in parts if part.startswith("symbol=")]
            if partition_symbols and partition_symbols != [symbol]:
                continue
            values = {}
            for part in parts:
                name, sep, value = part.partition("=")
                if sep and name in {"year", "month", "day"}:
                    values[name] = int(value)
            bounds = _partition_bounds(values)
            if bounds is None:
                raise CompileFenceError(f"committed partition has no usable bounds: {path}")
            start, end = bounds
            if start < requested_start or start >= fence or end > fence:
                skipped.append(path.parent.as_posix())
                if start < fence < end:
                    straddled.append(path.parent.as_posix())
                continue
            readable.append((path, start))
            input_digests[path.as_posix()] = leaf["sha256"]
        if not readable:
            if straddled:
                raise CompileFenceError(
                    f"lake store {key!r} has no usable partition inside "
                    f"[{requested_start.isoformat()}, {fence.isoformat()}) after excluding the "
                    f"partition(s) that straddle the holdout fence {fence.isoformat()}: "
                    f"{straddled}; nothing is emitted rather than reading or slicing them"
                )
            raise _no_inputs(key, requested_start, fence)
        per_symbol[symbol] = readable
        starts[symbol] = min(start for _, start in readable)
        excluded.extend(skipped)

    # Every symbol must be covered from the same instant, and a whole file is never sliced:
    # the compiled window starts at the first *whole input partition* at or after min_start
    # that every symbol's store actually carries.
    window_start = max(starts.values())
    if int(window_start.timestamp()) % int(_interval(requirement.frequency).total_seconds()):
        raise CompileFenceError(
            f"the first readable partition starts at {window_start.isoformat()}, off the "
            f"{requirement.frequency} bar grid; a compile refuses to relabel a bar"
        )
    # The contract's dates come from the policy while the data starts at the first whole
    # partition that every store carries, so the *achieved* start must be reconciled with
    # ``val_start`` too — ``_window`` only compared the requested one.  A window that begins
    # at or after ``val_start`` publishes an artifact with no training bar at all.
    first_training_close = window_start + _interval(requirement.frequency)
    if first_training_close > policy.val_start:
        raise CompileRefused(
            f"the compiled window starts at {window_start.isoformat()} (the first whole input "
            f"partition at or after min_start {requirement.min_start.isoformat()}), and its "
            f"first {requirement.frequency} bar closes at {first_training_close.isoformat()}, "
            f"after the policy val_start {policy.val_start.isoformat()}: the artifact would "
            "hold no training bar before validation"
        )
    inputs: list[PurePosixPath] = []
    for symbol, entries in per_symbol.items():
        kept = [path for path, start in entries if start >= window_start]
        if not kept:
            raise CompileFenceError(
                f"lake store {dataset_keys[symbol]!r} carries no whole partition at or after the "
                f"compiled window start {window_start.isoformat()}"
            )
        excluded.extend(path.as_posix() for path, start in entries if start < window_start)
        inputs.extend(kept)

    input_paths = tuple(sorted(set(inputs), key=lambda path: path.as_posix()))
    if not input_paths:
        raise CompileFenceError("no readable partition lies inside the compiled window")

    # Everything the artifact's identity depends on, in one digest.
    identity = {
        "schema": ARTIFACT_SCHEMA,
        "requirement": requirement.canonical_payload(),
        "policy_sha256": policy.sha256,
        "selection_group_id": group,
        "fence": fence.isoformat(),
        "window_start": window_start.isoformat(),
        "basket": list(basket),
        "dataset_keys": dataset_keys,
        **({"verification_only": True} if training_only else {}),
    }
    digest = _digest(identity)
    namespace = "trainproof" if training_only else "sandbox"
    dataset_id = f"{namespace}_{requirement.asset_class}_{requirement.frequency}_{digest[:12]}_r1"
    contract_id = f"SANDBOX_{requirement.asset_class.upper()}_{requirement.frequency.upper()}_{digest[:10].upper()}"

    parquet_path = f"{PARQUET_DIR}/{dataset_id}.parquet"
    manifest_path = f"{SANDBOX_MANIFEST_DIR}/{contract_id}.json"
    contract_path = f"{SANDBOX_CONTRACTS_DIR}/{contract_id.lower()}.yaml"

    source_frequency = requirement.resolved_source_frequency
    resampling = source_frequency != requirement.frequency
    required_sub_bars = max(1, int(_interval(requirement.frequency) / _interval(source_frequency)))
    # A resampled non-crypto feed carries tick counts, which is what `tick_count_proxy' says;
    # a daily artifact is a native-cadence read (no aggregation to label) and keeps the
    # store's own contract volume.
    volume_semantics = (
        "provider_quote_units" if requirement.research_purpose == "discovery"
        and requirement.instrument_semantics in {"spot_metal_proxy", "spot_fx", "index_cfd"}
        else "provider_quote_units" if requirement.instrument_semantics == "spot_metal_proxy" and requirement.frequency == "1d"
        else "real_contracts" if requirement.asset_class == "crypto_perps" or requirement.frequency == "1d"
        else "tick_count_proxy"
    )
    resampling_enabled = resampling or requirement.frequency != "1d"
    minimum_sub_bars = required_sub_bars if resampling_enabled else None

    rules = policy.rules_for(requirement.asset_class, requirement.frequency)
    retain_flat_zeros = all(
        rules.flat_zero_volume_generations.get(dataset_keys[symbol])
        == lake_symbols[symbol]["generation"]["generation_identity"]
        for symbol in basket
    )
    spec_document = {
        "schema_version": 1,
        "dataset_id": dataset_id,
        "asset_class": requirement.asset_class,
        "evidence_tier": "research_proxy",
        "venue": "ml4t_lake",
        "frequency": requirement.frequency,
        "price_basis": requirement.price_basis,
        "volume_semantics": volume_semantics,
        "time_window": {
            "start_inclusive": window_start.isoformat(),
            "exploratory_end_exclusive": fence.isoformat(),
            "holdout_start_inclusive": fence.isoformat(),
            "holdout_end_exclusive": policy.holdout_end.isoformat(),
        },
        "time_contract": {
            "timezone": "UTC",
            "bar_timestamp_semantics": "open_left_closed_left",
            "session_calendar": SESSION_CALENDAR["metals" if requirement.instrument_semantics == "spot_metal_proxy" else requirement.asset_class],
            "daily_roll_anchor": None,
        },
        "source": {
            "kind": "lake_raw",
            "adapter": "ml4t_lake",
            "inputs": {
                _input_key(symbol, path): {
                    "path": path.as_posix(),
                    "format": "parquet",
                    **({"ignored_columns": lake_symbols[symbol]["generation"]["ohlcv_auxiliary_columns"]}
                       if lake_symbols[symbol].get("generation", {}).get("ohlcv_auxiliary_columns") else {}),
                }
                for symbol, path in _inputs_by_symbol(basket, dataset_keys, input_paths)
            },
        },
        "universe": {
            "selection_mode": "explicit_symbols",
            "symbols": list(basket),
            "retain_delisted": True,
        },
        "resampling": {
            # Every intraday artifact is the product of the same left-closed aggregation,
            # including the identity 1m bin; a daily artifact is read natively.
            "enabled": resampling_enabled,
            "require_min_sub_bars": minimum_sub_bars,
            **({"source_frequency": source_frequency} if resampling and (requirement.source_frequency is not None or requirement.frequency == "12h") else {}),
        },
        "quality_gate": {
            "max_abs_bar_return": MAX_ABS_BAR_RETURN_BY_DOMAIN.get(
                (requirement.asset_class, requirement.frequency),
                MAX_ABS_BAR_RETURN[requirement.frequency],
            ),
            "mad_outlier_threshold": MAD_THRESHOLD,
            **({"statistical_anomaly_policy": "diagnostic"}
               if training_only and requirement.research_purpose == "discovery" else {}),
            "mad_outlier_rate": MAD_OUTLIER_RATE_BY_DOMAIN.get(
                (requirement.asset_class, requirement.frequency), 0.0
            ),
            "allow_zero_volume": retain_flat_zeros,
            "explicit_anomaly_filters": [],
            "min_coverage_ratio": MIN_COVERAGE.get(
                requirement.asset_class, MIN_COVERAGE["default"]
            ),
        },
        "parquet_write": {
            "compression": "zstd",
            "compression_level": 3,
            "statistics": True,
            "row_group_size": 100000,
            "sort_keys": ["timestamp", "asset"],
        },
    }
    spec = parse_dataset_spec(spec_document)

    contract = EvaluationContract(
        contract_id=contract_id,
        asset_class=requirement.asset_class,
        frequency=requirement.frequency,
        bars_per_year=_bars_per_year(requirement),
        exploratory_data_path=parquet_path,
        holdout_data_path=f"{HOLDOUT_DIR}/{dataset_id}.parquet",
        train_start=policy.train_start,
        val_start=policy.val_start,
        val_end=policy.val_end,
        holdout_start=policy.holdout_start,
        holdout_end=policy.holdout_end,
        n_folds=MECHANICS["n_folds"],
        label_horizon_bars=MECHANICS["label_horizon_bars"],
        embargo_bars=MECHANICS["embargo_bars"],
        execution_delay_bars=MECHANICS["execution_delay_bars"],
        taker_fee_bps=rules.taker_fee_bps,
        slippage_bps=rules.slippage_bps,
        funding_bps_per_8h=rules.funding_bps_per_8h,
        execution_mode=requirement.execution_mode,
        data_provenance="unknown",
        policy={
            "spec_version": 2,
            "evidence_tier": "research_proxy",
            "selection_group_id": group,
            "allow_leverage": rules.allow_leverage,
            "max_gross_leverage": rules.max_gross_leverage,
            "holdout_refit_mode": "purged_expanding",
            "dataset_id": dataset_id,
            "dataset_manifest_sha256": "",
            "inherits_selection_from": "",
        },
    )
    # The dataset pin is the digest of the bytes this compile publishes, so it is filled in
    # by `_pinned_contract` once the Parquet exists; the template keeps every other field.

    catalogue = {
        "catalog_identity": payload["lake"].get("catalog_identity"),
        "stores": sorted(set(dataset_keys.values())),
        "acceptance": {
            dataset_keys[s]: {
                **lake_symbols[s]["generation"].get("acceptance", {"present": False}),
                "consumer_identity": lake_symbols[s].get("consumer_identity"),
                "tier": lake_symbols[s].get("tier"),
                "generation_identity": lake_symbols[s]["generation"]["generation_identity"],
                "data_identity": lake_symbols[s]["generation"]["data_identity"],
                "entry_identity": lake_symbols[s]["entry_identity"],
                "qualification": lake_symbols[s]["generation"]["semantics"]["qualification"],
            } for s in basket
        },
    }
    sandbox_block = {
        "schema": ARTIFACT_SCHEMA,
        "contract_id": contract_id,
        "dataset_id": dataset_id,
        "qualification_eligible": False,
        "requirement": requirement.canonical_payload(),
        "requirement_sha256": _digest(requirement.canonical_payload()),
        "policy": {
            "path": "contracts/policy/venue_policy.yaml",
            "sha256": policy.sha256,
            "selection_group_id": group,
            "rules": {
                "taker_fee_bps": rules.taker_fee_bps,
                "slippage_bps": rules.slippage_bps,
                "funding_bps_per_8h": rules.funding_bps_per_8h,
                "allow_leverage": rules.allow_leverage,
                "max_gross_leverage": rules.max_gross_leverage,
            },
        },
        "content_digest": digest,
        "fence": {
            "holdout_start": policy.holdout_start.isoformat(),
            "holdout_end": policy.holdout_end.isoformat(),
            "target_frequency": requirement.frequency,
            "bar_interval_seconds": int(_interval(requirement.frequency).total_seconds()),
            "grid": "utc_left_closed_left_labelled",
            "rule": "every emitted bar closes at or before holdout_start",
            # A lake partition that straddles the fence is dropped whole (never read, never
            # sliced) and named in `lake.excluded_partitions`; a fence that would leave no
            # usable partition refuses instead of emitting a partial window.
            "partition_policy": "exclude_straddling_partition",
            # `dataset.last_bar' + `bar_interval_seconds' is the last bar's close: a promotion
            # re-derives it instead of trusting a second copy of the same fact.
            "fence_satisfied": True,
        },
        "window": {
            "requested_min_start": requirement.min_start.isoformat(),
            "compiled_start_inclusive": window_start.isoformat(),
            "exploratory_end_exclusive": fence.isoformat(),
            "val_start": policy.val_start.isoformat(),
            "val_end": policy.val_end.isoformat(),
            # A whole raw file is never sliced, so the window begins at the first whole input
            # partition at or after `min_start' that every store carries.
            "policy": "first whole input partition at or after min_start",
        },
        "lake": {
            **catalogue,
            "root": lake_root.as_posix(),
            "dataset_keys": dict(sorted(dataset_keys.items())),
            "excluded_partitions": sorted(set(excluded)),
            "input_files": [path.as_posix() for path in input_paths],
        },
        "resampling": {
            "enabled": resampling_enabled,
            "source_frequency": source_frequency,
            "target_frequency": requirement.frequency,
            "closed": "left",
            "label": "left",
            "min_sub_bars": minimum_sub_bars,
        },
        "mechanics": dict(MECHANICS),
        "bars_per_year": contract.bars_per_year,
        "volume_semantics": volume_semantics,
        # ``contract_spec_hash`` stays derived from the contract document (one authority, no
        # second copy).  ``contract_sha256`` is different: the contract's own bytes are built
        # from the Parquet digest, so they are knowable only after the build and are added by
        # the manifest factory — that is what binds every contract field to this compile.
    }

    return _Plan(
        requirement=requirement,
        report=report,
        policy=policy,
        group=group,
        dataset_id=dataset_id,
        contract_id=contract_id,
        spec=spec,
        contract_template=contract,
        parquet_path=parquet_path,
        manifest_path=manifest_path,
        contract_path=contract_path,
        window_start=window_start,
        fence=fence,
        lake_root=lake_root,
        dataset_keys=dataset_keys,
        input_paths=input_paths,
        sandbox_block=sandbox_block,
        input_digests={path.as_posix(): input_digests[path.as_posix()] for path in input_paths},
    )


def _no_inputs(dataset_key: str, window_start: datetime, fence: datetime) -> CompileFenceError:
    return CompileFenceError(
        f"lake store {dataset_key!r} carries no partition inside "
        f"[{window_start.isoformat()}, {fence.isoformat()})"
    )


def _input_key(symbol: str, path: PurePosixPath) -> str:
    slug = (
        path.as_posix()
        .replace("=", "")
        .replace("/", "_")
        .replace(".parquet", "")
        .replace(".", "_")
        .replace("-", "_")
        .lower()
    )
    key = f"{symbol.lower()}__{slug}"
    if len(key) > 100:
        key = f"{key[:80]}_{hashlib.sha256(key.encode()).hexdigest()[:12]}"
    return key


def _inputs_by_symbol(
    basket: tuple[str, ...], dataset_keys: Mapping[str, str], input_paths: tuple[PurePosixPath, ...]
) -> list[tuple[str, PurePosixPath]]:
    """Pair each selected file with the symbol whose store it belongs to (sorted, stable)."""
    out: list[tuple[str, PurePosixPath]] = []
    for path in input_paths:
        owner = next(
            (
                symbol
                for symbol in basket
                if path.as_posix() == dataset_keys[symbol]
                or path.as_posix().startswith(f"{dataset_keys[symbol]}/")
                or path.as_posix().startswith(f".generations/{dataset_keys[symbol]}/")
            ),
            None,
        )
        if owner is None:
            raise CompileFenceError(
                f"selected input {path.as_posix()!r} belongs to no requested symbol's store"
            )
        out.append((owner, path))
    return sorted(out, key=lambda item: (item[0], item[1].as_posix()))


# ---------------------------------------------------------------------------
# the write path
# ---------------------------------------------------------------------------

def _parse_ts(value: Any) -> datetime:
    """Parse a Polars ``str(datetime)`` (which ends in `` UTC``) or an ISO-8601 string."""
    text = str(value).strip()
    if text.endswith(" UTC"):
        text = text[: -len(" UTC")] + "+00:00"
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        raise CompileFenceError(f"compiled timestamp {value!r} carries no timezone")
    return parsed.astimezone(UTC)


def _pinned_contract(plan: _Plan, parquet_sha256: str) -> tuple[EvaluationContract, bytes]:
    """The contract with its dataset pin filled in, and the exact bytes to publish."""
    from dataclasses import replace

    contract = replace(plan.contract_template, data_snapshot_sha256=parquet_sha256)
    payload = yaml.safe_dump(
        contract.to_dict(), sort_keys=True, default_flow_style=False, allow_unicode=False
    )
    return contract, payload.encode("utf-8")


def _artifact_from_record(
    plan: _Plan, record: Mapping[str, Any], manifest_bytes: bytes, *, reused: bool
) -> CompiledArtifact:
    """Describe an artifact from its own manifest — never from a recomputed guess."""
    sandbox = record["sandbox"]
    interval = _interval(plan.requirement.frequency)
    last_label = _parse_ts(record["dataset"]["last_bar"])
    contract, contract_bytes = _pinned_contract(plan, str(record["sha256"]))
    return CompiledArtifact(
        contract_id=plan.contract_id,
        dataset_id=plan.dataset_id,
        requirement=plan.requirement.canonical_payload(),
        requirement_sha256=plan.requirement_sha256,
        parquet_path=plan.parquet_path,
        parquet_sha256=str(record["sha256"]),
        contract_path=plan.contract_path,
        contract_sha256=hashlib.sha256(contract_bytes).hexdigest(),
        contract_spec_hash=contract.spec_hash(),
        manifest_path=plan.manifest_path,
        manifest_sha256=hashlib.sha256(manifest_bytes).hexdigest(),
        spec_sha256=str(record["spec_sha256"]),
        raw_inputs_merkle_sha256=str(record["raw_inputs_merkle_sha256"]),
        raw_inputs=tuple(dict(item) for item in record.get("raw_inputs") or ()),
        policy_sha256=str(sandbox["policy"]["sha256"]),
        selection_group_id=str(sandbox["policy"]["selection_group_id"]),
        fence=str(sandbox["fence"]["holdout_start"]),
        window_start=str(sandbox["window"]["compiled_start_inclusive"]),
        first_bar=str(record["dataset"]["first_bar"]),
        last_bar=str(record["dataset"]["last_bar"]),
        last_bar_close=(last_label + interval).isoformat(),
        rows=int(record["dataset"]["rows"]),
        assets=tuple(record["dataset"]["assets"]),
        frequency=str(record["dataset"]["frequency"]),
        source_frequency=str(sandbox["resampling"]["source_frequency"]),
        price_basis=str(record["dataset"]["price_basis"]),
        lake=dict(sandbox["lake"]),
        reused=reused,
    )


def _existing_artifact(root: Path, plan: _Plan) -> CompiledArtifact | None:
    """Reuse the identical artifact, or refuse write-once naming what moved."""
    parquet = root / plan.parquet_path
    manifest = root / plan.manifest_path
    contract = root / plan.contract_path
    present = {path.as_posix(): path.exists() for path in (parquet, manifest, contract)}
    if not any(present.values()):
        return None
    if not all(present.values()):
        missing = sorted(name for name, exists in present.items() if not exists)
        raise CompileWriteOnce(
            f"a half-published artifact exists for {plan.contract_id} (missing {missing}); "
            "write-once refuses to complete or overwrite it"
        )
    manifest_bytes = manifest.read_bytes()
    try:
        record = json.loads(manifest_bytes.decode("utf-8"))
    except (OSError, ValueError) as exc:
        raise CompileWriteOnce(f"{plan.manifest_path} is unreadable: {exc}") from exc
    if not isinstance(record, dict) or not isinstance(record.get("sandbox"), dict):
        raise CompileWriteOnce(
            f"{plan.manifest_path} is not a {ARTIFACT_SCHEMA} artifact manifest"
        )
    sandbox = record["sandbox"]
    if sandbox.get("schema") != ARTIFACT_SCHEMA:
        raise CompileWriteOnce(
            f"{plan.manifest_path} declares sandbox schema {sandbox.get('schema')!r}, not "
            f"{ARTIFACT_SCHEMA!r}; a different artifact contract is not reused"
        )
    fs = LocalRawFileSystem(plan.lake_root, expected_digests=plan.input_digests)
    merkle, _ = merkle_sha256(
        [(path.as_posix(), fs.read_bytes(path)) for path in plan.input_paths]
    )
    checks = {
        "parquet_sha256": (
            hashlib.sha256(parquet.read_bytes()).hexdigest(),
            record.get("sha256"),
        ),
        "spec_sha256": (plan.spec.spec_sha256(), record.get("spec_sha256")),
        "raw_inputs_merkle_sha256": (merkle, record.get("raw_inputs_merkle_sha256")),
        "policy_sha256": (plan.policy.sha256, (sandbox.get("policy") or {}).get("sha256")),
        "selection_group_id": (
            plan.group,
            (sandbox.get("policy") or {}).get("selection_group_id"),
        ),
        "requirement_sha256": (plan.requirement_sha256, sandbox.get("requirement_sha256")),
        "fence": (plan.fence.isoformat(), (sandbox.get("fence") or {}).get("holdout_start")),
        "contract_sha256": (
            hashlib.sha256(_pinned_contract(plan, str(record.get("sha256")))[1]).hexdigest(),
            hashlib.sha256(contract.read_bytes()).hexdigest(),
        ),
        "manifest_contract_sha256": (
            hashlib.sha256(_pinned_contract(plan, str(record.get("sha256")))[1]).hexdigest(),
            sandbox.get("contract_sha256"),
        ),
    }
    mismatched = sorted(name for name, (found, recorded) in checks.items() if found != recorded)
    if mismatched:
        details = {
            name: {"found": checks[name][0], "recorded": checks[name][1]}
            for name in mismatched
        }
        raise CompileWriteOnce(
            f"artifact {plan.contract_id} exists and its evidence moved "
            f"({canonical_json(details)}); write-once refuses to overwrite it"
        )
    return _artifact_from_record(plan, record, manifest_bytes, reused=True)


def _sandbox_factory(plan: _Plan) -> Any:
    """The manifest's ``sandbox`` block, closed over the published Parquet digest (#118).

    A build computes the Parquet bytes first, so the contract's own digest — which is built
    from that digest — is knowable exactly once and is recorded in the manifest that describes
    the same bytes.  Promotion compares the two rather than trusting either.
    """

    def factory(parquet_sha256: str) -> dict[str, Any]:
        contract_bytes = _pinned_contract(plan, parquet_sha256)[1]
        return {
            "sandbox": {
                **plan.sandbox_block,
                "contract_sha256": hashlib.sha256(contract_bytes).hexdigest(),
            }
        }

    return factory


def _prepare_plan(
    requirement: DataRequirement | Mapping[str, Any] | str | Path,
    *,
    root: Path,
    lake_root: Path | str | None,
    overrides: Mapping[str, Any] | None,
    report: ResolutionReport | None,
    allow_superset: bool,
    training_only: bool = False,
) -> _Plan:
    req = load_requirement(requirement)
    _refuse_overrides(overrides)
    if req.research_purpose == "discovery" and not training_only:
        raise CompileRefused("discovery compilation is currently training-verification-only; no sandbox publication")

    resolved = resolve_data_requirement(
        req, repo_root=root, lake_root=lake_root, allow_superset=allow_superset
    )
    if report is not None:
        old, new = report.to_dict(), resolved.to_dict()
        # Compare the selected subject and policy, not a globally changing
        # catalog/readiness observation, for committed-generation reports.
        if (old["available_symbols"] and all(
                old["lake"].get("symbols", {}).get(s, {}).get("generation")
                for s in old["available_symbols"])):
            old["lake"] = {**old["lake"], "catalog_identity": None}
            new["lake"] = {**new["lake"], "catalog_identity": None}
        if old != new:
            raise CompileRefused("resolution report changed; resolve again against current producer evidence")
    if resolved.decision == DECISION_FAIL_CLOSED:
        raise CompileGap(resolved)
    if resolved.decision == DECISION_REUSE_SIGNED:
        raise CompileNotRequired(resolved)
    if resolved.decision != DECISION_COMPILE_REQUIRED:  # pragma: no cover - defensive
        raise CompileRefused(f"unknown resolver decision {resolved.decision!r}")
    if resolved.requirement != req:  # pragma: no cover - defensive
        raise CompileRefused("the resolution report describes a different requirement")

    venue = _trusted_policy(root, resolved)
    if not all(resolved.lake.get("symbols", {}).get(symbol, {}).get("generation")
               for symbol in resolved.available_symbols):
        raise CompileRefused("new compilation requires committed producer generations; legacy mutable sources are diagnostic only")
    return _plan(req, resolved, venue, root, training_only=training_only)



def _guard_plan_frame(plan: _Plan, frame: Any) -> None:
    """No input row at or after the fence may influence any emitted bar."""
    if frame.is_empty():
        return
    offending = int((frame["timestamp"] >= plan.fence).sum())
    if offending:
        raise CompileFenceError(
            f"{offending} raw input rows are at or after the holdout fence "
            f"{plan.fence.isoformat()}; a compile refuses rather than truncating them"
        )
    if plan.spec.quality_gate.allow_zero_volume:
        nonflat = (frame["volume"] == 0) & (
            (frame["open"] != frame["high"]) | (frame["low"] != frame["high"])
            | (frame["close"] != frame["high"])
        )
        if int(nonflat.sum()):
            raise CompileRefused(
                f"{int(nonflat.sum())} non-flat zero-volume observations; "
                "the exact-generation policy permits flat observations only"
            )



def read_training_auxiliary(
    *,
    repo_root: Path | str,
    lake_root: Path | str,
    symbol: str,
    provider: str,
    data_kind: str,
    frequency: str,
    instrument_semantics: str,
    start: datetime,
    end: datetime,
    parquet_reader: Any,
    price_type: str | None = None,
    catalog_identity: str | None = None,
) -> tuple[Any, dict[str, Any]]:
    """Read an exact auxiliary generation inside the authenticated training fence.

    No mutable store, cross-venue substitution, partial raw partition or missing
    partition period is allowed. This is a read-only diagnostic seam, not an
    execution-contract approval or a promise of publication-time availability.
    """
    import polars as pl

    try:
        policy = load_venue_policy(Path(repo_root))
    except VenuePolicyError as exc:
        raise CompileRefused(f"cannot authenticate auxiliary training fence: {exc}") from exc
    if (start.utcoffset() is None or end.utcoffset() is None
            or not policy.train_start <= start < end <= policy.val_start):
        raise CompileFenceError("auxiliary window lies outside authenticated training bounds")
    bound = resolve_auxiliary_generation(
        lake_root, symbol=symbol, provider=provider, data_kind=data_kind,
        frequency=frequency, instrument_semantics=instrument_semantics, price_type=price_type,
        window_start=start, window_end=end,
    )
    if bound["status"] != "generation_bound":
        raise CompileRefused(f"{symbol}/{data_kind}: {bound}")
    if catalog_identity is not None and bound["catalog_identity"] != catalog_identity:
        raise CompileRefused("catalog changed during auxiliary binding; re-resolve")
    generation = bound["generation"]
    periods = []
    digests = {}
    for leaf in generation["partitions"]:
        path = generation_leaf_path(bound["dataset_key"], generation, leaf)
        values = {}
        for part in PurePosixPath(leaf["path"]).parts[:-1]:
            name, sep, value = part.partition("=")
            if sep and name in {"year", "month", "day"}:
                if name in values:
                    raise CompileFenceError(f"ambiguous auxiliary partition: {path}")
                values[name] = int(value)
            elif sep and name == "symbol" and value != symbol:
                raise CompileRefused(f"auxiliary symbol mismatch: {path}")
        bounds = _partition_bounds(values)
        if bounds is None:
            raise CompileFenceError(f"auxiliary partition has no usable bounds: {path}")
        lo, hi = bounds
        if start <= lo and hi <= end:
            periods.append((lo, hi, path))
            digests[path.as_posix()] = leaf["sha256"]
    # Check the complete partition plan BEFORE any byte is read. A month that
    # straddles validation or an uncovered period is never clipped or filled.
    cursor = start
    for lo, hi, _ in sorted(periods):
        if lo != cursor:
            raise CompileFenceError(f"auxiliary coverage gap or overlap at {cursor.isoformat()}")
        cursor = hi
    if cursor != end:
        raise CompileFenceError(f"auxiliary coverage ends at {cursor.isoformat()}, not {end.isoformat()}")
    fs = LocalRawFileSystem(Path(lake_root), expected_digests=digests)
    frames, raw = [], []
    for lo, hi, path in sorted(periods):
        payload = fs.read_bytes(path)
        frame = parquet_reader(payload)
        timestamp_type = frame.schema.get("timestamp")
        if not isinstance(timestamp_type, pl.Datetime) or timestamp_type.time_zone != "UTC":
            raise CompileRefused(f"{path}: auxiliary timestamps must be UTC")
        column = "symbol" if "symbol" in frame.columns else "asset"
        if (column not in frame.columns or frame.is_empty() or frame[column].null_count()
                or frame[column].unique().to_list() != [symbol]
                or frame["timestamp"].null_count()
                or frame.filter((pl.col("timestamp") < lo) | (pl.col("timestamp") >= hi)).height):
            raise CompileRefused(f"{path}: auxiliary row identity or partition fence mismatch")
        if column == "symbol":
            if "asset" in frame.columns:
                raise CompileRefused(f"{path}: ambiguous auxiliary symbol identity")
            frame = frame.rename({"symbol": "asset"})
        frames.append(frame)
        raw.append((path.as_posix(), payload))
    result = pl.concat(frames, how="vertical").sort("timestamp")
    if result["timestamp"].is_duplicated().any():
        raise CompileRefused(f"{symbol}/{data_kind}: duplicate timestamps")
    merkle, records = merkle_sha256(raw)
    return result, {"dataset_key": bound["dataset_key"], "generation_identity": generation["generation_identity"],
                    "catalog_identity": bound["catalog_identity"], "policy_sha256": policy.sha256,
                    "window_start": start.isoformat(), "window_end": end.isoformat(),
                    "rows": result.height, "raw_inputs_merkle_sha256": merkle,
                    "raw_inputs": [record.to_dict() for record in records]}


def _diagnose_training_funding(req: DataRequirement, *, root: Path,
                               lake_root: Path | str | None, parquet_reader: Any) -> None:
    """Prove the exact source blocker without publishing an OHLCV substitute."""
    price = req.model_copy(update={"price_basis": "ohlcv"})
    report = resolve_data_requirement(price, repo_root=root, lake_root=lake_root)
    policy = _trusted_policy(root, report)
    start, end = _window(req, policy, training_only=True)
    lake = report.lake
    for symbol in req.ordered_symbols:
        member = lake.get("symbols", {}).get(symbol, {})
        if not member.get("generation") or not member.get("provider"):
            raise CompileRefused(f"{symbol}: no exact committed price venue for funding")
        events, evidence = read_training_auxiliary(
            repo_root=root, lake_root=lake["root"], symbol=symbol, provider=member["provider"],
            data_kind="funding_events", frequency="funding", instrument_semantics="perpetual",
            start=start, end=end, parquet_reader=parquet_reader, catalog_identity=lake["catalog_identity"],
        )
        required = {"funding_rate", "funding_interval_hours", "mark_price"}
        if not required <= set(events.columns):
            raise CompileRefused(f"{symbol}: missing settlement fields {sorted(required - set(events.columns))}")
        missing = events["mark_price"].null_count()
        if missing:
            raise CompileRefused(f"{symbol}: {missing}/{events.height} exact settlement marks missing; "
                                 f"generation={evidence['generation_identity']}; "
                                 f"raw_inputs_merkle_sha256={evidence['raw_inputs_merkle_sha256']}")
    # The legacy executable funding column encodes rolling rates, not exact
    # cashflows. A data-source check cannot approve that different contract.
    raise CompileRefused("exact funding source bound; executable settlement-event contract still requires qualification")


def _build_training_component(plan: _Plan, scratch: Path, parquet_reader: Any) -> tuple[dict[str, Any], Path]:
    """Materialize one native compiler result inside a caller-owned scratch directory."""
    evidence = {
        "verification_only": True,
        "qualification_eligible": False,
        "policy_sha256": plan.policy.sha256,
        "train_cutoff": plan.fence.isoformat(),
        "requirement": plan.requirement.canonical_payload(),
        "generations": plan.sandbox_block["lake"]["acceptance"],
        "resampling": plan.sandbox_block["resampling"],
    }
    outcome = build_dataset(
        plan.spec, repo_root=scratch, dataset_dir="evidence", manifest_dir="evidence",
        fs=LocalRawFileSystem(plan.lake_root, expected_digests=plan.input_digests),
        parquet_reader=parquet_reader, frame_guard=lambda frame: _guard_plan_frame(plan, frame),
        manifest_extra={"training_verification": evidence}, training_verification=True,
    )
    if (_parse_ts(outcome.first_bar) < plan.window_start
            or _parse_ts(outcome.last_bar) + _interval(plan.requirement.frequency) > plan.fence):
        raise CompileFenceError("training verification output crosses its authenticated fence")
    path = scratch / outcome.dataset_path
    payload = path.read_bytes()
    if hashlib.sha256(payload).hexdigest() != outcome.parquet_sha256:
        raise CompileRefused("training verification output digest mismatch")
    anomalies = outcome.quality_gate_report["anomalies"]
    review_required = bool(anomalies["max_abs_bar_return"]["violations"] or anomalies["mad"]["return_outliers"])
    return ({**evidence, "compiled": True, "scratch_only": True,
             **({"statistical_review_required": review_required,
                 "execution_qualified": False, "discovery_ready": False}
                if plan.requirement.research_purpose == "discovery" else {}),
             "output_bytes": len(payload), "receipt": outcome.to_dict()}, path)


def _verify_mixed_training(
    req: DataRequirement, *, root: Path, lake_root: Path | str | None,
    parquet_reader: Any, report: ResolutionReport | None, allow_superset: bool,
) -> dict[str, Any]:
    """Compose actual fenced component bars; never create a synthetic common grid.

    The bar label is not an executable clock. Availability is a conservative
    interval-end model, not an observed publication timestamp. This diagnostic
    artifact cannot be published or scored until session and cost semantics are
    separately qualified.
    """
    resolved = resolve_data_requirement(req, repo_root=root, lake_root=lake_root,
                                       allow_superset=allow_superset)
    if report is not None and report.to_dict() != resolved.to_dict():
        raise CompileRefused("mixed resolution report changed; resolve again")
    if resolved.decision != DECISION_COMPILE_REQUIRED or resolved.reason != "mixed_asset_training_only":
        raise CompileGap(resolved)
    policy = _trusted_policy(root, resolved)
    plans = []
    for child, expected in zip(req.component_requirements(), resolved.lake["components"], strict=True):
        plan = _prepare_plan(child, root=root, lake_root=lake_root, overrides=None, report=None,
                             allow_superset=allow_superset, training_only=True)
        if (plan.policy.sha256 != policy.sha256 or plan.fence != policy.val_start
                or plan.report.lake["symbols"] != expected["lake"]["symbols"]):
            raise CompileRefused("mixed component policy or committed generation changed")
        plans.append(plan)
    receipts: list[dict[str, Any]] = []
    frames: list[pl.DataFrame] = []
    with tempfile.TemporaryDirectory(prefix="ql-mixed-trainproof-") as scratch:
        for index, plan in enumerate(plans):
            part_root = Path(scratch) / str(index)
            part_root.mkdir()
            proof, path = _build_training_component(plan, part_root, parquet_reader)
            frame = parquet_reader(path.read_bytes())
            rules = plan.sandbox_block["policy"]["rules"]
            symbols = plan.report.lake["symbols"]
            metadata = pl.DataFrame([
                {"asset": asset, "provider": symbols[asset]["provider"],
                 "instrument_semantics": symbols[asset]["instrument_semantics"],
                 "price_type": symbols[asset].get("price_type") or "undeclared",
                 "generation_identity": symbols[asset]["generation"]["generation_identity"]}
                for asset in sorted(plan.dataset_keys)
            ])
            frame = frame.select("timestamp", "asset", "open", "high", "low", "close", "volume",
                                 "observed_sub_bars").join(metadata, on="asset", how="left", validate="m:1")
            frame = frame.with_columns(
                (pl.col("timestamp") + _interval(req.frequency)).alias("available_at"),
                pl.lit(plan.requirement.asset_class).alias("asset_class"),
                pl.lit(plan.spec.volume_semantics).alias("volume_semantics"),
                pl.lit(plan.spec.time_contract.session_calendar).alias("calendar_hint"),
                pl.lit(rules["taker_fee_bps"]).alias("fee_bps_floor"),
                pl.lit(rules["slippage_bps"]).alias("slippage_bps_floor"),
                pl.lit(rules["funding_bps_per_8h"]).alias("funding_bps_per_8h_floor"),
            )
            if frame.height != proof["receipt"]["rows"]:
                raise CompileRefused("mixed component row accounting changed")
            receipts.append(proof)
            frames.append(frame)
        combined = pl.concat(frames).sort("timestamp", "asset")
        if (combined.height != sum(r["receipt"]["rows"] for r in receipts)
                or combined.select(pl.struct("timestamp", "asset").is_duplicated().any()).item()
                or combined.select((pl.col("available_at") > policy.val_start).any()).item()):
            raise CompileFenceError("mixed composition violates row identity or training fence")
        path = Path(scratch) / "mixed.parquet"
        combined.write_parquet(path, compression="zstd")
        payload = path.read_bytes()
        counts = combined.group_by("asset").len().sort("asset")
        return {
            "compiled": True, "scratch_only": True, "verification_only": True,
            "qualification_eligible": False, "execution_qualified": False, "discovery_ready": False,
            "requirement": req.canonical_payload(), "policy_sha256": policy.sha256,
            "train_cutoff": policy.val_start.isoformat(), "component_receipts": receipts,
            "statistical_review_required": any(r["statistical_review_required"] for r in receipts),
            "calendar_and_financing_qualified": False,
            "availability_model": "UTC interval end; modeled, not source publication or executable time",
            "execution_model": "observed bar labels only; no fills, no forward-filled prices",
            "receipt": {"rows": combined.height, "assets": sorted(req.symbols),
                        "rows_by_asset": dict(counts.iter_rows()),
                        "first_bar": str(combined["timestamp"].min()),
                        "last_bar": str(combined["timestamp"].max()),
                        "parquet_sha256": hashlib.sha256(payload).hexdigest(),
                        "columns": combined.columns},
            "output_bytes": len(payload),
        }


def verify_training_requirement(
    requirement: DataRequirement | Mapping[str, Any] | str | Path,
    *,
    repo_root: Path | str = ".",
    parquet_reader: Any,
    lake_root: Path | str | None = None,
    overrides: Mapping[str, Any] | None = None,
    report: ResolutionReport | None = None,
    allow_superset: bool = False,
) -> dict[str, Any]:
    """Run the native compiler's planning, digest checks and quality gate on train only.

    The authenticated val_start is a stricter read fence, never a policy override.
    No sandbox contract, promotable artifact, registry row or validation/holdout
    bytes are produced or read. The scratch Parquet is removed after verification.
    """
    req = load_requirement(requirement)
    _refuse_overrides(overrides)
    if req.components and req.research_purpose == "discovery":
        return _verify_mixed_training(req, root=Path(repo_root), lake_root=lake_root,
                                      parquet_reader=parquet_reader, report=report,
                                      allow_superset=allow_superset)
    try:
        plan = _prepare_plan(req, root=Path(repo_root), lake_root=lake_root,
                             overrides=overrides, report=report, allow_superset=allow_superset,
                             training_only=True)
    except CompileGap as exc:
        if (req.asset_class == "crypto_perps" and req.price_basis == "ohlcv_funding"
                and not req.all_in_family and exc.report.reason == "incompatible_price_basis"):
            _diagnose_training_funding(req, root=Path(repo_root), lake_root=lake_root,
                                       parquet_reader=parquet_reader)
        raise
    with tempfile.TemporaryDirectory(prefix="ql-trainproof-") as scratch:
        proof, _path = _build_training_component(plan, Path(scratch), parquet_reader)
        return proof


def compile_data_requirement(
    requirement: DataRequirement | Mapping[str, Any] | str | Path,
    *,
    repo_root: Path | str = ".",
    parquet_reader: Any,
    lake_root: Path | str | None = None,
    overrides: Mapping[str, Any] | None = None,
    report: ResolutionReport | None = None,
    allow_superset: bool = False,
) -> CompiledArtifact:
    """Compile one resolved requirement into a write-once fenced sandbox artifact.

    Ordering is the contract: overrides are refused first, then the resolution report is
    read, then the policy is authenticated, then window/fence arithmetic is decided, then
    the readable partitions are chosen by name — and only after all of that is the first
    raw byte read or the first file created.

    The *only* policy this accepts is the repository's signed one, loaded and digested by
    :func:`_trusted_policy`.  There is deliberately no ``policy=`` parameter: a
    ``VenuePolicy`` is a plain frozen dataclass with a caller-supplied ``sha256`` and
    unvalidated rules, so a caller-supplied object would carry the signed policy's
    authority without its HMAC, its manifest entry or its digest.

    Raises:
        CompileRefused: the request itself is refused (override, untrusted policy, input).
        CompileGap: the resolver answered ``fail_closed`` (nothing written).
        CompileNotRequired: the resolver answered ``reuse_signed`` (nothing to do).
        CompileFenceError: the fence cannot be held on this grid, partition or store.
        CompileWriteOnce: the artifact exists with different evidence.
    """
    root = Path(repo_root)
    plan = _prepare_plan(requirement, root=root, lake_root=lake_root, overrides=overrides,
                         report=report, allow_superset=allow_superset)
    req = plan.requirement

    existing = _existing_artifact(root, plan)
    if existing is not None:
        return existing

    readme = root / SANDBOX_README
    if not readme.exists():
        _create_exclusive(readme, _readme_text().encode("utf-8"))


    outcome = build_dataset(
        plan.spec,
        repo_root=root,
        dataset_dir=PARQUET_DIR,
        manifest_dir=SANDBOX_MANIFEST_DIR,
        fs=LocalRawFileSystem(plan.lake_root, expected_digests=plan.input_digests),
        parquet_reader=parquet_reader,
        frame_guard=lambda frame: _guard_plan_frame(plan, frame),
        manifest_extra_factory=_sandbox_factory(plan),
        # The evaluator resolves a dataset manifest by contract id, so the artifact publishes
        # its manifest under the sandbox contract's id rather than the dataset id.
        manifest_name=plan.contract_id,
    )

    interval = _interval(req.frequency)
    last_label = _parse_ts(outcome.last_bar)
    first_bar = _parse_ts(outcome.first_bar)
    published = [root / plan.parquet_path, root / plan.manifest_path]

    def _withdraw(reason: str) -> None:
        """A post-aggregate refusal must leave no artifact behind."""
        for path in published:
            path.unlink(missing_ok=True)
        raise CompileFenceError(reason)

    if last_label + interval > plan.fence:
        _withdraw(
            f"the compiled last bar closes at {(last_label + interval).isoformat()}, after the "
            f"holdout fence {plan.fence.isoformat()}"
        )
    if first_bar < plan.window_start:
        _withdraw(
            f"the compiled first bar {first_bar.isoformat()} precedes the window start "
            f"{plan.window_start.isoformat()}"
        )
    if int(outcome.rows) <= 0:  # pragma: no cover - the gate refuses an empty panel first
        _withdraw("the compiled panel holds no bar")

    _contract, contract_bytes = _pinned_contract(plan, outcome.parquet_sha256)
    try:
        _create_exclusive(root / plan.contract_path, contract_bytes)
    except BaseException:
        for path in published:
            path.unlink(missing_ok=True)
        raise

    manifest_bytes = (root / plan.manifest_path).read_bytes()
    record = json.loads(manifest_bytes.decode("utf-8"))
    return _artifact_from_record(plan, record, manifest_bytes, reused=False)
