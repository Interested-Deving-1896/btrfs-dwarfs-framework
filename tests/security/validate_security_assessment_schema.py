#!/usr/bin/env python3
"""Full Draft 2020-12 validation for the draft security evidence contract.

Requires the pinned jsonschema dependency installed by the BDFS CI job.
The fixtures are synthetic and contain no live assessment data.
"""
from copy import deepcopy
import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "schemas/bdfs/security-assessment-evidence.schema.json"
VALID_PATH = ROOT / "tests/fixtures/security-assessment/valid-artex-fixture.json"
INVALID_PATH = ROOT / "tests/fixtures/security-assessment/invalid-missing-required-fields.json"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    schema = load(SCHEMA_PATH)
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())

    valid = load(VALID_PATH)
    errors = list(validator.iter_errors(valid))
    if errors:
        raise SystemExit("valid synthetic fixture rejected:\n" + "\n".join(
            f"- {error.json_path}: {error.message}" for error in errors
        ))
    if valid.get("qualification", {}).get("status") != "unqualified":
        raise SystemExit("synthetic fixture must remain unqualified")

    invalid = load(INVALID_PATH)
    invalid_errors = list(validator.iter_errors(invalid))
    if not invalid_errors:
        raise SystemExit("negative fixture unexpectedly passed schema validation")

    qualified_without_review = deepcopy(valid)
    qualified_without_review["qualification"]["status"] = "qualified"
    qualified_errors = list(validator.iter_errors(qualified_without_review))
    if not qualified_errors:
        raise SystemExit("qualified record without review provenance unexpectedly passed")

    malformed_subject_digest = deepcopy(valid)
    malformed_subject_digest["subjects"][0]["digest"] = "sha256:abc"
    if not list(validator.iter_errors(malformed_subject_digest)):
        raise SystemExit("malformed subject digest unexpectedly passed")

    malformed_timestamp = deepcopy(valid)
    malformed_timestamp["assessment"]["started_at"] = "not-a-date-time"
    if not list(validator.iter_errors(malformed_timestamp)):
        raise SystemExit("malformed date-time unexpectedly passed format validation")

    unknown_root_field = deepcopy(valid)
    unknown_root_field["unexpected_untrusted_field"] = True
    if not list(validator.iter_errors(unknown_root_field)):
        raise SystemExit("unknown root field unexpectedly passed strict schema validation")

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
        if not list(validator.iter_errors(oversized)):
            raise SystemExit(f"oversized {label} array unexpectedly passed")

    print(
        "BDFS security-assessment draft schema: valid fixture accepted; "
        "negative, unreviewed-qualified, malformed-date, and unknown-field fixtures rejected."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
