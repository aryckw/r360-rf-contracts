# ADR-0003: Dual-Time Model

Status: Accepted (M0)

## Context

Three clocks are in play and conflating them destroys both determinism and forensics:

- when the phenomenon happened at the source or in simulation;
- when an R360 service accepted the item;
- where the item sits in a deterministic replay, independent of how fast the machine ran.

A replay that reads the wall clock cannot produce the same evidence twice, and evidence
that records only one timestamp cannot answer whether a late conclusion was late because
of the sensor or because of the pipeline.

## Decision

`r360.common.v1.DualTime` carries all three, and it appears on every observation,
evidence item, lifecycle event, diagnostic, and health message (REQ-CON-004):

| Field | Meaning |
|---|---|
| `event_time` | source or simulation time of the phenomenon |
| `ingest_time` | time the receiving R360 service accepted the item |
| `logical_time_ns` | optional deterministic replay clock, nanoseconds from stream origin |

`logical_time_ns` is the only clock a deterministic algorithm may read. During replay it
advances from sample index and sample rate, never from the wall clock, which is what makes
`REPLAY_FAST` and `REPLAY_PACED` produce identical semantic output.

## Alternatives considered

- **One timestamp.** Smaller messages; no way to distinguish source lateness from
  pipeline lateness, and no deterministic replay clock at all.
- **Logical time only during replay, absent in live.** Rejected: the same message shape
  must serve both, or every consumer needs two code paths.
- **Separate wrapper message for time.** More nesting for no gain; `DualTime` is already
  the wrapper.

## Consequences

- Every producer must supply `event_time` and `ingest_time`; a missing one is a bug, not
  a default.
- Correlation in reasoning keys on event time and logical time, not on arrival order.
- Tests can assert exact logical time values, which is how M1 proves replay determinism.
