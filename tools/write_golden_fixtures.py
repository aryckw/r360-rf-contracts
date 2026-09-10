"""Regenerate the approved wire bytes for the current contract version.

Golden payloads are what `tests/compatibility` compares against, so rewriting them is a
deliberate act: it needs a version decision per docs/VERSIONING.md and an ADR when the
change is wire-visible. This tool refuses to write bytes the C++ side does not agree
with, so a golden payload can never encode a Python-only interpretation of the schema.
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

from tools import contract_tool


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=Path, default=Path("tests/fixtures/canonical"))
    parser.add_argument("--golden", type=Path, default=Path("tests/fixtures/golden"))
    parser.add_argument("--cpp-tool", type=Path, default=Path("build/contract_tool"))
    args = parser.parse_args()

    if not args.cpp_tool.exists():
        print(f"golden: {args.cpp_tool} is not built; run `make build` first")
        return 1

    args.golden.mkdir(parents=True, exist_ok=True)
    written = 0
    for name in contract_tool.fixture_names(args.fixtures):
        payload = contract_tool.serialize(contract_tool.load_fixture(args.fixtures, name))
        target = args.golden / f"{name}.bin"
        target.write_bytes(payload)
        result = subprocess.run(
            [str(args.cpp_tool), "verify", str(args.fixtures), name, str(target)],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            print(f"golden: C++ rejected the payload for {name}:\n{result.stderr}")
            return 1
        written += 1
        print(f"golden: wrote {target} ({len(payload)} bytes)")

    stale = sorted(
        path
        for path in args.golden.glob("*.bin")
        if path.stem not in set(contract_tool.fixture_names(args.fixtures))
    )
    for path in stale:
        path.unlink()
        print(f"golden: removed {path} (no canonical fixture)")

    print(f"golden: {written} approved payloads for contract {contract_tool.contract_version()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
