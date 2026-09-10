# ADR-0005: Transport-Neutral Domain Messages

Status: Accepted (M0)

## Context

The same `DerivedEvidence` travels over MQTT today, may be returned by a gRPC query
tomorrow, is written to Postgres as a reference, and appears in test fixtures on disk. If
the message carries topic names, QoS levels, broker identifiers, or gRPC metadata, then
every one of those paths inherits assumptions from the transport that happened to be
first.

## Decision

Domain packages (`r360.common.v1`, `r360.evidence.v1`, `r360.stream.v1`,
`r360.reasoning.v1`) describe phenomena only (REQ-CON-005):

- no transport fields: no `topic`, `qos`, `retain`, broker or channel identifiers;
- no import of `r360/service/v1`; the dependency may only run from service to domain;
- routing information lives in the topic hierarchy and in gRPC request messages, not in
  the payload.

`tools/proto_lint.py` and `tests/boundaries` both enforce this, at the text level and at
the descriptor level.

## Alternatives considered

- **An envelope message carrying topic and delivery metadata.** Convenient for debugging,
  but it puts the transport inside the record that gets persisted and replayed, and it
  tempts consumers to branch on transport details.
- **Separate message types per transport.** Duplicates the schema and guarantees drift.

## Consequences

- A consumer needs to know which topic a payload came from to interpret routing; this is
  why one topic carries exactly one message type (ADR-0007).
- Persisted evidence is transport-free, so a stored record from an MQTT delivery and one
  from a file import are the same bytes.
