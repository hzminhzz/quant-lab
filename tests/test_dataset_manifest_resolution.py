"""Unit tests for ``provenance.dataset_manifest_for``.

The resolver exists because PR-4 contracts pin ``dataset_id`` while the manifest file is
named after the dataset. Without it, ``approve-research-intent`` raised FileNotFoundError
and ``market_data`` silently dropped builder identity. The namespace must stay keyed on
the *contract*, so a compiled sandbox artifact can never resolve production evidence.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from warden.provenance import dataset_manifest_for


def _contract(contract_id: str, dataset_id: str = "") -> SimpleNamespace:
    return SimpleNamespace(
        contract_id=contract_id,
        governance=SimpleNamespace(dataset_id=dataset_id),
    )


def test_dataset_named_manifest_resolves_when_contract_named_is_absent(tmp_path: Path) -> None:
    (tmp_path / "contracts/datasets").mkdir(parents=True)
    (tmp_path / "contracts/datasets/DS_X.json").write_text("{}")

    path = dataset_manifest_for(_contract("C_X", "DS_X"), tmp_path)

    assert path.name == "DS_X.json"
    assert path.parent == tmp_path / "contracts/datasets"


def test_contract_named_manifest_wins_when_both_exist(tmp_path: Path) -> None:
    (tmp_path / "contracts/datasets").mkdir(parents=True)
    (tmp_path / "contracts/datasets/C_X.json").write_text("{}")
    (tmp_path / "contracts/datasets/DS_X.json").write_text("{}")

    assert dataset_manifest_for(_contract("C_X", "DS_X"), tmp_path).name == "C_X.json"


def test_absent_manifests_return_the_contract_path_for_the_caller_to_judge(tmp_path: Path) -> None:
    (tmp_path / "contracts/datasets").mkdir(parents=True)

    assert dataset_manifest_for(_contract("C_X", "DS_X"), tmp_path).name == "C_X.json"


def test_legacy_contract_without_dataset_id_is_unchanged(tmp_path: Path) -> None:
    (tmp_path / "contracts/datasets").mkdir(parents=True)
    (tmp_path / "contracts/datasets/C_Y.json").write_text("{}")

    assert dataset_manifest_for(_contract("C_Y"), tmp_path).name == "C_Y.json"


def test_dataset_manifest_stays_inside_the_sandbox_namespace(tmp_path: Path) -> None:
    """A sandbox contract resolves its dataset manifest under contracts/sandbox/datasets."""
    (tmp_path / "contracts/sandbox/datasets").mkdir(parents=True)
    (tmp_path / "contracts/datasets").mkdir(parents=True)
    (tmp_path / "contracts/sandbox/c_sbx.yaml").write_text("contract_id: C_SBX\n")
    (tmp_path / "contracts/sandbox/datasets/DS_SBX.json").write_text("{}")
    # A production manifest with the same dataset name must never be picked up.
    (tmp_path / "contracts/datasets/DS_SBX.json").write_text("{}")

    path = dataset_manifest_for(_contract("C_SBX", "DS_SBX"), tmp_path)

    assert path == tmp_path / "contracts/sandbox/datasets/DS_SBX.json"
