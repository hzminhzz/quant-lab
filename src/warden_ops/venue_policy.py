"""Read-only, owner-approved research standards for new contracts."""

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from types import MappingProxyType
from typing import Annotated, Literal

import yaml
from pydantic import AwareDatetime, BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints

from warden_ops.integrity import (
    MANIFEST_FILE,
    VENUE_POLICY_APPROVAL_FILE,
    VENUE_POLICY_FILE,
    _manifest_entries,
    protected_manifest_entries,
    read_signed_manifest_entry,
)

AssetClass = Literal["crypto_perps", "fx", "indices", "metals", "commodities", "multi_asset"]
CadenceBucket = Literal["intraday", "daily"]
SelectionGroupID = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]+$")]
Positive = Annotated[float, Field(gt=0, allow_inf_nan=False)]
NonNegative = Annotated[float, Field(ge=0, allow_inf_nan=False)]


class VenuePolicyError(ValueError):
    """The venue policy is unavailable, is not trusted, or cannot govern this market."""


class SelectionGroupResolutionError(VenuePolicyError):
    """No policy ``selection_group_id`` resolves for a contract's market domain.

    Raised at registration time by :func:`require_selection_group`.  The message
    always names the asset class and the cadence bucket that could not be mapped,
    because "no group" must be actionable, not a bare refusal.
    """


class _PolicyLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        if not isinstance(node, yaml.MappingNode):
            raise yaml.YAMLError("expected a policy mapping")
        mapping = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str):
                raise yaml.YAMLError("policy mapping keys must be strings")
            if key in mapping:
                raise ValueError(f"duplicate policy key: {key!r}")
            mapping[key] = self.construct_object(value_node, deep=deep)
        return mapping


# Let the policy's UTC validator interpret both quoted and unquoted timestamps.
_PolicyLoader.add_constructor("tag:yaml.org,2002:timestamp", _PolicyLoader.construct_scalar)


def _utc_timestamp(value: object) -> datetime:
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("policy timestamps must be ISO-8601 datetimes with an explicit timezone")
    try:
        return value.astimezone(UTC)
    except OverflowError as exc:
        raise ValueError("policy timestamp is outside the UTC datetime range") from exc


PolicyTimestamp = Annotated[AwareDatetime, BeforeValidator(_utc_timestamp)]


def cadence_bucket(frequency: str) -> CadenceBucket:
    """Return the selection-debt cadence for a canonical contract frequency."""
    if frequency == "1d":
        return "daily"
    if frequency in ("1m", "5m", "15m", "30m", "1h", "4h", "12h"):
        return "intraday"
    raise VenuePolicyError(f"unsupported venue policy frequency: {frequency!r}")


class _PolicyFields(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)


class _AssetRules(_PolicyFields):
    taker_fee_bps: Positive
    slippage_bps: Positive
    funding_bps_per_8h: NonNegative
    allow_leverage: bool
    max_gross_leverage: Positive
    selection_groups: Annotated[dict[CadenceBucket, SelectionGroupID], Field(min_length=1)]
    # An exact producer generation may retain observed flat zero-volume candles.
    # Absence, a changed generation or a different source stays strict.
    flat_zero_volume_generations: dict[
        str, Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
    ] = Field(default_factory=dict)


class _Document(_PolicyFields):
    version: int
    train_start: PolicyTimestamp
    val_start: PolicyTimestamp
    val_end: PolicyTimestamp
    holdout_start: PolicyTimestamp
    holdout_end: PolicyTimestamp
    asset_classes: Annotated[dict[AssetClass, _AssetRules], Field(min_length=1)]


@dataclass(frozen=True, slots=True)
class VenueRules:
    """Policy floors, leverage ceiling, and debt identity for one market domain."""

    taker_fee_bps: float
    slippage_bps: float
    funding_bps_per_8h: float
    allow_leverage: bool
    max_gross_leverage: float
    selection_group_id: str
    flat_zero_volume_generations: Mapping[str, str] = field(
        default_factory=lambda: MappingProxyType({}), repr=False
    )


@dataclass(frozen=True, slots=True)
class VenuePolicy:
    """Validated policy. Load through `load_venue_policy` to authenticate its origin."""

    train_start: datetime
    val_start: datetime
    val_end: datetime
    holdout_start: datetime
    holdout_end: datetime
    sha256: str
    _rules: Mapping[tuple[str, CadenceBucket], VenueRules] = field(repr=False)

    def rules_for(self, asset_class: str, frequency: str) -> VenueRules:
        bucket = cadence_bucket(frequency)
        try:
            return self._rules[asset_class, bucket]
        except KeyError:
            raise VenuePolicyError(
                f"no venue policy rules for ({asset_class!r}, {bucket!r})"
            ) from None

    def selection_group_id(self, asset_class: str, frequency: str) -> str:
        return self.rules_for(asset_class, frequency).selection_group_id


def require_selection_group(policy: VenuePolicy, asset_class: str, frequency: str) -> str:
    """The mandatory ``selection_group_id`` for a contract's market domain (#113).

    This is the single authority every new-contract path must consult: the group
    is a policy fact, never a caller's choice and never a hardcoded mapping.  A
    domain the policy does not map fails closed, naming the asset class and the
    cadence bucket, so the refusal is actionable instead of a silent per-contract
    DSR reset.
    """
    try:
        bucket = cadence_bucket(frequency)
    except VenuePolicyError:
        bucket = None
    try:
        return policy.selection_group_id(asset_class, frequency)
    except VenuePolicyError as exc:
        domain = (f"asset class {asset_class!r} at cadence {bucket!r}"
                  if bucket is not None else f"asset class {asset_class!r} at frequency {frequency!r}")
        raise SelectionGroupResolutionError(
            f"no selection_group_id maps {domain}: {exc}") from None


class _OwnerPolicyApproval(_PolicyFields):
    schema_version: Literal[1]
    effect: Literal["exploratory_venue_policy"]
    policy_sha256: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
    principal: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    decision_reference: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


def _approved_policy_bytes(repo_root: Path) -> bytes:
    """Exact local owner decision, not a signature or authority for sealed access."""
    root = Path(repo_root).resolve()
    # Never downgrade an existing signed manifest to a local receipt.
    if not (root / VENUE_POLICY_APPROVAL_FILE).exists() or (root / (MANIFEST_FILE + ".sig")).exists():
        return read_signed_manifest_entry(root, VENUE_POLICY_FILE)
    listed = _manifest_entries((root / MANIFEST_FILE).read_text(encoding="utf-8"))
    protected = protected_manifest_entries(root)

    def read_exact(relpath: str) -> bytes:
        if listed is None or relpath not in listed or relpath not in protected:
            raise ValueError(f"owner approval requires protected manifest coverage: {relpath}")
        data = protected[relpath].read_bytes()
        if hashlib.sha256(data).hexdigest() != listed[relpath]:
            raise ValueError(f"owner approval protected input digest mismatch: {relpath}")
        return data

    data = read_exact(VENUE_POLICY_FILE)
    approval = _OwnerPolicyApproval.model_validate_json(read_exact(VENUE_POLICY_APPROVAL_FILE))
    if approval.policy_sha256 != hashlib.sha256(data).hexdigest():
        raise ValueError("owner approval policy digest mismatch")
    return data


def load_venue_policy(repo_root: Path = Path(".")) -> VenuePolicy:
    """Read the exact approved policy; no defaults, scoring, or holdout authority."""
    try:
        data = _approved_policy_bytes(repo_root)
    except (OSError, ValueError, RuntimeError) as exc:
        raise VenuePolicyError(f"cannot trust venue policy: {exc}") from exc
    try:
        document = _Document.model_validate(yaml.load(data.decode("utf-8"), Loader=_PolicyLoader))
    except (ValueError, RecursionError, yaml.YAMLError) as exc:
        raise VenuePolicyError(f"malformed venue policy: {exc}") from exc
    if document.version != 1:
        raise VenuePolicyError("malformed venue policy: version must be 1")
    if not (
        document.train_start
        < document.val_start
        < document.val_end
        <= document.holdout_start
        < document.holdout_end
    ):
        raise VenuePolicyError(
            "malformed venue policy: temporal boundaries overlap or are out of order"
        )

    rules: dict[tuple[str, CadenceBucket], VenueRules] = {}
    for asset_class, row in document.asset_classes.items():
        if not row.allow_leverage and row.max_gross_leverage > 1:
            raise VenuePolicyError(
                f"malformed venue policy: {asset_class} leverage exceeds cash cap"
            )
        for bucket, group in row.selection_groups.items():
            rules[asset_class, bucket] = VenueRules(
                row.taker_fee_bps,
                row.slippage_bps,
                row.funding_bps_per_8h,
                row.allow_leverage,
                row.max_gross_leverage,
                group,
                MappingProxyType(dict(row.flat_zero_volume_generations)),
            )
    return VenuePolicy(
        train_start=document.train_start,
        val_start=document.val_start,
        val_end=document.val_end,
        holdout_start=document.holdout_start,
        holdout_end=document.holdout_end,
        sha256=hashlib.sha256(data).hexdigest(),
        _rules=MappingProxyType(rules),
    )
