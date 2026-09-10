# r360-contracts Requirements

Each requirement carries the milestone at which it becomes active. `tools/trace.py`
fails the gate if an active requirement has no test referencing its ID.

## Contract requirements

- REQ-CON-001 [M0]: Protobuf v3 shall be the canonical inter-service schema technology.
- REQ-CON-002 [M0]: The repository shall generate C++ and Python bindings from the same
  source `.proto` files, and the two shall round-trip field for field in both directions.
- REQ-CON-003 [M0]: Messages used on at-least-once MQTT paths shall expose a stable
  message/object ID enabling idempotent consumption.
- REQ-CON-004 [M0]: RF-derived evidence shall carry event/source time and ingest time;
  deterministic replay may additionally carry logical time.
- REQ-CON-005 [M0]: Core domain messages shall not depend on MQTT- or gRPC-specific
  fields, and domain packages shall not import the service package.
- REQ-CON-006 [M0]: `DerivedEvidence` shall reference its source observation, evidence
  type, features and classifications as applicable, confidence, novelty as applicable,
  and minimal provenance; every feature shall state unit, method, and quality.
- REQ-CON-007 [M0]: `ReasoningOutcome` shall distinguish supporting from contradicting
  evidence references.
- REQ-CON-008 [M0]: `MissionEpisode` shall remain minimal: identity, type, time bounds,
  entity, event and evidence references, confidence.
- REQ-CON-009 [M0]: Wire-breaking changes after v1 release shall require a new Protobuf
  package major version; approved wire bytes shall not change silently.
- REQ-CON-010 [M0]: Schema regeneration shall be deterministic and clean-diff tested.
- REQ-CON-011 [M0]: Stream lifecycle and diagnostic messages shall express typed failure
  and loss, including the exact sample range affected, so that loss is never silent.

## Cross-repository requirements verified here

- REQ-REA-001 [M0]: The Reasoning Service shall not accept raw IQ through the canonical
  R360 evidence contract. Verified here structurally: no contract field can carry a bulk
  sample payload, so the prohibition holds by construction rather than by convention.
