# Autonomous Assignment — M0 (r360-contracts)

Implement **M0 only**: v1 draft contracts, deterministic generation, cross-language
round trip, and the authoritative gate. Then freeze.

## Required outcomes

- canonical Protobuf sources under `proto/r360/*/v1/`;
- deterministic C++ and Python generation through one command, with committed output;
- cross-language round trip proven in both directions, field for field;
- structural boundary tests: stable IDs, dual time, transport neutrality, no raw IQ;
- compatibility fixtures recording the approved wire bytes;
- requirement trace and dependency/license inventory;
- one authoritative containerized gate: `docker compose run --rm gate`;
- contracts tagged and the tag recorded by `r360-integration/versions/stack.lock`.

## Prohibitions

- no business logic of any kind in this repository;
- no broker, client, persistence, or service implementation;
- no DSP, IQ handling, or mission reasoning;
- no unversioned or uncommitted generated bindings;
- no wire-visible schema edit after the freeze tag without an ADR and a version decision.

## Definition of done

`docker compose run --rm gate` exits zero, every exit criterion in `ROADMAP.md` is
individually demonstrated, and the completion report records the git SHA, the tests run,
and the known limitations.
