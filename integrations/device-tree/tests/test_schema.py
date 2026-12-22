"""Validate the published schema and example with JSON Schema 2020-12."""
import json
from pathlib import Path
import unittest
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]

class SchemaTests(unittest.TestCase):
    def test_schema_is_valid(self):
        schema = json.loads((ROOT / "device-tree.schema.json").read_text())
        Draft202012Validator.check_schema(schema)

    def test_examples(self):
        schema = json.loads((ROOT / "device-tree.schema.json").read_text())
        validator = Draft202012Validator(schema)
        examples = sorted((ROOT / "examples").glob("*.json"))
        self.assertTrue(examples)
        for path in examples:
            with self.subTest(example=path.name):
                validator.validate(json.loads(path.read_text()))

    def test_rejects_unknown_fields(self):
        schema = json.loads((ROOT / "device-tree.schema.json").read_text())
        example = json.loads((ROOT / "examples" / "raspberry-pi-4.json").read_text())
        example["spec"]["unexpected"] = True
        self.assertFalse(Draft202012Validator(schema).is_valid(example))

if __name__ == "__main__":
    unittest.main()
