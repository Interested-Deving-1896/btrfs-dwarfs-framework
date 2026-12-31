import copy, json, unittest
from pathlib import Path
from scripts.arpe_incus_vm_qualification import validate_contract

FIXTURE=Path(__file__).resolve().parents[1]/"fixtures"/"arpe-incus-vm-qualification-v1.json"

class IncusVmQualificationTests(unittest.TestCase):
    def setUp(self): self.contract=json.loads(FIXTURE.read_text(encoding="utf-8"))
    def test_valid_contract_is_accepted_without_authorizing_execution(self):
        self.assertEqual(validate_contract(self.contract),[])
        self.assertIs(self.contract["execution_authorized"],False)
    def test_container_executor_is_rejected(self):
        value=copy.deepcopy(self.contract); value["executor"]="incus-container"
        self.assertTrue(any("incus-vm" in x for x in validate_contract(value)))
    def test_mutable_image_identity_is_rejected(self):
        value=copy.deepcopy(self.contract); value["image"]["fingerprint"]="latest"
        self.assertTrue(any("image.fingerprint" in x for x in validate_contract(value)))
    def test_root_guest_is_rejected(self):
        value=copy.deepcopy(self.contract); value["guest"]["uid"]=0
        self.assertTrue(any("root execution" in x for x in validate_contract(value)))
    def test_network_and_secrets_are_rejected(self):
        for field,setting in (("network","bridge"),("secrets","mounted")):
            value=copy.deepcopy(self.contract); value["isolation"][field]=setting
            self.assertTrue(validate_contract(value),field)
    def test_privilege_nesting_and_host_devices_are_rejected(self):
        for field,setting in (("privileged",True),("nesting",True),("host_devices",["/dev"])):
            value=copy.deepcopy(self.contract); value["isolation"][field]=setting
            self.assertTrue(validate_contract(value),field)
    def test_source_is_read_only_and_output_is_the_only_writable_mount(self):
        value=copy.deepcopy(self.contract); value["mounts"][0]["read_only"]=False
        self.assertTrue(any("source must be mounted read-only" in x for x in validate_contract(value)))
        value=copy.deepcopy(self.contract); value["mounts"][1]["guest_path"]="/workspace/source"
        self.assertTrue(validate_contract(value))
    def test_cleanup_attestation_is_mandatory(self):
        value=copy.deepcopy(self.contract); value["lifecycle"]["cleanup_attestation"]=False
        self.assertTrue(any("cleanup attestation" in x for x in validate_contract(value)))
    def test_resource_limits_are_bounded(self):
        value=copy.deepcopy(self.contract); value["resource_limits"]["timeout_seconds"]=0
        self.assertTrue(any("timeout_seconds" in x for x in validate_contract(value)))
    def test_job_inputs_are_digest_bound(self):
        for field in ("source_manifest_sha256","toolchain_sha256"):
            value=copy.deepcopy(self.contract); value["job_binding"][field]="mutable"
            self.assertTrue(validate_contract(value),field)
    def test_contract_cannot_authorize_execution(self):
        value=copy.deepcopy(self.contract); value["execution_authorized"]=True
        self.assertTrue(any("must not authorize execution" in x for x in validate_contract(value)))

if __name__=="__main__": unittest.main()
