import importlib.util, json, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("planner",ROOT/"scripts/agnostic-accounts-planner.py")
mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
class Tests(unittest.TestCase):
 def data(self): return json.loads((ROOT/"examples/agnostic-accounts/providers.json").read_text())
 def test_deterministic_read_only(self):
  d=self.data(); a=mod.build_plan(d); self.assertEqual(a,mod.build_plan(d)); self.assertFalse(a["side_effects"]); self.assertFalse(a["credentials_accessed"]); self.assertFalse(a["network_accessed"])
 def test_unknown_provider(self):
  d=self.data(); d["links"][0]["provider_id"]="missing"
  with self.assertRaises(mod.PlanError): mod.build_plan(d)
 def test_blocked_provider_denied(self):
  d=self.data(); d["providers"][0]["trust_state"]="blocked"; self.assertEqual(mod.build_plan(d)["links"][0]["disposition"],"deny")
 def test_duplicate_provider(self):
  d=self.data(); d["providers"].append(d["providers"][0])
  with self.assertRaises(mod.PlanError): mod.build_plan(d)
 def test_secret_rejected(self):
  d=self.data(); d["links"][0]["access_token"]="do-not-store"
  with self.assertRaises(mod.PlanError): mod.build_plan(d)
 def test_unknown_frontend(self):
  d=self.data(); d["links"][0]["frontend_ids"]=["missing"]
  with self.assertRaises(mod.PlanError): mod.build_plan(d)
 def test_unhashable_capability_rejected_cleanly(self):
  d=self.data(); d["providers"][0]["capabilities"]=[[]]
  with self.assertRaises(mod.PlanError): mod.build_plan(d)
 def test_unhashable_frontend_provider_reference_rejected(self):
  d=self.data(); d["frontends"][0]["provider_ids"]=[[]]
  with self.assertRaises(mod.PlanError): mod.build_plan(d)
 def test_unhashable_link_frontend_reference_rejected(self):
  d=self.data(); d["links"][0]["frontend_ids"]=[[]]
  with self.assertRaises(mod.PlanError): mod.build_plan(d)
if __name__=="__main__": unittest.main()
