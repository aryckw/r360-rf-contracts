# ADR-0006: Native and Python Language Boundary

Status: Accepted (M0)

## Context

The sample-rate path must sustain wideband IQ without per-sample allocation or
interpreter overhead. The dataset, training, evaluation, analyst, and reasoning work
benefits far more from the Python ecosystem than from raw speed.

## Decision

- **C++20 native** owns everything at sample rate: source adapters, buffer pools, the
  processing graph, detection, feature extraction, and production model inference
  (REQ-RF-010).
- **Python** owns dataset generation, training, evaluation, model export, analyst
  tooling, and the entire Reasoning Service (D-007).
- No Python object enters the sample-rate path. No DSP or IQ handling enters Reasoning.
- Both languages consume the same contracts, generated from the same `.proto` files.

For this repository the consequence is concrete: bindings are generated for both
languages, and the gate proves they agree on the wire in both directions before either
service is allowed to depend on them.

## Alternatives considered

- **Python throughout with NumPy and native extensions.** Adequate for offline analysis;
  it cannot give the allocation and latency guarantees M2 has to prove, and it makes the
  edge profile harder to bound.
- **C++ throughout, including reasoning.** Loses the ML and LLM ecosystem where the
  reasoning work actually lives, for a service whose message rate is low.
- **Rust for the dataplane.** Attractive on memory safety; rejected for M0 because the
  mature SDR, DSP, CUDA, and ONNX Runtime integrations we intend to reuse are C++ first,
  and D-032 prefers reuse over reimplementation.

## Consequences

- Two toolchains, two dependency inventories, and a cross-language round-trip gate.
- The boundary is a contract, not a convention: it is checked by dependency and import
  tests in both service repositories.
