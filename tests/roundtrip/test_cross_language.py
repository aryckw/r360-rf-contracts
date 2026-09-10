"""REQ-CON-002: C++ and Python bindings round-trip.

Both directions are proven, and both are proven field for field rather than by
comparing printed text: Python decodes bytes the C++ tool produced, and the C++ tool
verifies bytes Python produced using MessageDifferencer.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tools import contract_tool


def fixture_names() -> list[str]:
    return contract_tool.fixture_names(
        Path(__file__).resolve().parent.parent / "fixtures" / "canonical"
    )


@pytest.mark.parametrize("name", fixture_names())
def test_python_and_cpp_produce_identical_bytes(
    name: str, fixtures_dir: Path, cpp_tool: Path, tmp_path: Path
) -> None:
    """REQ-CON-002: the same logical message is the same bytes in both languages."""
    cpp_out = tmp_path / f"{name}.cpp.bin"
    subprocess.run(
        [str(cpp_tool), "encode", str(fixtures_dir), name, str(cpp_out)],
        check=True,
        capture_output=True,
    )
    python_bytes = contract_tool.serialize(contract_tool.load_fixture(fixtures_dir, name))
    assert cpp_out.read_bytes() == python_bytes


@pytest.mark.parametrize("name", fixture_names())
def test_python_decodes_cpp_bytes(
    name: str, fixtures_dir: Path, cpp_tool: Path, tmp_path: Path
) -> None:
    """REQ-CON-002: C++ -> serialize -> Python deserialize matches field for field."""
    cpp_out = tmp_path / f"{name}.cpp.bin"
    subprocess.run(
        [str(cpp_tool), "encode", str(fixtures_dir), name, str(cpp_out)],
        check=True,
        capture_output=True,
    )
    expected = contract_tool.load_fixture(fixtures_dir, name)
    decoded = contract_tool.message_class(contract_tool.fixture_type(fixtures_dir, name))()
    decoded.ParseFromString(cpp_out.read_bytes())
    assert decoded == expected


@pytest.mark.parametrize("name", fixture_names())
def test_cpp_decodes_python_bytes(
    name: str, fixtures_dir: Path, cpp_tool: Path, tmp_path: Path
) -> None:
    """REQ-CON-002: Python -> serialize -> C++ deserialize matches field for field."""
    python_out = tmp_path / f"{name}.py.bin"
    python_out.write_bytes(contract_tool.serialize(contract_tool.load_fixture(fixtures_dir, name)))
    result = subprocess.run(
        [str(cpp_tool), "verify", str(fixtures_dir), name, str(python_out)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def test_serialization_is_deterministic_including_map_fields(fixtures_dir: Path) -> None:
    """REQ-CON-010: map ordering must not make the same message two different payloads."""
    instance = contract_tool.load_fixture(fixtures_dir, "mission_event")
    assert len(instance.attributes) > 1, "fixture must exercise a map field"
    payloads = {contract_tool.serialize(instance) for _ in range(16)}
    assert len(payloads) == 1


def test_generated_module_list_covers_every_proto(repo_root: Path) -> None:
    """A contract file missing from the module list would be untested; fail instead."""
    proto_files = sorted(
        p.relative_to(repo_root / "proto") for p in (repo_root / "proto").rglob("*.proto")
    )
    expected = {
        str(path.parent).replace("/", ".").replace("\\", ".") + "." + path.stem + "_pb2"
        for path in proto_files
    }
    assert expected == set(contract_tool.GENERATED_MODULES)
