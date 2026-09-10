# AGENTS.md — r360-contracts

This repository follows the R360 common operating contract. It may add stricter rules;
it may not weaken these.

## Prime directive

Build one milestone at a time in `ROADMAP.md` order. A milestone is complete only when
`docker compose run --rm gate` exits zero **and** every milestone exit criterion is
individually satisfied.

## Read order

1. `AGENTS.md`
2. `ROADMAP.md`
3. the active milestone prompt under `prompts/`
4. `docs/REQUIREMENTS.md`
5. `docs/SDD.md`
6. `docs/VERSIONING.md` and the ADRs under `docs/adr/`

Do not jump to later milestones because their algorithms are more interesting.

## Autonomous authority

Within the active milestone you may design internal components, implement, refactor, add
tests, replace an internal algorithm with a conformant alternative, adopt an approved
third-party dependency after recording the ADR and license entry, and iterate until the
gate passes.

## External-contract freeze

At milestone start the public Protobuf/gRPC/MQTT contracts freeze. This repository *is*
the external contract, so after the M0 freeze tag any wire-visible edit requires:

1. an ADR stating the change and why it cannot wait;
2. a version decision per `docs/VERSIONING.md` — wire-breaking edits change the package
   major version (REQ-CON-009);
3. regenerated golden fixtures, reviewed as a deliberate act.

If a contract is internally contradictory and blocks a downstream milestone, write
`docs/BLOCKED.md` with the exact conflict and stop honestly.

## Repository boundaries

This repository contains schemas, generated bindings, and the tools that produce and
check them. It must never contain: DSP or IQ handling, mission reasoning, broker or
client implementations, persistence, or service business logic.

## Determinism rules

- Generation is deterministic and committed; `make gen` produces a clean diff.
- Serialization used in tests is deterministic, including map fields.
- Test IDs derive from fixture content, never from random UUIDs or wall-clock time.

## Gate tampering prohibited

Do not weaken thresholds, skip or xfail a failing test without requirement authority,
delete a negative test, narrow fixture coverage, or globally suppress type and compiler
errors. If the gate is wrong, write an ADR and leave reality visible.

## Data restrictions

Public, synthetic, or unclassified content only. No classified, CUI, or ITAR-derived
material, no real operational threat libraries, no secrets or private endpoints in
fixtures, comments, or commits.

## Definition of done

Requirement IDs identified; tests cover normal and adversarial cases; external contracts
unchanged during the milestone; deterministic tests green; docs and ADRs updated; `gate`
green; every exit criterion independently checked; completion report records git SHA,
tests run, and known limitations.

## Stop condition

Stop when the active milestone is green, or when a documented external contradiction
prevents honest continuation. A transparent blocked state beats a false green.
