"""Read-only MarketSnapshot facade for contract and exploratory dataset discovery.

Resolves either a logical market selector (``"crypto_perps/4h"``) or an explicit
``contract_id`` (``"CRYPTO_PERPS_4H_V1"``) into a pinned, open exploratory snapshot.
Deprecated and archived contracts are refused fail-closed, and ``holdout_data_path``
is never exposed.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from warden.contract_source import active_contract_paths, resolve_contract_source
from warden.contracts import EvaluationContract, load_contract
from warden.lifecycle import LifecycleRegistry, load_lifecycle_registry
from warden_ops.venue_policy import (
    SelectionGroupResolutionError,
    VenuePolicy,
    VenuePolicyError,
    load_venue_policy,
    require_selection_group,
)

__all__ = [
    "AmbiguousMarketSnapshotError",
    "MarketSnapshot",
    "MarketSnapshotError",
    "MarketSnapshotNotFoundError",
    "list_market_snapshots",
    "resolve_market_snapshot",
]


class MarketSnapshotError(ValueError):
    """Base error for MarketSnapshot lookup and resolution."""


class MarketSnapshotNotFoundError(MarketSnapshotError, FileNotFoundError):
    """No open contract matches the requested market selector or contract_id."""


class AmbiguousMarketSnapshotError(MarketSnapshotError):
    """A logical market selector matches more than one open contract."""


@dataclass(frozen=True)
class MarketSnapshot:
    """Resolved, non-holdout metadata view of an active contract and its exploratory slice."""

    market: str
    contract_id: str
    asset_class: str
    frequency: str
    exploratory_data_path: str
    resolved_exploratory_path: str
    exploratory_exists: bool
    data_snapshot_sha256: str
    data_provenance: str
    execution_mode: str
    train_start: str
    val_start: str
    val_end: str
    holdout_start: str
    lifecycle_status: str
    is_auto_variant: bool
    contract_path: str
    capability: str = "TIER2_ADMITTED"
    tier1_ready: bool = True
    tier2_ready: bool = True
    selection_group_id: str = ""
    blocking_reasons: tuple[str, ...] = ()
    price_basis: str = ""
    assets: tuple[str, ...] = ()
    instrument_semantics: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-safe dictionary that excludes ``holdout_data_path``."""
        return asdict(self)


def _rel_posix(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _safe_load_venue_policy(root: Path) -> VenuePolicy | None:
    """Load the trusted venue policy once, or ``None`` when absent/untrusted."""
    try:
        return load_venue_policy(root)
    except VenuePolicyError:
        return None


def _read_manifest_metadata(
    root: Path, contract_id: str
) -> tuple[bool, str, tuple[str, ...], str, bool]:
    """Read #116 ``price_basis``, ``instrument_semantics``, and ``coverage`` metadata."""
    manifest_path = root / "contracts" / "datasets" / f"{contract_id}.json"
    if not manifest_path.is_file():
        return (False, "", (), "", True)
    try:
        record = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return (True, "", (), "", False)
    if not isinstance(record, Mapping):
        return (True, "", (), "", False)

    dataset = record.get("dataset") if isinstance(record.get("dataset"), Mapping) else {}
    coverage = record.get("coverage") if isinstance(record.get("coverage"), Mapping) else {}

    raw_basis = record.get("price_basis") or dataset.get("price_basis")
    price_basis = raw_basis.strip() if isinstance(raw_basis, str) and raw_basis.strip() else ""

    raw_sem = record.get("instrument_semantics") or dataset.get("instrument_semantics")
    instrument_semantics = raw_sem.strip() if isinstance(raw_sem, str) and raw_sem.strip() else ""

    raw_assets = dataset.get("assets")
    assets_list: list[str] = []
    if isinstance(raw_assets, list) and all(isinstance(a, str) for a in raw_assets):
        assets_list = [str(a) for a in raw_assets if str(a).strip()]
    elif isinstance(coverage.get("per_asset"), Mapping):
        assets_list = [str(a) for a in coverage["per_asset"] if str(a).strip()]

    first_bar = dataset.get("first_bar") or coverage.get("min")
    has_valid = bool(price_basis and assets_list and isinstance(first_bar, str) and first_bar.strip())
    return (True, price_basis, tuple(sorted(set(assets_list))), instrument_semantics, has_valid)


def _resolve_capability(
    contract: EvaluationContract,
    entry: Any,
    archived: Any,
    policy: VenuePolicy | None,
) -> tuple[str, bool, bool, str, tuple[str, ...]]:
    if (entry is not None and entry.blocking) or archived is not None:
        reasons: list[str] = []
        if entry is not None and entry.blocking:
            reasons.append(f"lifecycle_blocked: {entry.status}: {entry.reason}")
        if archived is not None:
            reasons.append(f"archived_contract: {archived.archive_path}")
        return ("CLOSED", False, False, "", tuple(reasons))

    if policy is None:
        return ("TIER2_ADMITTED", True, True, "", ())

    try:
        selection_group_id = require_selection_group(
            policy, contract.asset_class, contract.frequency
        )
    except SelectionGroupResolutionError as exc:
        return (
            "TIER1_ONLY",
            True,
            False,
            "",
            (f"unmapped_venue_policy: {exc}",),
        )

    return ("TIER2_ADMITTED", True, True, selection_group_id, ())


def _build_snapshot(
    contract: EvaluationContract,
    contract_path: Path,
    root: Path,
    lifecycle: LifecycleRegistry,
    *,
    policy: VenuePolicy | None = None,
) -> MarketSnapshot:
    entry = lifecycle.entry(contract.contract_id)
    archived = lifecycle.archived_entry(contract.contract_id)
    lifecycle_status = (
        entry.status
        if entry is not None
        else ("ARCHIVED" if archived is not None else "OPEN")
    )
    capability, tier1_ready, tier2_ready, selection_group_id, blocking_reasons = (
        _resolve_capability(contract, entry, archived, policy)
    )
    manifest_exists, price_basis, assets, instrument_semantics, manifest_ready = (
        _read_manifest_metadata(root, contract.contract_id)
    )
    if manifest_exists and not manifest_ready and capability != "CLOSED":
        blocking_reasons = (*blocking_reasons, "manifest_missing_price_basis_or_coverage")
        tier2_ready = False
        capability = "TIER1_ONLY"
    exp_candidate = root / contract.exploratory_data_path
    exp_exists = exp_candidate.is_file()
    resolved_exp = str(exp_candidate.resolve()) if exp_exists else ""
    return MarketSnapshot(
        market=f"{contract.asset_class}/{contract.frequency}",
        contract_id=contract.contract_id,
        asset_class=contract.asset_class,
        frequency=contract.frequency,
        exploratory_data_path=Path(contract.exploratory_data_path).as_posix(),
        resolved_exploratory_path=resolved_exp,
        exploratory_exists=exp_exists,
        data_snapshot_sha256=contract.data_snapshot_sha256,
        data_provenance=contract.data_provenance,
        execution_mode=contract.execution_mode,
        train_start=contract.train_start.isoformat(),
        val_start=contract.val_start.isoformat(),
        val_end=contract.val_end.isoformat(),
        holdout_start=contract.holdout_start.isoformat(),
        lifecycle_status=lifecycle_status,
        is_auto_variant=contract.contract_id.startswith("AUTO_"),
        contract_path=_rel_posix(contract_path, root),
        capability=capability,
        tier1_ready=tier1_ready,
        tier2_ready=tier2_ready,
        selection_group_id=selection_group_id,
        blocking_reasons=blocking_reasons,
        price_basis=price_basis,
        assets=assets,
        instrument_semantics=instrument_semantics,
    )


def list_market_snapshots(
    repo_root: Path | str = ".",
    *,
    open_only: bool = True,
    asset_class: str | None = None,
    frequency: str | None = None,
    include_auto: bool = False,
) -> list[MarketSnapshot]:
    """List active contracts as :class:`MarketSnapshot` records in deterministic order."""
    root = Path(repo_root)
    lifecycle = load_lifecycle_registry(root)
    policy = _safe_load_venue_policy(root)
    ac_filter = asset_class.strip().lower() if asset_class else None
    freq_filter = frequency.strip().lower() if frequency else None

    snapshots: list[MarketSnapshot] = []
    for path in active_contract_paths(root):
        contract = load_contract(path)
        cid = contract.contract_id
        if open_only:
            entry = lifecycle.entry(cid)
            if (entry is not None and entry.blocking) or lifecycle.archived_entry(cid) is not None:
                continue
        if not include_auto and cid.startswith("AUTO_"):
            continue
        if ac_filter is not None and contract.asset_class.lower() != ac_filter:
            continue
        if freq_filter is not None and contract.frequency.lower() != freq_filter:
            continue
        snapshots.append(_build_snapshot(contract, path, root, lifecycle, policy=policy))

    snapshots.sort(key=lambda s: (s.asset_class, s.frequency, s.is_auto_variant, s.contract_id))
    return snapshots


def resolve_market_snapshot(selector: str, repo_root: Path | str = ".") -> MarketSnapshot:
    """Resolve an open ``asset_class/frequency`` market or exact ``contract_id``."""
    raw = str(selector).strip()
    if not raw:
        raise MarketSnapshotNotFoundError("Market selector must not be empty")

    root = Path(repo_root)
    lifecycle = load_lifecycle_registry(root)

    if "/" not in raw:
        lifecycle.assert_open(raw)
        src = resolve_contract_source(root, raw, allow_archive=False)
        contract = load_contract(src.path)
        policy = _safe_load_venue_policy(root)
        return _build_snapshot(contract, src.path, root, lifecycle, policy=policy)

    asset_part, freq_part = raw.split("/", 1)
    ac = asset_part.strip().lower()
    freq = freq_part.strip().lower()
    if not ac or not freq or "/" in freq_part:
        raise MarketSnapshotNotFoundError(f"Invalid market selector: {selector!r}")

    matches = list_market_snapshots(
        root,
        open_only=True,
        asset_class=ac,
        frequency=freq,
        include_auto=True,
    )
    if len(matches) > 1:
        non_auto = [m for m in matches if not m.is_auto_variant]
        if non_auto:
            matches = non_auto

    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        candidates = ", ".join(m.contract_id for m in matches)
        raise AmbiguousMarketSnapshotError(
            f"Ambiguous market '{ac}/{freq}' matches multiple open contracts: {candidates}. "
            "Pass an exact contract_id."
        )
    raise MarketSnapshotNotFoundError(f"No open contract matches market '{ac}/{freq}'")
