# ADR-0010: Additive packages beside the frozen tree

Status: accepted for R360-DF-WP-003 (owner-approved work package, 2026-12-11).

## Context
The data fabric adds two wire packages, `r360.source.v1` (DIS source evidence, E4) and
`r360.catalog.v1` (read-only evidence catalog, E4-COMPLETION/E6). They were drafted in the-readiness-360
and their move here was deferred to WP-3. The five-package tree under `proto/` is frozen at
`contracts/v1.0.0-alpha.1` (`proto_tree_sha256` b4ec52b6…) and pinned by every consumer's `contracts.lock`;
changing it would re-open M0–M5.

## Decision
Additive packages live under `additive/`, outside `proto/`, with their own versions and SHA-256 in
`additive/additive-contracts.lock`. This repository is their single authoritative home. Consumers
(the-readiness-360, r360-reasoning) vendor the files byte for byte and record the source revision and
digest; r360-integration's stack lock checks that every copy agrees with this lock. `proto/`,
`contracts.lock` behaviour, `make gen` and the frozen tag are unchanged.

## Consequences
`tests/boundaries/test_additive_contracts.py` recomputes the digests, compiles both packages and asserts
that neither is inside the frozen tree. A wire change to an additive package bumps only its own version.
