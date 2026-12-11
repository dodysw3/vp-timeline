#!/usr/bin/env python3
"""Maintain a SINGLE cumulative post-mortem analysis (postmortem.json), updated in place.
Does NOT append timeline entries. Keeps the final scores out of it."""
import json, re, subprocess, datetime, zoneinfo, base64
import score_update as su

def push(path, msg):
    sha=subprocess.run(["gh","api",f"repos/dodysw3/vp-timeline/contents/{path}","--jq",".sha"],capture_output=True,text=True).stdout.strip()
    b64=base64.b64encode(open(path,"rb").read()).decode()
    if sha:
        subprocess.run(["gh","api","-X","PUT",f"repos/dodysw3/vp-timeline/contents/{path}","-f",f"message={msg}","-f",f"content={b64}","-f",f"sha={sha}"],capture_output=True,text=True)

def main():
    try: prior=json.load(open("postmortem.json"))
    except Exception: prior={"updated":"","accountability":"","lessons":[]}
    d=json.load(open("data.json"))
    src=su.collect()
    news="\n".join(f"[{k}] "+" | ".join(v[:6]) for k,v in src.items()) or "(no sources)"
    prior_txt="\n".join(prior.get("lessons") or []) or "(none yet)"
    prompt=(
      "POST-MORTEM (single cumulative analysis, update in place). Our live model predicted Sugiono "
      "(peaked ~85-89%) but MPR elected Andi Amran Sulaiman by musyawarah mufakat ~15:00 WIB 11 Dec 2026 "
      "(Sugiono deferred in the closed joint session; plenary ratified unanimously).\n\n"
      "LATEST NEWS:\n"+news+"\n\nCURRENT ANALYSIS:\n"+prior_txt+"\n\n"
      "Revise and deepen the SAME analysis: own the mistake plainly, keep the full cumulative bullet list "
      "of causes, add anything new. MERGE near-duplicates into one sharper bullet; never repeat a point "
      "already listed. No hedging.\n"
      "Reply with ONLY JSON:\n"
      '{"accountability":"<2-3 sentences owning the error>","lessons":["<cumulative bullet>",...],'
      '"new_insight":"<what this cycle adds>",'
      '"id":{"accountability":"<Indonesian>","lessons":["<Indonesian bullets>"]}}\n'
    )
    r=subprocess.run(["pi","-p","--no-tools","--no-session","--mode","text",prompt],capture_output=True,text=True,timeout=180)
    m=re.search(r"\{.*\}",r.stdout,re.S)
    if not m: print("pi no JSON:",r.stdout[:200]); return
    try:
        j=json.loads(m.group(0))
        lessons=[str(x) for x in (j.get("lessons") or [])][:12]
        acc=(j.get("accountability","")+" "+j.get("new_insight","")).strip()
    except Exception as e: print("parse fail:",e); return
    ts=datetime.datetime.now(zoneinfo.ZoneInfo("Asia/Jakarta")).isoformat(timespec="seconds")
    idb=j.get("id") or prior.get("id")
    json.dump({"updated":ts,"accountability":acc,"lessons":lessons,"id":idb},open("postmortem.json","w"),ensure_ascii=False,indent=2)
    push("postmortem.json",f"post-mortem single {ts}")
    print(f"post-mortem single updated: lessons={len(lessons)}")

if __name__=="__main__":
    main()
