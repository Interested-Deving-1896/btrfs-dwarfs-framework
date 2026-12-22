import unittest

from integrations.vault.validate_manifest import VaultDescriptorError, validate_local_descriptor


def sample(**changes):
    value = {
        "schema_version": "1.0",
        "vault_id": "local-zero-vault",
        "kind": "encrypted_file",
        "format_id": "zerovault-format-unqualified",
        "storage_class": "local_file",
        "source_sha": None,
        "enabled": False,
    }
    value.update(changes)
    return value


class BDFSVaultDescriptorTests(unittest.TestCase):
    def test_valid_metadata_descriptor(self):
        self.assertEqual(validate_local_descriptor(sample())["kind"], "encrypted_file")

    def test_sensitive_fields_rejected(self):
        with self.assertRaises(VaultDescriptorError):
            validate_local_descriptor(sample(private_key="not-a-real-key"))

    def test_enabled_provider_rejected(self):
        with self.assertRaises(VaultDescriptorError):
            validate_local_descriptor(sample(enabled=True))

    def test_bad_source_sha_rejected(self):
        with self.assertRaises(VaultDescriptorError):
            validate_local_descriptor(sample(source_sha="invalid"))

    def test_unknown_kind_rejected(self):
        with self.assertRaises(VaultDescriptorError):
            validate_local_descriptor(sample(kind="generic_vault"))

    def test_unknown_fields_are_rejected(self):
        with self.assertRaises(VaultDescriptorError):
            validate_local_descriptor(sample(unexpected="value"))

    def test_wrong_types_and_unhashable_kind_fail_closed(self):
        for change in ({"kind": []}, {"vault_id": 123}, {"source_sha": []}):
            with self.subTest(change=change), self.assertRaises(VaultDescriptorError):
                validate_local_descriptor(sample(**change))

    def test_empty_or_oversized_identifiers_are_rejected(self):
        for change in ({"vault_id": "x"}, {"format_id": ""}, {"storage_class": "s" * 101}):
            with self.subTest(change=change), self.assertRaises(VaultDescriptorError):
                validate_local_descriptor(sample(**change))


if __name__ == "__main__":
    unittest.main()
