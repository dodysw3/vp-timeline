#!/usr/bin/env python3
"""Backfill Indonesian translations (id.reasoning + id.drivers) for existing timeline entries."""
import json, re, subprocess, base64
d=json.load(open("data.json"))
todo=[(i,e) for i,e in enumerate(d) if not e.get("id")]
if not todo:
    print("nothing to backfill"); raise SystemExit
payload="\n".join(f"#{i}: reasoning={e.get('reasoning','')} | drivers={json.dumps(e.get('drivers') or [],ensure_ascii=False)}" for i,e in todo)
prompt=("Translate each timeline entry's reasoning and drivers into natural Bahasa Indonesia. "
        "Keep numbers/percentages. Reply ONLY JSON mapping index->{reasoning,drivers}:\n"+payload)
r=subprocess.run(["pi","-p","--no-tools","--no-session","--mode","text",prompt],capture_output=True,text=True,timeout=240)
m=re.search(r"\{.*\}",r.stdout,re.S)
if not m: print("no JSON",r.stdout[:200]); raise SystemExit
j=json.loads(m.group(0))
for i,e in todo:
    v=j.get(str(i)) or {}
    e["id"]={"reasoning":v.get("reasoning",e.get("reasoning","")),"drivers":v.get("drivers",e.get("drivers") or [])}
json.dump(d,open("data.json","w"),ensure_ascii=False,indent=2)
sha=subprocess.run(["gh","api","repos/dodysw3/vp-timeline/contents/data.json","--jq",".sha"],capture_output=True,text=True).stdout.strip()
b64=base64.b64encode(open("data.json","rb").read()).decode()
subprocess.run(["gh","api","-X","PUT","repos/dodysw3/vp-timeline/contents/data.json","-f","message=backfill id","-f",f"content={b64}","-f",f"sha={sha}"],capture_output=True,text=True)
print("backfilled",len(todo))
