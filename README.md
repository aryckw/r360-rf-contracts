# r360-contracts

Versioned Protobuf contracts and generated C++/Python bindings for the R360 RF Evidence
and Reasoning program. This repository owns **no business logic** — no DSP, no reasoning,
no broker code, no persistence (D-002).

```bash
docker compose run --rm gate     # the authoritative gate; on Windows: .\gate.ps1
docker compose run --rm shell    # same image, interactive
```

## What is in here

| Path | Contents |
|---|---|
| `proto/r360/common/v1` | dual time, observation/provenance/entity references, sample ranges |
| `proto/r360/evidence/v1` | `DerivedEvidence`, features, classifications, novelty |
| `proto/r360/stream/v1` | replay/ingest lifecycle events and typed stream diagnostics |
| `proto/r360/reasoning/v1` | `MissionEvent`, minimal `MissionEpisode`, `ReasoningOutcome` |
| `proto/r360/service/v1` | gRPC control/health/replay services |
| `generated/` | committed C++ and Python bindings; regenerate with `make gen` |
| `tests/fixtures/canonical` | one JSON fixture per message, encoded by both languages |
| `tests/fixtures/golden` | approved wire bytes for this contract version |

## Consuming repositories

`r360-rf-evidence` and `r360-reasoning` vendor the `proto/` tree at a pinned contract
version and verify the vendored copy against `contracts.lock` (ADR-0008). `r360-integration`
records the same version in `versions/stack.lock` and refuses to run a scenario when the
services report different contract versions.
