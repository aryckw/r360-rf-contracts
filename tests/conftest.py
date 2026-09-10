"""Shared test fixtures.

The C++ tool is built by `make build` before the tests run; if it is missing the tests
fail rather than skip, because a silently skipped cross-language test is exactly the
kind of false green AGENTS.md forbids.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture(scope="session")
def fixtures_dir() -> Path:
    return REPO_ROOT / "tests" / "fixtures" / "canonical"


@pytest.fixture(scope="session")
def golden_dir() -> Path:
    return REPO_ROOT / "tests" / "fixtures" / "golden"


@pytest.fixture(scope="session")
def cpp_tool() -> Path:
    path = Path(os.environ.get("R360_CONTRACT_TOOL", REPO_ROOT / "build" / "contract_tool"))
    if not path.exists():
        raise AssertionError(
            f"C++ contract tool not built at {path}; run `make build` before the tests"
        )
    return path
