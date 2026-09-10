# r360-contracts Roadmap

Milestones execute in `MASTER-ROADMAP.md` order. A milestone is `DONE` only when
`docker compose run --rm gate` exits zero **and** every exit criterion below is
individually demonstrated.

| # | Milestone | Status |
|---|---|---|
| M0 | v1 draft contracts, deterministic generation, cross-language round trip, freeze | IN PROGRESS |
| M1 | contracts frozen; changes only by ADR + version bump | TODO |
| M6 | signature/model registry metadata contracts, if promoted to the wire | TODO |
| M8 | reasoning intake contracts exercised by a real consumer | TODO |

## M0 exit criteria for this repository

1. `gate` exits zero.
2. `make gen` is reproducible: regeneration leaves a clean git diff (REQ-CON-010).
3. C++ -> serialize -> Python deserialize and Python -> serialize -> C++ deserialize
   match field for field for every canonical fixture (REQ-CON-002).
4. Every message on an at-least-once path carries a stable ID (REQ-CON-003).
5. Evidence carries dual time (REQ-CON-004).
6. Domain packages are transport-neutral (REQ-CON-005).
7. No contract field can carry raw IQ (REQ-REA-001).
8. Requirement trace shows every active requirement referenced by a test.
9. Dependency and license inventory is complete and current.
10. Contracts are tagged `contracts/v1.0.0-alpha.1` and the tag hash is recorded by
    `r360-integration/versions/stack.lock`.
