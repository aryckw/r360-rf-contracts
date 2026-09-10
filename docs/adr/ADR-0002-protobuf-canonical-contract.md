# ADR-0002: Protobuf Is the Canonical Contract

Status: Accepted (M0)

## Context

Four services in two languages exchange evidence, events, and control calls. The C++
dataplane produces evidence at low rate but high volume over time; the Python reasoning
service consumes it. Something has to be the single definition of those messages, and it
has to be checkable by machine rather than by prose.

## Decision

Protobuf 3 is the canonical schema technology. Every inter-service payload is a Protobuf
message defined in `r360-contracts` and generated into both languages from the same
`.proto` source (REQ-CON-001, REQ-CON-002).

Generated bindings are committed. `make gen` must reproduce them byte for byte, and the
gate fails on a dirty diff (REQ-CON-010).

## Alternatives considered

- **JSON Schema.** Human-readable and schema-checkable, but no compact binary encoding,
  no generated C++ types, and validation cost on the evidence path grows with volume.
- **FlatBuffers or Cap'n Proto.** Better zero-copy properties, which would matter if IQ
  crossed the wire. It does not: the hot path stays inside one process, and the wire
  carries low-rate structured evidence where Protobuf tooling maturity wins.
- **Generating bindings at build time instead of committing them.** Rejected for M0: a
  consumer would need the full protoc toolchain to build at all, and there would be no
  reviewable artifact when a contract changes.

## Consequences

- Contract changes are visible as diffs in generated code, not just in schema text.
- Every consumer needs a Protobuf runtime, which is a pinned dependency in each repository.
- Wire compatibility rules are enforceable: see `docs/VERSIONING.md` and the golden
  fixtures in `tests/fixtures/golden`.
