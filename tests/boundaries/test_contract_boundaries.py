"""Repository boundary rules, asserted against the descriptors rather than the text.

These are the M0 exit criteria that say what the contracts may not contain: no raw IQ
path into Reasoning, no transport plumbing in domain messages, dual time on evidence,
and a stable ID everywhere at-least-once delivery applies.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from google.protobuf.descriptor import Descriptor, FieldDescriptor

from tools import contract_tool

# Every message that travels an at-least-once MQTT path, with the field consumers
# deduplicate on (MQTT-CONTRACT.md).
MQTT_MESSAGES = {
    "r360.evidence.v1.DerivedEvidence": "evidence_id",
    "r360.stream.v1.StreamLifecycleEvent": "event_id",
    "r360.stream.v1.StreamDiagnostic": "diagnostic_id",
    "r360.reasoning.v1.MissionEvent": "event_id",
    "r360.reasoning.v1.MissionEpisode": "episode_id",
    "r360.reasoning.v1.ReasoningOutcome": "outcome_id",
}

DOMAIN_FILES = (
    "r360/common/v1/common.proto",
    "r360/evidence/v1/evidence.proto",
    "r360/stream/v1/stream.proto",
    "r360/reasoning/v1/reasoning.proto",
)

DOMAIN_PACKAGES = (
    "r360.common.v1",
    "r360.evidence.v1",
    "r360.stream.v1",
    "r360.reasoning.v1",
)

# Field-name fragments that would put delivery concerns inside a domain record.
TRANSPORT_FIELD_TERMS = ("mqtt", "grpc", "topic", "qos", "retain", "broker", "subscription")

BULK_SAMPLE_NAME_HINTS = ("sample", "iq", "waveform", "spectrogram", "raw")


def descriptor_for(type_name: str) -> Descriptor:
    return contract_tool.message_class(type_name).DESCRIPTOR


@pytest.mark.parametrize(("type_name", "id_field"), sorted(MQTT_MESSAGES.items()))
def test_mqtt_messages_carry_a_stable_id(type_name: str, id_field: str) -> None:
    """REQ-CON-003: idempotent consumption needs an ID on the message itself."""
    field = descriptor_for(type_name).fields_by_name.get(id_field)
    assert field is not None, f"{type_name} has no {id_field}"
    assert field.type == FieldDescriptor.TYPE_STRING
    assert field.label != FieldDescriptor.LABEL_REPEATED
    assert not field.has_presence, "the ID is always set; it is not an optional field"


def test_derived_evidence_carries_dual_time() -> None:
    """REQ-CON-004: event time, ingest time, and an optional deterministic replay clock."""
    observation = descriptor_for("r360.evidence.v1.DerivedEvidence").fields_by_name["observation"]
    dual_time = observation.message_type.fields_by_name["time"].message_type
    assert dual_time.full_name == "r360.common.v1.DualTime"
    assert set(dual_time.fields_by_name) == {"event_time", "ingest_time", "logical_time_ns"}
    assert dual_time.fields_by_name["logical_time_ns"].has_presence


def test_domain_files_do_not_import_the_service_package(repo_root: Path) -> None:
    """REQ-CON-005: the dependency may only run from service to domain, never back."""
    for name in DOMAIN_FILES:
        text = (repo_root / "proto" / name).read_text(encoding="utf-8")
        imports = re.findall(r'^import\s+"([^"]+)";', text, re.MULTILINE)
        offenders = [path for path in imports if path.startswith("r360/service/")]
        assert offenders == [], f"{name} imports {offenders}"


def test_domain_messages_carry_no_transport_fields() -> None:
    """REQ-CON-005: a domain message must not know how it is carried.

    Asserted against field names in the descriptors rather than against file text: prose
    in a comment (contradicting evidence "is retained") is not a transport field, and a
    text scan that cannot tell the difference teaches people to reword comments instead
    of fixing schemas.
    """
    offenders: list[str] = []
    for type_name in contract_tool.all_message_type_names():
        if not type_name.startswith(DOMAIN_PACKAGES):
            continue
        for field in descriptor_for(type_name).fields:
            if any(term in field.name.lower() for term in TRANSPORT_FIELD_TERMS):
                offenders.append(f"{type_name}.{field.name}")
    assert offenders == [], f"transport plumbing in domain messages: {offenders}"


def test_derived_evidence_shape() -> None:
    """REQ-CON-006: evidence states its source, type, confidence and provenance."""
    fields = descriptor_for("r360.evidence.v1.DerivedEvidence").fields_by_name
    for required in (
        "evidence_id",
        "observation",
        "evidence_type",
        "features",
        "classifications",
        "novelty",
        "confidence",
        "provenance",
    ):
        assert required in fields, f"DerivedEvidence is missing {required}"
    assert fields["provenance"].message_type.full_name == "r360.common.v1.ProvenanceReference"


def test_features_state_unit_method_and_quality() -> None:
    """REQ-CON-006: a bare number is not evidence; a feature says what and how."""
    fields = descriptor_for("r360.evidence.v1.Feature").fields_by_name
    assert {"name", "unit", "method", "confidence"} <= set(fields)
    assert not fields["method"].has_presence, "method is mandatory on every feature"


def test_outcomes_separate_supporting_from_contradicting_evidence() -> None:
    """REQ-CON-007: contradicting evidence is retained, never merged away."""
    fields = descriptor_for("r360.reasoning.v1.ReasoningOutcome").fields_by_name
    assert fields["supporting_evidence_ids"].label == FieldDescriptor.LABEL_REPEATED
    assert fields["contradicting_evidence_ids"].label == FieldDescriptor.LABEL_REPEATED


def test_mission_episode_stays_minimal() -> None:
    """REQ-CON-008: MissionEpisode is a grouping abstraction, not a workflow ontology."""
    assert set(descriptor_for("r360.reasoning.v1.MissionEpisode").fields_by_name) == {
        "episode_id",
        "episode_type",
        "start_time",
        "end_time",
        "entities",
        "event_ids",
        "evidence_ids",
        "confidence",
    }


def test_no_contract_message_can_carry_raw_iq() -> None:
    """REQ-REA-001: raw IQ never reaches Reasoning, because no contract field can hold it."""
    offenders: list[str] = []
    for type_name in contract_tool.all_message_type_names():
        for field in descriptor_for(type_name).fields:
            bulk_numeric = field.label == FieldDescriptor.LABEL_REPEATED and field.type in (
                FieldDescriptor.TYPE_FLOAT,
                FieldDescriptor.TYPE_DOUBLE,
            )
            is_bytes = field.type == FieldDescriptor.TYPE_BYTES
            if (bulk_numeric or is_bytes) and any(
                hint in field.name.lower() for hint in BULK_SAMPLE_NAME_HINTS
            ):
                offenders.append(f"{type_name}.{field.name}")
    assert offenders == [], f"contract fields could carry raw sample data: {offenders}"


def test_every_enum_has_an_unspecified_zero_value() -> None:
    """An unset enum must never read as a meaningful classification."""
    enums = contract_tool.all_enum_descriptors()
    assert enums, "no enums found; the descriptor walk is broken"
    for enum in enums:
        assert enum.values_by_number[0].name.endswith("UNSPECIFIED"), enum.full_name


def test_every_contract_file_is_proto3(repo_root: Path) -> None:
    """REQ-CON-001: Protobuf v3 is the canonical schema technology, with no exceptions.

    Checked against the source rather than FileDescriptor.syntax, which is deprecated in
    the runtime and would put a warning in a gate that is supposed to stay silent.
    """
    proto_files = sorted((repo_root / "proto").rglob("*.proto"))
    assert proto_files, "no contract files found"
    for path in proto_files:
        first_statement = next(
            line.strip()
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("//")
        )
        assert first_statement == 'syntax = "proto3";', path.name


def test_stream_diagnostics_state_loss_exactly() -> None:
    """REQ-CON-011: loss is typed and bounded, never an opaque count or a log line."""
    fields = descriptor_for("r360.stream.v1.StreamDiagnostic").fields_by_name
    for required in ("code", "severity", "message", "sample_range", "dropped_sample_count"):
        assert required in fields, f"StreamDiagnostic is missing {required}"
    assert fields["sample_range"].message_type.full_name == "r360.common.v1.SampleRange"

    codes = {value.name for value in fields["code"].enum_type.values}
    for required_code in (
        "SAMPLE_GAP",
        "QUEUE_OVERFLOW",
        "MALFORMED_METADATA",
        "TRUNCATED_DATA",
    ):
        assert required_code in codes, f"DiagnosticCode has no {required_code}"


def test_stream_lifecycle_reports_state_and_failure() -> None:
    """REQ-CON-011: a stream that fails says which state it failed from and why."""
    fields = descriptor_for("r360.stream.v1.StreamLifecycleEvent").fields_by_name
    for required in ("state", "previous_state", "failure_code", "failure_message"):
        assert required in fields, f"StreamLifecycleEvent is missing {required}"
    states = {value.name for value in fields["state"].enum_type.values}
    assert {"STREAM_RUNNING", "STREAM_STOPPED", "STREAM_FAILED"} <= states
