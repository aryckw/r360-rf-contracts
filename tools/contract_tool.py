"""Python half of the cross-language contract round trip (REQ-CON-002).

Mirrors cpp/src/contract_tool.cc command for command so the two languages can encode
each other's fixtures and verify each other's bytes:

    python tools/contract_tool.py encode   <fixtures_dir> <name> <out.bin>
    python tools/contract_tool.py verify   <fixtures_dir> <name> <in.bin>
    python tools/contract_tool.py selftest [fixtures_dir]
    python tools/contract_tool.py version
"""

from __future__ import annotations

import argparse
import importlib
from pathlib import Path
from typing import Any

from google.protobuf import descriptor_pool, json_format, message, message_factory

# Importing every generated module populates the default descriptor pool, which is how
# a message is resolved by name. A contract file that is not listed here is invisible to
# the round trip, so tests assert that this list covers proto/ exhaustively.
GENERATED_MODULES = (
    "r360.common.v1.common_pb2",
    "r360.evidence.v1.evidence_pb2",
    "r360.stream.v1.stream_pb2",
    "r360.reasoning.v1.reasoning_pb2",
    "r360.service.v1.services_pb2",
)

DEFAULT_FIXTURES = Path("tests/fixtures/canonical")


def load_generated() -> None:
    for module in GENERATED_MODULES:
        importlib.import_module(module)


def message_class(type_name: str) -> Any:
    load_generated()
    descriptor = descriptor_pool.Default().FindMessageTypeByName(type_name)
    return message_factory.GetMessageClass(descriptor)


def file_descriptors() -> list[Any]:
    load_generated()
    return [importlib.import_module(module).DESCRIPTOR for module in GENERATED_MODULES]


def all_message_type_names() -> list[str]:
    """Every message the contracts define, nested types included."""
    names: list[str] = []

    def walk(descriptor: Any) -> None:
        names.append(descriptor.full_name)
        for nested in descriptor.nested_types:
            walk(nested)

    for file_descriptor in file_descriptors():
        for descriptor in file_descriptor.message_types_by_name.values():
            walk(descriptor)
    return sorted(names)


def all_enum_descriptors() -> list[Any]:
    """Every enum the contracts define, top-level and nested."""
    enums: list[Any] = []

    def walk(descriptor: Any) -> None:
        enums.extend(descriptor.enum_types)
        for nested in descriptor.nested_types:
            walk(nested)

    for file_descriptor in file_descriptors():
        enums.extend(file_descriptor.enum_types_by_name.values())
        for descriptor in file_descriptor.message_types_by_name.values():
            walk(descriptor)
    return enums


def fixture_type(fixtures_dir: Path, name: str) -> str:
    return (fixtures_dir / f"{name}.type").read_text(encoding="utf-8").strip()


def load_fixture(fixtures_dir: Path, name: str) -> message.Message:
    type_name = fixture_type(fixtures_dir, name)
    instance = message_class(type_name)()
    json_format.Parse((fixtures_dir / f"{name}.json").read_text(encoding="utf-8"), instance)
    return instance


def serialize(instance: message.Message) -> bytes:
    """Deterministic bytes: map entries ordered by key, stable across runs and languages."""
    payload: bytes = instance.SerializeToString(deterministic=True)
    return payload


def fixture_names(fixtures_dir: Path) -> list[str]:
    return sorted(path.stem for path in fixtures_dir.glob("*.type"))


def contract_version() -> str:
    module = importlib.import_module("r360_contract_version")
    version: str = module.CONTRACT_VERSION
    return version


def encode(fixtures_dir: Path, name: str, out: Path) -> int:
    out.write_bytes(serialize(load_fixture(fixtures_dir, name)))
    return 0


def verify(fixtures_dir: Path, name: str, path: Path) -> int:
    expected = load_fixture(fixtures_dir, name)
    decoded = message_class(fixture_type(fixtures_dir, name))()
    decoded.ParseFromString(path.read_bytes())
    if decoded != expected:
        print(f"verify: {name}: decoded message differs from fixture")
        print(f"  expected: {expected}")
        print(f"  actual:   {decoded}")
        return 1
    print(f"verify: {name} matches {fixture_type(fixtures_dir, name)} field for field")
    return 0


def selftest(fixtures_dir: Path) -> int:
    names = fixture_names(fixtures_dir)
    if not names:
        print(f"selftest: no fixtures under {fixtures_dir}")
        return 1
    for name in names:
        instance = load_fixture(fixtures_dir, name)
        first = serialize(instance)
        if first != serialize(instance):
            print(f"selftest: {name}: serialization is not deterministic")
            return 1
        decoded = message_class(fixture_type(fixtures_dir, name))()
        decoded.ParseFromString(first)
        if decoded != instance:
            print(f"selftest: {name}: round trip changed the message")
            return 1
        print(f"selftest: {name} ({fixture_type(fixtures_dir, name)}) ok, {len(first)} bytes")
    print(f"selftest: {len(names)} fixtures, contract {contract_version()}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    encode_parser = sub.add_parser("encode")
    encode_parser.add_argument("fixtures_dir", type=Path)
    encode_parser.add_argument("name")
    encode_parser.add_argument("out", type=Path)

    verify_parser = sub.add_parser("verify")
    verify_parser.add_argument("fixtures_dir", type=Path)
    verify_parser.add_argument("name")
    verify_parser.add_argument("path", type=Path)

    selftest_parser = sub.add_parser("selftest")
    selftest_parser.add_argument("fixtures_dir", type=Path, nargs="?", default=DEFAULT_FIXTURES)

    sub.add_parser("version")

    args = parser.parse_args()
    if args.command == "version":
        print(contract_version())
        return 0
    if args.command == "encode":
        return encode(args.fixtures_dir, args.name, args.out)
    if args.command == "verify":
        return verify(args.fixtures_dir, args.name, args.path)
    return selftest(args.fixtures_dir)


if __name__ == "__main__":
    raise SystemExit(main())
