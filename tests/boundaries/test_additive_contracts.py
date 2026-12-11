"""Additive packages (ADR-0010): own versions and digests, outside the frozen tree."""

from __future__ import annotations

import hashlib
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ADDITIVE = ROOT / "additive"
LOCK = tomllib.loads((ADDITIVE / "additive-contracts.lock").read_text(encoding="utf-8"))
FROZEN = (
    "r360.common.v1",
    "r360.evidence.v1",
    "r360.stream.v1",
    "r360.reasoning.v1",
    "r360.service.v1",
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def test_every_additive_package_matches_its_locked_digest() -> None:
    packages = LOCK["packages"]
    assert set(packages) == {"r360.source.v1", "r360.catalog.v1"}
    for name, entry in packages.items():
        path = ADDITIVE / entry["path"]
        assert digest(path) == entry["sha256"], name
        assert f"package {name};" in path.read_text(encoding="utf-8")
        assert entry["version"]


def test_additive_packages_are_outside_the_frozen_tree() -> None:
    frozen = {p.relative_to(ROOT / "proto").as_posix() for p in (ROOT / "proto").rglob("*.proto")}
    for name, entry in LOCK["packages"].items():
        assert name not in FROZEN
        assert entry["path"] not in frozen
    for path in ADDITIVE.rglob("*.proto"):
        text = path.read_text(encoding="utf-8")
        assert not any(f'import "{p.replace(".", "/")}' in text for p in FROZEN)


def test_additive_packages_compile(tmp_path: Path) -> None:
    protos = [str(ADDITIVE / e["path"]) for e in LOCK["packages"].values()]
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "grpc_tools.protoc",
            f"-I{ADDITIVE}",
            f"--python_out={tmp_path}",
            *protos,
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
