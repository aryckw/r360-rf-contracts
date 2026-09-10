# ADR-0008: Consumers Vendor the Proto Tree at a Pinned Hash

Status: Accepted (M0)

## Context

`r360-rf-evidence` and `r360-reasoning` must build on their own, in their own containers,
from their own Docker build context. A Docker build context cannot reach a sibling
directory, so a build that reads `../r360-contracts/proto` cannot work without collapsing
the four repositories into one build context and losing the boundary of ADR-0001.

The alternatives are to publish the contracts as artifacts, or to vendor them.

## Decision

Each consuming repository vendors the `proto/` tree under `contracts/proto/` and records
what it vendored in `contracts.lock`:

```toml
contract_version = "1.0.0-alpha.1"
contract_tag = "contracts/v1.0.0-alpha.1"
proto_tree_sha256 = "<sha256 of the canonical file listing and contents>"
```

The gate in each consumer recomputes the hash of its vendored tree and fails on mismatch,
so a hand-edited local copy of a contract cannot pass. `r360-integration` additionally
asserts that every service reports the same `contract_version` on health before it runs a
scenario (REQ-INT-004).

The tree hash is computed over the sorted relative paths and file contents, so it is
independent of checkout order, file timestamps, and line-ending translation on Windows.

## Alternatives considered

- **Publish a package (pip wheel, Conan, or a container image with headers).** The right
  answer once there is a registry to publish to. It adds a release pipeline that M0 does
  not have and does not need to prove the M0 exit criteria.
- **Git submodules.** Pins a revision, but every clone and CI job grows a submodule step,
  and the pinned revision is not visible in a diff as content.
- **A shared parent build context.** Fastest to write, and it destroys the repository
  boundary that ADR-0001 exists to enforce.

## Consequences

- A contract change is a deliberate two-step: tag in `r360-contracts`, then re-vendor and
  bump `contracts.lock` in each consumer, which is exactly the friction the freeze rule
  wants.
- The vendored copy is verifiable rather than trusted.
- `tools/vendor_contracts.py` in each consumer performs the copy and lock update, so the
  step is mechanical and reviewable.
