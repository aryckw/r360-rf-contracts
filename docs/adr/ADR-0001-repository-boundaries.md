# ADR-0001: Repository Boundaries

Status: Accepted (M0)

Supersedes the proposed baseline seed of the same number in the program handoff bundle.

## Context

The R360 RF program spans signal processing, machine learning, mission reasoning, and
system-level acceptance. A single repository would let a DSP change break reasoning tests,
let mission vocabulary leak into RF evidence, and make it impossible to state which
version of what was proven to work with what.

Two systems already exist and are not ours to repurpose: `sortie` (deterministic scenario
and DIS truth) and `the-world-state-adapter` (observation-only materialized world state).

## Decision

Four repositories, each independently buildable and gated:

| Repository | Owns | Must never contain |
|---|---|---|
| `r360-contracts` | Protobuf schemas, generated bindings | any business logic |
| `r360-rf-evidence` | ingest, native DSP, RFML, evidence production | mission or tactical interpretation |
| `r360-reasoning` | fusion, temporal reasoning, episodes, outcomes, AAR | raw IQ, DSP |
| `r360-integration` | stack composition, cross-repo acceptance tests | production business logic |

`sortie` and `the-world-state-adapter` stay independent upstream systems. Integration
tests adapt to them; they are not patched to make R360 tests pass.

## Alternatives considered

- **Monorepo.** Simpler dependency management, but no enforceable boundary: the rule
  "no mission intent in RF evidence" would rest on reviewer memory rather than on a gate.
- **Two repositories (RF + reasoning), contracts vendored in each.** Cheaper, but there
  is then no single authority for the wire format, and the two copies drift.

## Consequences

- Cross-repository change costs more: a contract edit is a tagged release plus a pinned
  bump in each consumer, not an edit in one commit.
- Boundaries become mechanically checkable, and each repository has one gate that decides
  whether its milestone is done.
- `r360-integration` carries the burden of proving the composition, and owns
  `versions/stack.lock` as the record of which revisions were proven together.
