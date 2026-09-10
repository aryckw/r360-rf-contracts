# ADR-0009: Separate protoc Toolchains for C++ and Python

Status: Accepted (M0)

## Context

The C++ bindings must compile against the Protobuf runtime available to the C++ services;
on the pinned Debian bookworm base that is 3.21.12 with gRPC 1.51.1. The Python bindings
must import against the Protobuf runtime the Python services use; generated Python from
protoc 3.21 requires a 4.21-or-newer Python runtime, and the ecosystem the reasoning
service depends on is built against 4.25.

Forcing one protoc version for both languages means either building Protobuf and gRPC C++
from source in every image, or holding the Python runtime back to match Debian.

## Decision

Generate each language with the toolchain that matches its runtime, both pinned:

| Language | Generator | Runtime |
|---|---|---|
| C++ | apt `protoc` 3.21.12 + `grpc_cpp_plugin` 1.51.1 | `libprotobuf` 3.21.12, `grpc++` 1.51.1 |
| Python | pip `grpcio-tools` 1.62.2 | `protobuf` 4.25.3, `grpcio` 1.62.2 |

This is safe precisely because the thing being shared is the wire format, not the
generated code. The gate proves it rather than assuming it: every canonical fixture is
encoded by both languages, the bytes must be identical, and each language must decode the
other's bytes field for field (REQ-CON-002).

## Alternatives considered

- **Build Protobuf and gRPC from source at a single version.** One toolchain, at the cost
  of a long build in every image and the loss of distribution security updates. Worth
  revisiting if a wire-level disagreement ever appears; the round-trip gate is what would
  detect it.
- **Hold Python to protobuf 3.21.** Puts the reasoning service on an unsupported runtime
  and conflicts with the ML tooling it will need from M8.

## Consequences

- Two generator versions appear in the dependency inventory and both are pinned.
- A toolchain upgrade is visible as a diff in committed generated code.
- If the two generators ever disagree on the wire, the round-trip tests fail loudly at the
  gate instead of producing a subtle field mismatch in production.
