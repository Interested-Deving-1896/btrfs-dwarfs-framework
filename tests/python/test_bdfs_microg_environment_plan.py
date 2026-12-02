"""Tests for read-only MicroG environment/userspace discovery."""
import importlib.util, tempfile, unittest
from pathlib import Path
SCRIPT=Path(__file__).resolve().parents[2]/"scripts"/"bdfs-microg-environment-plan.py"
SPEC=importlib.util.spec_from_file_location("bdfs_microg_environment_plan",SCRIPT)
MODULE=importlib.util.module_from_spec(SPEC); assert SPEC and SPEC.loader; SPEC.loader.exec_module(MODULE)

def binding():
 return {"schema_version":"1.0","target_id":"lineage-arm64-example","namespace_id":"microg-lineage-arm64-example",
 "environment":{"id":"android-rom-build","directory":"environments/android/lineageos","engine_id":"bdfs-environment-engine"},
 "userspace":{"id":"lineage-system-userspace","directory":"userspaces/android/lineageos/arm64-v8a","engine_id":"bdfs-userspace-engine"},
 "discovery_policy":{"mode":"read-only","recursive":False,"follow_symlinks":False,"mutations_allowed":False}}

class MicroGEnvironmentPlanTests(unittest.TestCase):
 def test_declares_owning_engines_and_is_non_mutating(self):
  plan=MODULE.make_plan(binding()); self.assertEqual(plan["bindings"]["environment"]["engine_id"],"bdfs-environment-engine"); self.assertEqual(plan["bindings"]["userspace"]["engine_id"],"bdfs-userspace-engine"); self.assertFalse(plan["mutations_performed"]); self.assertFalse(plan["executable"])
 def test_inspects_only_top_level_entries(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)
   for path in ("environments/android/lineageos","userspaces/android/lineageos/arm64-v8a"): (root/path).mkdir(parents=True)
   (root/"environments/android/lineageos/README").write_text("fixture")
   plan=MODULE.make_plan(binding(),root)
  self.assertEqual(plan["discovery"]["environment"]["entries"],[{"name":"README","kind":"file"}])
 def test_rejects_parent_traversal(self):
  with self.assertRaises(ValueError): MODULE.safe_relative("../../etc","userspace.directory")
 def test_rejects_symlink_escape(self):
  with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside:
   root=Path(tmp); (root/"environments").mkdir(); (root/"userspaces").symlink_to(outside,target_is_directory=True)
   data=binding(); data["environment"]["directory"]="environments"; data["userspace"]["directory"]="userspaces"
   with self.assertRaises(ValueError): MODULE.make_plan(data,root)
if __name__=="__main__": unittest.main()
