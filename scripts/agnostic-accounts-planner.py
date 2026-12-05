#!/usr/bin/env python3
"""Read-only offline planner for the BDFS Agnostic Accounts Management Engine."""
import argparse, json, re, sys
from pathlib import Path
ID = re.compile(r"^[a-z0-9][a-z0-9._-]{1,63}$")
KINDS = {"local-system","kde-frontend","nextcloud-frontend","cloud-service","data-center-service"}
CAPS = {"account-discovery","account-linking","profile-read","profile-write","oauth-browser-flow","session-reference","file-access","calendar-access","contacts-access","remote-web-ui","local-ui"}
SECRET_KEYS = {"password","passwd","token","access_token","refresh_token","oauth_token","client_secret","private_key","cookie","authorization","mfa_secret"}
class PlanError(ValueError): pass
def reject_secrets(value, path="$"):
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = key.lower().replace("-", "_")
            if normalized in SECRET_KEYS or any(x in normalized for x in ("access_token","refresh_token","client_secret")):
                raise PlanError(f"secret-bearing field forbidden at {path}.{key}")
            reject_secrets(child, f"{path}.{key}")
    elif isinstance(value, list):
        for i, child in enumerate(value): reject_secrets(child, f"{path}[{i}]")
def require_id(value, label):
    if not isinstance(value, str) or not ID.fullmatch(value): raise PlanError(f"{label} must be a bounded lowercase identifier")
def build_plan(doc):
    if not isinstance(doc, dict) or doc.get("schema_version") != 1: raise PlanError("schema_version must equal 1")
    reject_secrets(doc)
    providers, links, frontends = doc.get("providers"), doc.get("links", []), doc.get("frontends", [])
    if not isinstance(providers,list) or len(providers)>128: raise PlanError("providers must contain at most 128 entries")
    if not isinstance(links,list) or len(links)>512: raise PlanError("links must contain at most 512 entries")
    if not isinstance(frontends,list) or len(frontends)>64: raise PlanError("frontends must contain at most 64 entries")
    by_id={}
    for p in providers:
        if not isinstance(p,dict) or p.get("schema_version")!=1: raise PlanError("invalid provider record")
        pid=p.get("provider_id"); require_id(pid,"provider_id")
        if pid in by_id: raise PlanError(f"duplicate provider_id: {pid}")
        if p.get("provider_kind") not in KINDS: raise PlanError(f"unsupported provider_kind: {pid}")
        if p.get("trust_state") not in {"unverified","reviewed","qualified","blocked"}: raise PlanError(f"invalid trust_state: {pid}")
        caps=p.get("capabilities")
        if not isinstance(caps,list) or len(caps)>32 or any(not isinstance(c,str) for c in caps): raise PlanError(f"invalid capabilities: {pid}")
        if len(set(caps))!=len(caps) or not set(caps)<=CAPS: raise PlanError(f"invalid capabilities: {pid}")
        by_id[pid]=p
    frontend_ids=set()
    for f in frontends:
        if not isinstance(f,dict): raise PlanError("invalid frontend record")
        fid=f.get("frontend_id"); require_id(fid,"frontend_id")
        if fid in frontend_ids: raise PlanError(f"duplicate frontend_id: {fid}")
        refs=f.get("provider_ids",[])
        if not isinstance(refs,list) or any(not isinstance(r,str) for r in refs) or not set(refs)<=set(by_id): raise PlanError(f"unknown provider in frontend: {fid}")
        frontend_ids.add(fid)
    seen=set(); result=[]
    for link in links:
        if not isinstance(link,dict) or link.get("schema_version")!=1: raise PlanError("invalid account link")
        lid=link.get("link_id"); require_id(lid,"link_id")
        if lid in seen: raise PlanError(f"duplicate link_id: {lid}")
        seen.add(lid); pid=link.get("provider_id")
        if not isinstance(pid,str) or pid not in by_id: raise PlanError(f"unknown provider for link: {lid}")
        ref=link.get("account_ref")
        if not isinstance(ref,str) or not 1<=len(ref)<=256: raise PlanError(f"invalid account_ref: {lid}")
        if link.get("state") not in {"discovered","linked","suspended","revocation-pending","unlinked"}: raise PlanError(f"invalid link state: {lid}")
        fids=link.get("frontend_ids",[])
        if not isinstance(fids,list) or any(not isinstance(f,str) for f in fids) or not set(fids)<=frontend_ids: raise PlanError(f"unknown frontend for link: {lid}")
        trust=by_id[pid]["trust_state"]
        result.append({"link_id":lid,"provider_id":pid,"state":link["state"],"provider_trust":trust,"disposition":"deny" if trust=="blocked" else "inspect-only"})
    return {"schema_version":1,"engine":"bdfs-agnostic-accounts-management","mode":"read-only-plan","provider_count":len(by_id),"link_count":len(result),"frontend_count":len(frontend_ids),"links":result,"side_effects":False,"credentials_accessed":False,"network_accessed":False}
def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument("input",type=Path); args=parser.parse_args()
    try: result=build_plan(json.loads(args.input.read_text(encoding="utf-8")))
    except (OSError,json.JSONDecodeError,PlanError) as exc:
        print(json.dumps({"ok":False,"error":str(exc)},sort_keys=True),file=sys.stderr); return 2
    print(json.dumps({"ok":True,"plan":result},indent=2,sort_keys=True)); return 0
if __name__=="__main__": raise SystemExit(main())
