#!/usr/bin/env python3
"""v5: each cycle DISCOVERS new sources (from Google News links + LLM suggestions), fetches
latest news from all sources, re-analyzes the prediction, appends + pushes, flags FINAL."""
import json, re, subprocess, html, datetime, zoneinfo, sys, os
from urllib.parse import urlparse
import model

REPO="dodysw3/vp-timeline"
JINA="https://r.jina.ai/"
SRCFILE="sources.json"
DEFAULT_SOURCES=[
 {"label":"gnews-main","kind":"gnews","url":"Indonesia+vice+president+MPR"},
 {"label":"gnews-sug","kind":"gnews","url":"Sugiono+vice+president"},
 {"label":"gnews-amran","kind":"gnews","url":"Amran+Sulaiman+vice+president"},
 {"label":"gnews-vote","kind":"gnews","url":"MPR+wapres+voting+mufakat"},
 {"label":"antara","kind":"rss","url":"https://www.antaranews.com/rss/terkini.xml"},
 {"label":"abc","kind":"rss","url":"https://www.abc.net.au/news/feed/51120/rss.xml"},
 {"label":"tempo","kind":"jina","url":"https://www.tempo.co/tag/vice-president"},
 {"label":"straits","kind":"jina","url":"https://www.straitstimes.com/asia/se-asia"},
]
ANGLES=["Indonesia+vice+president+decision","Prabowo+vice+president+choice","Gibran+replacement+MPR",
        "Sugiono+Amran+consensus","MPR+sidang+paripurna+wapres","Indonesia+new+vice+president+sworn"]

def curl(url,t=20):
    return subprocess.run(["curl","-s","--max-time",str(t),"-A","Mozilla/5.0 (X11; Linux x86_64) vp-bot",url],
                          capture_output=True,text=True).stdout

def gnews(q):
    out=curl("https://news.google.com/rss/search?q="+q+"&hl=en-US&gl=US&ceid=US:en")
    items=re.findall(r"<item>(.*?)</item>",out,re.S); res=[]; links=[]
    for it in items[:6]:
        t=re.search(r"<title>(.*?)</title>",it,re.S); d=re.search(r"<description>(.*?)</description>",it,re.S)
        l=re.search(r"<link>(.*?)</link>",it,re.S)
        txt=(t.group(1) if t else "")+" "+html.unescape(re.sub(r"<[^>]+>"," ",d.group(1) if d else ""))
        res.append(re.sub(r"\s+"," ",txt).strip())
        if l: links.append(html.unescape(l.group(1)).strip())
    return res,links

def rss(url,n=6):
    out=curl(url)
    items=re.findall(r"<item>(.*?)</item>",out,re.S) or re.findall(r"<entry>(.*?)</entry>",out,re.S)
    res=[]
    for it in items[:n]:
        t=re.search(r"<title[^>]*>(.*?)</title>",it,re.S); d=re.search(r"<description>(.*?)</description>",it,re.S) or re.search(r"<summary[^>]*>(.*?)</summary>",it,re.S)
        txt=(t.group(1) if t else "")+" "+html.unescape(re.sub(r"<[^>]+>"," ",d.group(1) if d else ""))
        res.append(re.sub(r"\s+"," ",txt).strip())
    return res

def jina(url,limit=1200):
    out=curl(JINA+url,t=25)
    m=re.search(r"Markdown Content:(.*)",out,re.S); body=(m.group(1) if m else out)[:limit]
    return [re.sub(r"\s+"," ",body).strip()] if body.strip() else []

def load_sources():
    if os.path.exists(SRCFILE): return json.load(open(SRCFILE))
    return list(DEFAULT_SOURCES)

def save_sources(s): json.dump(s,open(SRCFILE,"w"),indent=2)

def fetch_source(s):
    k=s["kind"]
    if k=="gnews": return gnews(s["url"])
    if k=="rss": return rss(s["url"]),[]
    if k=="jina": return jina(s["url"]),[]
    return [],[]

def collect():
    sources=load_sources()
    known={s["label"] for s in sources}|{urlparse(s["url"]).netloc for s in sources if s["kind"]!="gnews"}
    allnews={}; newlinks=[]
    for s in sources:
        try:
            texts,links=fetch_source(s)
            if texts: allnews[s["label"]]=texts[:6]
            newlinks+=links
        except Exception: pass
    for l in newlinks:
        dom=urlparse(l).netloc.replace("www.","")
        if not dom or dom in known or "google.com" in dom: continue
        known.add(dom)
        texts=jina(l,limit=900)
        if texts:
            allnews["new:"+dom]=texts
            sources.append({"label":"new:"+dom,"kind":"jina","url":l})
    ang=ANGLES[len(json.load(open("data.json")))%len(ANGLES)]
    t,l=gnews(ang)
    if t: allnews["gnews-angle"]=t[:6]
    save_sources(sources)
    return allnews

def main():
    d=json.load(open("data.json")); prev=d[-1]
    sources=load_sources()
    known={s["label"] for s in sources}|{urlparse(s["url"]).netloc for s in sources if s["kind"]!="gnews"}
    allnews={}; newlinks=[]
    for s in sources:
        try:
            texts,links=fetch_source(s)
            if texts: allnews[s["label"]]=texts[:6]
            newlinks+= links
        except Exception: pass
    # discover: unseen domains from gnews links
    for l in newlinks:
        dom=urlparse(l).netloc.replace("www.","")
        if not dom or dom in known or "google.com" in dom: continue
        known.add(dom)
        texts=jina(l,limit=900)
        if texts:
            allnews["new:"+dom]=texts
            sources.append({"label":"new:"+dom,"kind":"jina","url":l})
    # rotate an extra angle query for fresh news
    ang=ANGLES[len(d)%len(ANGLES)]
    t,l=gnews(ang)
    if t: allnews["gnews-angle"]=t[:6]
    news="\n".join(f"[{k}] "+" | ".join(v) for k,v in allnews.items()) or "(no sources)"
    hist="\n".join(f"- {e['t']} | Sug {e['sug']}% / Amr {e['amr']}% | {e.get('label','')} | {e.get('reasoning','')[:200]}" for e in d[-8:])
    prompt=(
      "You are an election forecaster for the Indonesian vice-presidency (MPR plenary, 11 Dec 2026).\n"
      "Candidates: Sugiono (Gerindra sec-gen, Prabowo protégé) vs Andi Amran Sulaiman (agriculture minister, non-party).\n\n"
      "SOURCES this cycle (labelled; 'new:' = freshly discovered outlets; reddit/x = sentiment if present):\n"+news+"\n\n"
      "HISTORICAL prediction timeline (most recent last):\n"+hist+"\n\n"
      "Weigh credible news as primary, social as sentiment. Score via the Consensus-Deference Game (CDG): "
      "P(c)=softmax(b1*faction_support + b2*patron_pref + b3*deference + b4*consensus); winner = Nash-bargaining "
      "consensus member; deference is a signalling move. CDG model prior = "+str(model.split(0.8,0.2,0.6,0.8,0.7,0.1))+".\n"
      "Produce UPDATED probability, FINAL flag, "
      "AND suggest up to 2 NEW source URLs (RSS or article page) not already listed.\n"
      "Reply with ONLY JSON, no markdown:\n"
      '{"sug":<int>,"amr":<int>,"final":<bool>,"winner":"Sugiono"|"Amran"|null,'
      '"new_sources":["url",...],'
      '"drivers":["<bullet: a concrete cause of the score change, e.g. a headline or signal>,...],'
      '"reasoning":"<2-4 sentences: which sources/signals move the score vs previous>",'
      '"id":{"reasoning":"<Indonesian translation of reasoning>","drivers":["<Indonesian bullets>"]}}\n'
      "sug+amr=100. drivers = bullet list of what moved the score (empty if unchanged)."
    )
    r=subprocess.run(["pi","-p","--no-tools","--no-session","--mode","text",prompt],capture_output=True,text=True,timeout=180)
    m=re.search(r"\{.*\}",r.stdout,re.S)
    if not m: print("pi no JSON:",r.stdout[:200]); sys.exit(1)
    try:
        j=json.loads(m.group(0)); sug=int(j["sug"]); amr=int(j["amr"]); reason=j["reasoning"]
        final=bool(j.get("final")); winner=j.get("winner"); ns=j.get("new_sources") or []
        drivers=[str(x) for x in (j.get("drivers") or [])][:6]
    except Exception as e: print("parse fail:",e,m.group(0)[:200]); sys.exit(1)
    if sug+amr!=100: amr=100-sug
    # add LLM-suggested sources
    for u in ns:
        if isinstance(u,str) and u.startswith("http") and u not in {s["url"] for s in sources} and len(sources)<20:
            sources.append({"label":"llm:"+urlparse(u).netloc,"kind":"jina","url":u})
    save_sources(sources)
    ts=datetime.datetime.now(zoneinfo.ZoneInfo("Asia/Jakarta")).isoformat(timespec="seconds")
    label="FINAL DECISION" if final else f"LLM multi-source score #{len(d)}"
    d.append({"t":ts,"sug":sug,"amr":amr,"label":label,"drivers":drivers,"reasoning":reason,"id":j.get("id")})
    json.dump(d,open("data.json","w"),ensure_ascii=False,indent=2)
    json.dump({"final":final,"winner":winner,"t":ts},open("final.json","w"))
    sha=subprocess.run(["gh","api",f"repos/{REPO}/contents/data.json","--jq",".sha"],capture_output=True,text=True).stdout.strip()
    import base64; b64=base64.b64encode(open("data.json","rb").read()).decode()
    subprocess.run(["gh","api","-X","PUT",f"repos/{REPO}/contents/data.json","-f",f"message={'FINAL' if final else 'llm score'} {ts}","-f",f"content={b64}","-f",f"sha={sha}"],capture_output=True,text=True)
    fsha=subprocess.run(["gh","api",f"repos/{REPO}/contents/final.json","--jq",".sha"],capture_output=True,text=True).stdout.strip()
    fb64=base64.b64encode(open("final.json","rb").read()).decode()
    if fsha: subprocess.run(["gh","api","-X","PUT",f"repos/{REPO}/contents/final.json","-f",f"message=final {ts}","-f",f"content={fb64}","-f",f"sha={fsha}"],capture_output=True,text=True)
    else: subprocess.run(["gh","api","-X","PUT",f"repos/{REPO}/contents/final.json","-f",f"message=final {ts}","-f",f"content={fb64}"],capture_output=True,text=True)
    print(f"{'FINAL '+str(winner) if final else 'score'}: prev={prev['sug']}/{prev['amr']} -> {sug}/{amr}; sources={len(sources)}; news={list(allnews)}; final={final}")

if __name__=="__main__":
    main()
