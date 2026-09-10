"""Compatibility fixtures.

The golden payloads are the bytes previously approved for this contract version. A
schema edit that changes them is not automatically wrong, but it must be a deliberate,
reviewed act: regenerate with `make fixtures-write` and explain it in an ADR
(REQ-CON-009).
"""

from __future__ import annotations

from pathlib import Path

import pytest
from google.protobuf.unknown_fields import UnknownFieldSet

from tools import contract_tool


def fixture_names() -> list[str]:
    return contract_tool.fixture_names(
        Path(__file__).resolve().parent.parent / "fixtures" / "canonical"
    )


@pytest.mark.parametrize("name", fixture_names())
def test_golden_bytes_are_unchanged(name: str, fixtures_dir: Path, golden_dir: Path) -> None:
    """REQ-CON-009: approved wire bytes do not change without a version decision."""
    golden = golden_dir / f"{name}.bin"
    assert golden.exists(), f"missing golden payload for {name}; run `make fixtures-write`"
    assert contract_tool.serialize(contract_tool.load_fixture(fixtures_dir, name)) == (
        golden.read_bytes()
    )


@pytest.mark.parametrize("name", fixture_names())
def test_golden_bytes_decode_without_unknown_fields(
    name: str, fixtures_dir: Path, golden_dir: Path
) -> None:
    """An approved payload must still parse cleanly into the current schema.

    Unknown fields would mean the approved bytes carry something this build no longer
    understands, which is a compatibility break however well the round trip reads.
    """
    decoded = contract_tool.message_class(contract_tool.fixture_type(fixtures_dir, name))()
    decoded.ParseFromString((golden_dir / f"{name}.bin").read_bytes())
    assert len(UnknownFieldSet(decoded)) == 0


def test_contract_version_is_reported_by_the_bindings(repo_root: Path) -> None:
    """REQ-CON-009: services report a contract version that comes from the bindings."""
    version = contract_tool.contract_version()
    assert version == (repo_root / "VERSION").read_text(encoding="utf-8").strip()
