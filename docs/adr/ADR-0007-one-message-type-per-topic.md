# ADR-0007: One Protobuf Message Type Per MQTT Topic

Status: Accepted (M0)

## Context

Protobuf payloads are not self-describing. A consumer that subscribes to a topic carrying
more than one message type has no reliable way to decide how to parse a payload: parsing
one message type as another frequently succeeds and yields silent nonsense rather than an
error.

ADR-0005 forbids putting an envelope or type discriminator inside domain messages, so the
discriminator has to live somewhere else. The topic is the natural place.

## Decision

Each MQTT topic carries exactly one Protobuf message type:

| Topic | Message |
|---|---|
| `r360/v1/{session_id}/rf/evidence` | `r360.evidence.v1.DerivedEvidence` |
| `r360/v1/{session_id}/rf/lifecycle` | `r360.stream.v1.StreamLifecycleEvent` |
| `r360/v1/{session_id}/rf/diagnostics` | `r360.stream.v1.StreamDiagnostic` |
| `r360/v1/{session_id}/reasoning/events` | `r360.reasoning.v1.MissionEvent` |
| `r360/v1/{session_id}/reasoning/episodes` | `r360.reasoning.v1.MissionEpisode` |
| `r360/v1/{session_id}/reasoning/outcomes` | `r360.reasoning.v1.ReasoningOutcome` |
| `r360/v1/{session_id}/health/{service}` | `r360.service.v1.HealthResponse` (retained) |

`rf/lifecycle` is an addition to the topic list in the handoff architecture, which listed
`rf/diagnostics` alone. Lifecycle events and diagnostics are different message types, and
merging them onto one topic would violate this ADR; splitting them is consistent with the
existing hierarchy and costs nothing.

## Alternatives considered

- **`google.protobuf.Any` envelope.** Self-describing, at the cost of a type URL on every
  message and a registry lookup on every parse; it also re-introduces transport framing
  into the payload.
- **A one-byte type tag prefix.** Cheap, but it makes the payload no longer a canonical
  Protobuf message, so file fixtures and wire payloads stop being interchangeable.

## Consequences

- The topic table above is part of the contract, and `r360-integration` asserts it.
- Adding a message type to the async path means adding a topic, which is a reviewable act.
