"""Repository rules for .proto sources.

These are the rules the R360 handoff makes non-negotiable, checked mechanically so
that "the contracts are clean" is not a matter of opinion:

* REQ-CON-001  every file is proto3
* REQ-CON-005  domain packages stay transport-neutral: they may not import the
               service package, and no message may carry MQTT/gRPC plumbing fields
* REQ-CON-009  package path and directory agree, and both end in a major version
* enum zero values are UNSPECIFIED, so an unset field is never a meaningful class
* REQ-REA-001  no contract message carries raw IQ into a consumer
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

# A domain package describes phenomena; it must not know how it is transported.
DOMAIN_PACKAGES = ("r360.common.v1", "r360.evidence.v1", "r360.stream.v1", "r360.reasoning.v1")

# Field names that would smuggle transport concerns into a domain message.
TRANSPORT_FIELD_PATTERN = re.compile(
    r"\b(mqtt_|grpc_|topic|qos|retain|broker|channel_credentials)\w*\s*=\s*\d+;"
)

# Bulk sample payloads. Raw IQ never becomes a Protobuf field: it would put an IQ
# stream on the evidence path and into Reasoning (D-021, REQ-REA-001).
RAW_IQ_PATTERN = re.compile(
    r"repeated\s+(float|double|sfixed32|sfixed64)\s+\w*(samples?|iq|waveform)\w*\s*="
    r"|\bbytes\s+\w*(samples?|iq|waveform)\w*\s*="
)

ENUM_BLOCK = re.compile(r"enum\s+(\w+)\s*\{(.*?)\}", re.DOTALL)


def check_file(path: Path, root: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    errors: list[str] = []
    rel = path.relative_to(root)

    if 'syntax = "proto3";' not in text:
        errors.append(f"{rel}: REQ-CON-001 file is not proto3")

    package_match = re.search(r"^package\s+([\w.]+);", text, re.MULTILINE)
    if not package_match:
        errors.append(f"{rel}: missing package declaration")
        return errors
    package = package_match.group(1)

    expected_package = ".".join(rel.parent.parts)
    if package != expected_package:
        errors.append(
            f"{rel}: REQ-CON-009 package '{package}' does not match directory "
            f"'{expected_package}'"
        )
    if not re.fullmatch(r".*\.v\d+", package):
        errors.append(f"{rel}: REQ-CON-009 package '{package}' has no major version suffix")

    imports = re.findall(r'^import\s+"([^"]+)";', text, re.MULTILINE)
    if package in DOMAIN_PACKAGES:
        for imported in imports:
            if imported.startswith("r360/service/"):
                errors.append(
                    f"{rel}: REQ-CON-005 domain package '{package}' imports the service "
                    f"package ('{imported}')"
                )
        if TRANSPORT_FIELD_PATTERN.search(text):
            errors.append(f"{rel}: REQ-CON-005 transport-specific field in a domain message")

    if RAW_IQ_PATTERN.search(text):
        errors.append(f"{rel}: REQ-REA-001 raw sample/IQ payload field in a contract message")

    for enum_name, body in ENUM_BLOCK.findall(text):
        zero = re.search(r"(\w+)\s*=\s*0\s*;", body)
        if not zero:
            errors.append(f"{rel}: enum {enum_name} has no zero value")
        elif not zero.group(1).endswith("UNSPECIFIED"):
            errors.append(
                f"{rel}: enum {enum_name} zero value '{zero.group(1)}' must end in UNSPECIFIED"
            )

    if "required " in text:
        errors.append(f"{rel}: proto2 'required' is not permitted")

    return errors


def main(argv: list[str]) -> int:
    root = Path(argv[1] if len(argv) > 1 else "proto")
    files = sorted(root.rglob("*.proto"))
    if not files:
        print(f"no .proto files under {root}", file=sys.stderr)
        return 1

    errors: list[str] = []
    for path in files:
        errors.extend(check_file(path, root))

    for error in errors:
        print(f"proto-lint: {error}", file=sys.stderr)
    if errors:
        return 1
    print(f"proto-lint: {len(files)} files clean")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
