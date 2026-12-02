#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Read-only MicroG binding and top-level directory discovery for BDFS."""
from __future__ import annotations
import argparse, json, re, sys
from pathlib import Path
from typing import Any

RELATIVE = re.compile(r"^[A-Za-z0-9._/-]+$")

def safe_relative(value: Any, field: str) -> Path:
    if not isinstance(value, str) or not value or value.startswith("/") or not RELATIVE.fullmatch(value):
        raise ValueError(f"{field} must be a safe relative directory")
    parts = Path(value).parts
    if any(part in {".", ".."} for part in parts):
        raise ValueError(f"{field} must not contain dot or parent traversal")
    return Path(value)

def load_binding(path: Path) -> dict[str, Any]:
    try: data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc: raise ValueError(f"cannot read binding: {exc}") from exc
    if not isinstance(data, dict) or data.get("schema_version") != "1.0": raise ValueError("binding must be a schema_version 1.0 JSON object")
    if set(data) != {"schema_version","target_id","namespace_id","environment","userspace","discovery_policy"}: raise ValueError("binding contains missing or unexpected top-level keys")
    if not isinstance(data["target_id"], str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,63}", data["target_id"]): raise ValueError("invalid target_id")
    if data["namespace_id"] != "microg-" + data["target_id"]: raise ValueError("namespace_id must match target_id")
    for role in ("environment","userspace"):
        item=data[role]
        if not isinstance(item,dict) or set(item)!={"id","directory","engine_id"}: raise ValueError(f"{role} must declare exactly id, directory, and engine_id")
        if not isinstance(item["id"],str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]{1,63}",item["id"]): raise ValueError(f"invalid {role}.id")
        if not isinstance(item["engine_id"],str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]{1,95}",item["engine_id"]): raise ValueError(f"invalid {role}.engine_id")
        item["directory"]=str(safe_relative(item["directory"],role+".directory"))
    expected={"mode":"read-only","recursive":False,"follow_symlinks":False,"mutations_allowed":False}
    if data["discovery_policy"]!=expected: raise ValueError("discovery_policy must be read-only, non-recursive, no-follow, and mutation-disabled")
    if data["environment"]["directory"]==data["userspace"]["directory"]: raise ValueError("environment and userspace directories must be distinct")
    return data

def inspect_directory(root: Path, relative: str) -> dict[str, Any]:
    root=root.resolve(strict=True)
    if not root.is_dir(): raise ValueError("inspection root must be a directory")
    candidate=(root/safe_relative(relative,"directory")).resolve(strict=True)
    if not candidate.is_relative_to(root): raise ValueError(f"directory escapes inspection root: {relative}")
    if not candidate.is_dir(): raise ValueError(f"declared path is not a directory: {relative}")
    entries=[]
    for child in sorted(candidate.iterdir(),key=lambda p:p.name):
        if child.is_symlink(): kind="symlink-not-followed"
        elif child.is_dir(): kind="directory"
        elif child.is_file(): kind="file"
        else: kind="other"
        entries.append({"name":child.name,"kind":kind})
    return {"path":relative,"exists":True,"entries":entries}

def make_plan(binding: dict[str,Any], root: Path|None=None) -> dict[str,Any]:
    discoveries={}
    if root is not None:
        for role in ("environment","userspace"): discoveries[role]=inspect_directory(root,binding[role]["directory"])
    return {"schema_version":"1.0","target_id":binding["target_id"],"namespace_id":binding["namespace_id"],
      "bindings":{role:{"id":binding[role]["id"],"directory":binding[role]["directory"],"engine_id":binding[role]["engine_id"],"owner":"declared-bdfs-engine"} for role in ("environment","userspace")},
      "discovery":discoveries,"engine_interaction":"declaration-and-read-only-discovery-only","plan_only":True,"executable":False,"execution_performed":False,"mutations_performed":False}

def main(argv: list[str]|None=None)->int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binding",required=True,type=Path); parser.add_argument("--root",type=Path,help="trusted root containing declared paths"); parser.add_argument("--output",type=Path)
    args=parser.parse_args(argv)
    try:
        result=json.dumps(make_plan(load_binding(args.binding),args.root),indent=2,sort_keys=True)+"\n"
        if args.output: args.output.parent.mkdir(parents=True,exist_ok=True); args.output.write_text(result,encoding="utf-8")
        else: sys.stdout.write(result)
    except (OSError,ValueError) as exc: print(f"bdfs-microg-environment-plan: {exc}",file=sys.stderr); return 1
    return 0
if __name__=="__main__": raise SystemExit(main())
