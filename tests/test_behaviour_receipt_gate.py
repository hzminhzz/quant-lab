"""The release manifest records behavioural evidence when one is supplied, and re-verifies it.

Admission is where the evidence is *required* (`warden.behaviour_gate`, tested in
test_behaviour_gate.py); this file covers the release-side validator, which must still refuse a receipt
for other module bytes so a manifest can never claim evidence it does not have. The build itself no
longer demands one: a release is the codebase, not a strategy candidate.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from warden_ops.release import _validate_behaviour_block, _validate_behaviour_receipt

MODULE = "strategies/candidates/example_candidate.py"
CHECK_NAMES = ["real_train", "synthetic_clock"]


def _source(tmp_path: Path, body: str = "x = 1\n") -> Path:
    root = tmp_path / "repo"
    (root / "strategies" / "candidates").mkdir(parents=True)
    (root / MODULE).write_text(body)
    return root


def _receipt(module_sha: str, *, ok: bool = True, checks: list[str] | None = None) -> dict:
    names = checks if checks is not None else CHECK_NAMES
    return {
        "kind": "BEHAVIOURAL",
        "contract_id": "SANDBOX_INDICES_1M_7381EF383C",
        "hypothesis_id": "HYP-2026-134",
        "strategy_module": MODULE,
        "strategy_source_sha256": module_sha,
        "checks": {name: {"ok": ok} for name in names},
        "ok": ok,
    }


def _sha(root: Path) -> str:
    return hashlib.sha256((root / MODULE).read_bytes()).hexdigest()


def test_no_receipt_is_refused_and_names_the_command(tmp_path) -> None:
    root = _source(tmp_path)
    with pytest.raises(ValueError, match="requires a behavioural preflight receipt"):
        _validate_behaviour_receipt(root, None)
    with pytest.raises(ValueError, match="preflight_behaviour.py"):
        _validate_behaviour_receipt(root, None)


def test_a_receipt_for_different_module_bytes_is_refused(tmp_path) -> None:
    root = _source(tmp_path)
    stale = hashlib.sha256(b"an earlier revision\n").hexdigest()
    with pytest.raises(ValueError, match="different module bytes"):
        _validate_behaviour_receipt(root, _receipt(stale))
    # The same receipt passes once it names the bytes actually being released.
    block = _validate_behaviour_receipt(root, _receipt(_sha(root)))
    assert block["status"] == "verified"
    assert block["module_sha256"] == _sha(root)
    assert block["checks"] == CHECK_NAMES


def test_a_failed_or_partial_receipt_is_refused(tmp_path) -> None:
    root = _source(tmp_path)
    with pytest.raises(ValueError, match="did not pass"):
        _validate_behaviour_receipt(root, _receipt(_sha(root), ok=False))
    with pytest.raises(ValueError, match="missing required checks"):
        _validate_behaviour_receipt(root, _receipt(_sha(root), checks=["synthetic_clock"]))
    with pytest.raises(ValueError, match="does not name a strategy module"):
        _validate_behaviour_receipt(root, {**_receipt(_sha(root)), "strategy_module": ""})


def test_the_manifest_block_re_verifies_and_the_override_is_visible(tmp_path) -> None:
    root = _source(tmp_path)
    _validate_behaviour_block(_validate_behaviour_receipt(root, _receipt(_sha(root))))
    # An override is legal but explicit, so it can never be mistaken for a verified release.
    _validate_behaviour_block({"status": "unverified_override", "source": "preflight_behaviour/v1"})
    # So is no evidence at all: admission owns that requirement, and a release must stay verifiable.
    _validate_behaviour_block({"status": "not_required", "source": "admission-gate"})
    with pytest.raises(ValueError, match="invalid behaviour status"):
        _validate_behaviour_block({"status": "assumed", "source": "preflight_behaviour/v1"})
    with pytest.raises(ValueError, match="does not record every required check"):
        _validate_behaviour_block({
            "status": "verified", "source": "preflight_behaviour/v1", "module": MODULE,
            "module_sha256": "0" * 64, "checks": ["synthetic_clock"],
        })
