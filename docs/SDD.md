# r360-contracts Software Design Description

## Namespaces

| Package | Contents |
|---|---|
| `r360.common.v1` | `DualTime`, `ObservationReference`, `ProvenanceReference`, `EntityReference`, `SampleRange` |
| `r360.evidence.v1` | `Feature`, `Classification`, `NoveltyAssessment`, `DerivedEvidence` |
| `r360.stream.v1` | `StreamLifecycleEvent`, `StreamDiagnostic` and their typed enums |
| `r360.reasoning.v1` | `MissionEvent`, minimal `MissionEpisode`, `ReasoningOutcome` |
| `r360.service.v1` | `RfEvidenceControl`, `ReasoningControl`, health and replay messages |

Domain packages describe phenomena and never reference the service package; the
dependency may only run the other way. High-rate IQ is never a Protobuf payload.

## Generation

`make gen` is the only supported way to produce bindings:

- C++ via the apt-pinned `protoc` 3.21.12 and `grpc_cpp_plugin` 1.51.1;
- Python via the pip-pinned `grpcio-tools` 1.62.2;
- `tools/emit_version.py` writes `VERSION` into both languages, so a service can only
  report a contract version it was actually built against.

Both toolchains are pinned inside a digest-pinned base image, which is what makes
"regeneration yields a clean git diff" a meaningful assertion. The two languages use
different protoc builds on purpose (ADR-0009); they agree on the wire, which is the
property that matters and the property the round-trip tests prove.

## Test strategy

| Layer | What it proves |
|---|---|
| `tests/roundtrip` | both languages produce identical bytes and decode each other field for field |
| `tests/compatibility` | approved wire bytes for this contract version are unchanged |
| `tests/boundaries` | structural rules: stable IDs, dual time, transport neutrality, no raw IQ |
| `contract_tool selftest` | C++ round trip and deterministic serialization, independent of Python |

Canonical fixtures are held as protobuf JSON plus a `.type` sidecar, so both languages
build the same message from the same source of truth without either language owning it.

## Versioning

See `docs/VERSIONING.md`. In short: package major is the wire major; the semantic
contract version is reported by producers on health; `r360-integration/versions/stack.lock`
pins the combination that is known to work together.
