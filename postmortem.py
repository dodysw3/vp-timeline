#!/usr/bin/env python3
"""Post-mortem mode: after the FINAL decision, collect news and ask the LLM why the
live prediction was wrong. Appends 'post-mortem' entries (lessons as drivers) + pushes."""
import json, re, subprocess, datetime, zoneinfo, sys, base64
import score_update as su

def main():
    d=json.load(open("data.json")); prev=d[-1]
    src=su.collect()
    news="\n".join(f"[{k}] "+" | ".join(v[:6]) for k,v in src.items()) or "(no sources)"
    hist="\n".join(f"- {e['t']} | Sug {e['sug']}% / Amr {e['amr']}% | {e.get('label','')}" for e in d[-10:])
    prior=[e for e in d if str(e.get('label','')).startswith('post-mortem')]
    prior_txt="\n".join(f"- {e['t']}: {'; '.join(e.get('drivers') or [])} | {e.get('reasoning','')}" for e in prior) or "(none yet)"
    try: wm=json.load(open("worldmodel.json"))
    except Exception: wm={"summary":"","world_model":"","lessons":[]}
    prompt=(
      "POST-MORTEM. Our live model predicted Sugiono as favourite (peaked ~85-89%) but the MPR "
      "elected Andi Amran Sulaiman by musyawarah mufakat at ~15:00 WIB 11 Dec 2026 (Sugiono deferred "
      "to Amran in the closed joint session; plenary ratified unanimously).\n\n"
      "LATEST NEWS:\n"+news+"\n\nTIMELINE (most recent last):\n"+hist+"\n\n"
      "This is CUMULATIVE: build on the prior post-mortems below, do not repeat them verbatim; add what "
      "is new and sharpen the accountability. Own the mistake plainly - no hedging.\n\n"
      "PRIOR POST-MORTEM:\n"+prior_txt+"\n\n"
      "Explain WHY the model was wrong: which signals were misweighted, what the consensus mechanism "
      "did that the seat-arithmetic missed, and what we failed to see.\n"
      "Reply with ONLY JSON, no markdown:\n"
      '{"accountability":"<2-3 sentences owning the error>","lessons":["<cumulative bullet>",...],'
      '"new_insight":"<what this cycle adds>",'
      '"world_model":"<updated single-paragraph model of how Indonesia decides a VP vacancy>"}\n'
      "lessons = the full cumulative bullet list of causes of the error. world_model refines the current model."
    )
    r=subprocess.run(["pi","-p","--no-tools","--no-session","--mode","text",prompt],capture_output=True,text=True,timeout=180)
    m=re.search(r"\{.*\}",r.stdout,re.S)
    if not m: print("pi no JSON:",r.stdout[:200]); sys.exit(1)
    try:
        j=json.loads(m.group(0)); lessons=[str(x) for x in (j.get("lessons") or [])][:10]
        reason=(j.get("accountability","")+" "+j.get("new_insight","")).strip()
        # post-mortem must NOT reopen the race: keep the final decision scores
        sug,amr=prev["sug"],prev["amr"]
    except Exception as e: print("parse fail:",e,m.group(0)[:200]); sys.exit(1)
    ts=datetime.datetime.now(zoneinfo.ZoneInfo("Asia/Jakarta")).isoformat(timespec="seconds")
    d.append({"t":ts,"sug":sug,"amr":amr,"label":f"post-mortem #{len(d)}","drivers":lessons,"reasoning":reason})
    json.dump(d,open("data.json","w"),ensure_ascii=False,indent=2)
    wm["updated"]=ts; wm["lessons"]=lessons; wm["world_model"]=j.get("world_model") or wm.get("world_model","")
    json.dump(wm,open("worldmodel.json","w"),ensure_ascii=False,indent=2)
    ws=subprocess.run(["gh","api","repos/dodysw3/vp-timeline/contents/worldmodel.json","--jq",".sha"],capture_output=True,text=True).stdout.strip()
    if ws: subprocess.run(["gh","api","-X","PUT","repos/dodysw3/vp-timeline/contents/worldmodel.json","-f",f"message=world-model {ts}","-f",f"content={base64.b64encode(open('worldmodel.json','rb').read()).decode()}","-f",f"sha={ws}"],capture_output=True,text=True)
    sha=subprocess.run(["gh","api","repos/dodysw3/vp-timeline/contents/data.json","--jq",".sha"],capture_output=True,text=True).stdout.strip()
    import base64; b64=base64.b64encode(open("data.json","rb").read()).decode()
    subprocess.run(["gh","api","-X","PUT","repos/dodysw3/vp-timeline/contents/data.json","-f",f"message=post-mortem {ts}","-f",f"content={b64}","-f",f"sha={sha}"],capture_output=True,text=True)
    print(f"post-mortem #{len(d)}: scores={sug}/{amr}; lessons={len(lessons)}")

if __name__=="__main__":
    main()
