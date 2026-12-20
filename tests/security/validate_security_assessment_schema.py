#!/usr/bin/env python3
"""Full Draft 2020-12 and cross-field validation for the draft evidence contract.

Requires the pinned jsonschema dependency installed by the BDFS CI job.
The fixtures are synthetic and contain no live assessment data.
"""
from copy import deepcopy
from datetime import datetime
import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "schemas/bdfs/security-assessment-evidence.schema.json"
VALID_PATH = ROOT / "tests/fixtures/security-assessment/valid-artex-fixture.json"
INVALID_PATH = ROOT / "tests/fixtures/security-assessment/invalid-missing-required-fields.json"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def semantic_errors(record):
    """Check relationships that JSON Schema cannot express portably."""
    errors = []
    assessment = record.get("assessment", {})
    started = assessment.get("started_at")
    completed = assessment.get("completed_at")
    if started and completed:
        start_dt = datetime.fromisoformat(started.replace("Z", "+00:00"))
        completed_dt = datetime.fromisoformat(completed.replace("Z", "+00:00"))
        if completed_dt < start_dt:
            errors.append("assessment.completed_at precedes assessment.started_at")

    subject_keys = [
        (item.get("subject_type"), item.get("identifier"))
        for item in record.get("subjects", [])
    ]
    if len(subject_keys) != len(set(subject_keys)):
        errors.append("subjects contain duplicate (subject_type, identifier) pairs")

    finding_ids = [item.get("finding_id") for item in record.get("findings", [])]
    if len(finding_ids) != len(set(finding_ids)):
        errors.append("findings contain duplicate finding_id values")

    for index, finding in enumerate(record.get("findings", [])):
        location = finding.get("location", {})
        start_line = location.get("start_line")
        end_line = location.get("end_line")
        if (start_line is None) != (end_line is None):
            errors.append(f"findings[{index}].location must provide both start_line and end_line")
        elif start_line is not None and end_line < start_line:
            errors.append(f"findings[{index}].location.end_line precedes start_line")
    return errors


def validate_record(validator, record):
    schema_errors = list(validator.iter_errors(record))
    if schema_errors:
        return [
            f"{error.json_path}: {error.message}" for error in schema_errors
        ]
    return semantic_errors(record)


def main() -> int:
    schema = load(SCHEMA_PATH)
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())

    valid = load(VALID_PATH)
    errors = validate_record(validator, valid)
    if errors:
        raise SystemExit("valid synthetic fixture rejected:\\n" + "\\n".join(
            f"- {error}" for error in errors
        ))
    if valid.get("qualification", {}).get("status") != "unqualified":
        raise SystemExit("synthetic fixture must remain unqualified")

    invalid = load(INVALID_PATH)
    if not validate_record(validator, invalid):
        raise SystemExit("negative fixture unexpectedly passed validation")

    qualified_without_review = deepcopy(valid)
    qualified_without_review["qualification"]["status"] = "qualified"
    if not validate_record(validator, qualified_without_review):
        raise SystemExit("qualified record without review provenance unexpectedly passed")

    malformed_subject_digest = deepcopy(valid)
    malformed_subject_digest["subjects"][0]["digest"] = "sha256:abc"
    if not validate_record(validator, malformed_subject_digest):
        raise SystemExit("malformed subject digest unexpectedly passed")

    malformed_timestamp = deepcopy(valid)
    malformed_timestamp["assessment"]["started_at"] = "not-a-date-time"
    if not validate_record(validator, malformed_timestamp):
        raise SystemExit("malformed date-time unexpectedly passed format validation")

    unknown_root_field = deepcopy(valid)
    unknown_root_field["unexpected_untrusted_field"] = True
    if not validate_record(validator, unknown_root_field):
        raise SystemExit("unknown root field unexpectedly passed strict schema validation")

    # Cross-field invariants not expressible in portable JSON Schema.
    reversed_assessment_time = deepcopy(valid)
    reversed_assessment_time["assessment"]["completed_at"] = "2026-12-19T09:59:00Z"
    if not validate_record(validator, reversed_assessment_time):
        raise SystemExit("completed assessment preceding its start unexpectedly passed")

    reversed_finding_range = deepcopy(valid)
    reversed_finding_range["findings"][0]["location"]["end_line"] = 3
    if not validate_record(validator, reversed_finding_range):
        raise SystemExit("finding end_line preceding start_line unexpectedly passed")

    incomplete_finding_range = deepcopy(valid)
    del incomplete_finding_range["findings"][0]["location"]["end_line"]
    if not validate_record(validator, incomplete_finding_range):
        raise SystemExit("incomplete finding line range unexpectedly passed")

    duplicate_finding = deepcopy(valid)
    duplicate_finding["findings"].append(deepcopy(duplicate_finding["findings"][0]))
    if not validate_record(validator, duplicate_finding):
        raise SystemExit("duplicate finding_id unexpectedly passed")

    duplicate_subject = deepcopy(valid)
    duplicate_subject["subjects"].append(deepcopy(duplicate_subject["subjects"][0]))
    if not validate_record(validator, duplicate_subject):
        raise SystemExit("duplicate subject identity unexpectedly passed")

    # Array limits are part of the contract's input/resource bounds.
    oversized_cases = []
    candidate = deepcopy(valid)
    candidate["subjects"] = candidate["subjects"] * 257
    oversized_cases.append(("subjects", candidate))
    candidate = deepcopy(valid)
    candidate["findings"] = candidate["findings"] * 10001
    oversized_cases.append(("findings", candidate))
    candidate = deepcopy(valid)
    candidate["coverage"]["included"] = ["item"] * 1001
    oversized_cases.append(("coverage.included", candidate))
    candidate = deepcopy(valid)
    candidate["coverage"]["excluded"] = ["item"] * 1001
    oversized_cases.append(("coverage.excluded", candidate))
    candidate = deepcopy(valid)
    candidate["coverage"]["limitations"] = ["item"] * 257
    oversized_cases.append(("coverage.limitations", candidate))
    candidate = deepcopy(valid)
    candidate["qualification"]["reasons"] = ["reason"] * 257
    oversized_cases.append(("qualification.reasons", candidate))
    candidate = deepcopy(valid)
    candidate["findings"][0]["evidence"] = [
        {"kind": "report", "digest": "sha256:" + "a" * 64}
    ] * 1001
    oversized_cases.append(("finding.evidence", candidate))
    for label, oversized in oversized_cases:
        if not validate_record(validator, oversized):
            raise SystemExit(f"oversized {label} array unexpectedly passed")

    print(
        "BDFS security-assessment draft validation: positive fixture accepted; "
        "schema, resource-bound, qualification, and cross-field negative cases rejected."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
