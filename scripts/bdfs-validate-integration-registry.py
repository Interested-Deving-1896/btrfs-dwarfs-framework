#!/usr/bin/env python3
"""Validate the BDFS-owned integration registry without network access or writes."""
from __future__ import annotations
import argparse, json, subprocess, sys
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker
ROOT=Path(__file__).resolve().parents[1]
DEFAULT_REGISTRY=ROOT/"integrations/registry/integrations.json"
DEFAULT_SCHEMA=ROOT/"integrations/registry/integration-manifest.schema.json"
def validate_document(document_path: Path, schema_path: Path) -> list[str]:
    try:
        document=json.loads(document_path.read_text(encoding="utf-8"))
        schema=json.loads(schema_path.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as exc:
        return [f"cannot read registry/schema JSON: {exc}"]
    try:
        Draft202012Validator.check_schema(schema)
    except Exception as exc:
        return [f"invalid JSON Schema: {exc}"]
    failures=[]
    validator=Draft202012Validator(schema,format_checker=FormatChecker())
    for error in sorted(validator.iter_errors(document),key=lambda item:list(map(str,item.absolute_path))):
        where="/".join(str(part) for part in error.absolute_path) or "<root>"
        failures.append(f"{where}: {error.message}")
    if failures: return failures
    inventory=document["inventory_source"]
    seen_ids=set(); seen_paths=set()
    for index,item in enumerate(document["integrations"]):
        prefix=f"integrations[{index}]"
        if item["source_id"] in seen_ids: failures.append(f"{prefix}: duplicate source_id {item['source_id']!r}")
        seen_ids.add(item["source_id"])
        if item["submodule_path"] in seen_paths: failures.append(f"{prefix}: duplicate submodule_path {item['submodule_path']!r}")
        seen_paths.add(item["submodule_path"])
        if item["pinned_revision"]!=item["evidence"]["gitlink_sha"]: failures.append(f"{prefix}: pinned_revision differs from gitlink_sha")
        if item["evidence"]["inventory_commit"]!=inventory["commit"]: failures.append(f"{prefix}: evidence commit differs from inventory_source.commit")
        if item["lifecycle"] in {"validated","accepted"}:
            if not item["adapter_path"] or not item["license_spdx"]: failures.append(f"{prefix}: validated/accepted requires adapter_path and license_spdx")
            if not item["supported_platforms"] or not item["supported_architectures"]: failures.append(f"{prefix}: validated/accepted requires platform and architecture evidence")
        adapter=item["adapter_path"]
        if adapter is not None and (adapter.startswith("/") or ".." in Path(adapter).parts or "\\" in adapter):
            failures.append(f"{prefix}: adapter_path must be repository-relative and traversal-free")
    return failures
def verify_gitlinks(document: dict, repo_root: Path, ref: str="HEAD") -> list[str]:
    result=subprocess.run(["git","-C",str(repo_root),"ls-tree","-r",ref],capture_output=True,text=True,check=False)
    if result.returncode:
        return [f"git ls-tree failed for {ref}: {result.stderr.strip()}"]
    actual={}
    for line in result.stdout.splitlines():
        try: metadata,path=line.split("\t",1)
        except ValueError: continue
        fields=metadata.split()
        if len(fields)==3 and fields[0]=="160000" and path.startswith("integrations/"):
            actual[path]=fields[2]
    expected={item["submodule_path"]:item["pinned_revision"] for item in document["integrations"]}
    failures=[]
    for path,sha in sorted(expected.items()):
        if actual.get(path)!=sha: failures.append(f"{path}: registry pin {sha} does not match checked-out gitlink {actual.get(path,'<missing>')}")
    for path in sorted(set(actual)-set(expected)):
        failures.append(f"{path}: gitlink is missing from the integration registry")
    return failures
def main(argv=None) -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("registry",nargs="?",type=Path,default=DEFAULT_REGISTRY)
    parser.add_argument("--schema",type=Path,default=DEFAULT_SCHEMA)
    parser.add_argument("--verify-gitlinks",action="store_true",help="compare every integrations/ gitlink to the checked-out Git tree")
    parser.add_argument("--repo-root",type=Path,default=ROOT)
    parser.add_argument("--git-ref",default="HEAD")
    args=parser.parse_args(argv)
    failures=validate_document(args.registry,args.schema)
    if not failures and args.verify_gitlinks:
        try: document=json.loads(args.registry.read_text(encoding="utf-8"))
        except (OSError,json.JSONDecodeError) as exc: failures=[f"cannot read registry for gitlink verification: {exc}"]
        else: failures.extend(verify_gitlinks(document,args.repo_root,args.git_ref))
    if failures:
        for failure in failures: print(f"[bdfs-integration-registry][error] {failure}",file=sys.stderr)
        return 1
    document=json.loads(args.registry.read_text(encoding="utf-8"))
    print(f"BDFS integration registry valid ({len(document['integrations'])} entry/entries); read-only")
    return 0
if __name__=="__main__": raise SystemExit(main())
