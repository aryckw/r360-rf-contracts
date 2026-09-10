# r360-contracts gate. This Makefile runs INSIDE the container image.
# From the Windows host, do not invoke it directly:
#     docker compose run --rm gate      (or: .\gate.ps1)
#     docker compose run --rm shell     then `make <target>`

.PHONY: help gate gen gen-check fmt fmt-cpp lint types proto-lint build test-cpp \
        test-py roundtrip compat boundaries trace deps clean

PROTO_DIR   := proto
PY_OUT      := generated/python
CPP_OUT     := generated/cpp
BUILD_DIR   := build
PROTOS      := $(shell find $(PROTO_DIR) -name '*.proto' | sort)
CONTRACT_VERSION := $(shell cat VERSION)

export PYTHONPATH := $(PY_OUT):$(CURDIR)

help:
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
	  | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

# ── THE GATE ─────────────────────────────────────────────────────────────────
# This target is the contract. It is the only thing that decides whether M0 is
# done for this repository. Do not weaken it to make a milestone pass; AGENTS.md.
gate: fmt fmt-cpp lint types proto-lint gen-check build test-cpp test-py trace deps
	@echo ""
	@echo "  r360-contracts GATE PASSED  (contracts $(CONTRACT_VERSION))"
	@echo ""

# ── generation ───────────────────────────────────────────────────────────────
gen:  ## regenerate C++ and Python bindings from proto/
	@rm -rf $(PY_OUT) $(CPP_OUT)
	@mkdir -p $(PY_OUT) $(CPP_OUT)
	protoc -I$(PROTO_DIR) --cpp_out=$(CPP_OUT) $(PROTOS)
	protoc -I$(PROTO_DIR) --grpc_out=$(CPP_OUT) \
	       --plugin=protoc-gen-grpc=$$(which grpc_cpp_plugin) \
	       $(PROTO_DIR)/r360/service/v1/services.proto
	python -m grpc_tools.protoc -I$(PROTO_DIR) \
	       --python_out=$(PY_OUT) --pyi_out=$(PY_OUT) --grpc_python_out=$(PY_OUT) $(PROTOS)
	python tools/emit_version.py --version "$(CONTRACT_VERSION)" \
	       --py-out $(PY_OUT)/r360_contract_version.py \
	       --cpp-out $(CPP_OUT)/r360/contract_version.h
	@echo "generated $(words $(PROTOS)) proto files"

gen-check: gen  ## REQ-CON-010: regeneration must produce a clean git diff
	@git diff --exit-code -- $(PY_OUT) $(CPP_OUT) \
	  || (echo "FAIL: generated bindings are stale; commit the result of 'make gen'" && exit 1)
	@test -z "$$(git ls-files --others --exclude-standard -- $(PY_OUT) $(CPP_OUT))" || ( \
	    echo "FAIL: generation produced untracked bindings; commit them:"; \
	    git ls-files --others --exclude-standard -- $(PY_OUT) $(CPP_OUT); \
	    exit 1)
	@echo "generation is deterministic and committed"

# ── static checks ────────────────────────────────────────────────────────────
fmt:  ## python formatting
	ruff format --check tools tests

fmt-cpp:  ## C++ formatting (hand-written sources only, never generated)
	clang-format --dry-run --Werror cpp/src/*.cc

lint:  ## python lint
	ruff check tools tests

types:  ## strict type check on hand-written python
	mypy --strict tools tests

proto-lint:  ## repository proto rules incl. transport neutrality (REQ-CON-005/009)
	python tools/proto_lint.py $(PROTO_DIR)

# ── build and test ───────────────────────────────────────────────────────────
build:  ## build the C++ contract library and cross-language tool
	cmake -S . -B $(BUILD_DIR) -DCMAKE_BUILD_TYPE=RelWithDebInfo >/dev/null
	cmake --build $(BUILD_DIR) -j

test-cpp: build  ## C++ self-tests
	$(BUILD_DIR)/contract_tool selftest

test-py:  ## python tests (round-trip, compatibility, boundaries)
	pytest -q tests

roundtrip: build  ## cross-language round-trip only
	pytest -q tests/roundtrip

compat: build  ## compatibility fixtures only
	pytest -q tests/compatibility

boundaries:  ## repository boundary rules only
	pytest -q tests/boundaries

# ── inventory ────────────────────────────────────────────────────────────────
trace:  ## every requirement has at least one referencing test
	python tools/trace.py

deps:  ## dependency and license inventory is current
	python tools/license_inventory.py --check

deps-write:  ## rewrite docs/DEPENDENCIES.md from docs/dependencies.toml
	python tools/license_inventory.py

fmt-write:  ## apply python and C++ formatting
	ruff format tools tests
	clang-format -i cpp/src/*.cc

# Golden payloads are the approved wire bytes for this contract version. Rewriting them
# is a deliberate act that needs an ADR and a version decision (docs/VERSIONING.md).
fixtures-write: build  ## regenerate approved wire bytes from the canonical fixtures
	python tools/write_golden_fixtures.py

clean:
	rm -rf $(BUILD_DIR) .pytest_cache .mypy_cache .ruff_cache
