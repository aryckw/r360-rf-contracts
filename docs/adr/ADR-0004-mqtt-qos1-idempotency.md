# ADR-0004: MQTT QoS 1 With Idempotent Consumers

Status: Accepted (M0)

## Context

Evidence and events are asynchronous, fan-out, and must survive a consumer restart. QoS 0
loses messages silently, which is unacceptable for evidence. QoS 2 buys exactly-once
delivery at the cost of a four-step handshake, broker state, and latency — and it only
guarantees delivery semantics, not processing semantics: a consumer that crashes after
processing and before acknowledging still reprocesses.

## Decision

- Evidence, events, diagnostics, and outcomes publish at **QoS 1, retain=false**.
- Every such message carries a stable ID (`evidence_id`, `event_id`, `diagnostic_id`,
  `outcome_id`), and consumers deduplicate on it (REQ-CON-003, REQ-REA-002).
- Health and status may be published **retained** so a late subscriber learns current
  state without waiting for the next heartbeat.
- Message ordering is not assumed across topics. Correlation uses event and logical time
  plus IDs, never arrival order.

Duplicate delivery is therefore expected, not exceptional. The integration gate publishes
the same `DerivedEvidence` twice and asserts one persisted row, one downstream event, and
an incremented duplicate counter (REQ-INT-003).

## Alternatives considered

- **QoS 2.** Broker-side exactly-once still cannot make a consumer idempotent, so the
  application-level dedupe would exist anyway; the handshake cost buys nothing we need.
- **QoS 0 with application retries.** Reinvents delivery guarantees badly.
- **Kafka-style log with offsets.** Stronger ordering and replay, at the cost of an
  operational dependency far heavier than an MQTT broker on an edge profile (D-023).

## Consequences

- Every consumer needs a dedupe store. In M0 that is an in-memory cache plus a Postgres
  table keyed by message ID.
- IDs must be deterministic where determinism is claimed: an ID derived from a random
  UUID would make a replayed stream look like new evidence.
- Duplicate deliveries are observable as a metric rather than invisible.
