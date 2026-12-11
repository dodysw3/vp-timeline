#!/usr/bin/env python3
import json, sys, os
P = os.path.join(os.path.dirname(__file__), "data.json")
def load():
    with open(P) as f: return json.load(f)
def save(d):
    with open(P,"w") as f: json.dump(d,f,ensure_ascii=False,indent=2)
if __name__=="__main__":
    d=load()
    if sys.argv[1]=="--last":
        # replace last entry with JSON from stdin
        new=json.loads(sys.stdin.read())
        d[-1]=new
    else:
        new=json.loads(sys.stdin.read())
        d.append(new)
    save(d)
    print("ok", len(d), "entries; last:", d[-1].get("label"), d[-1].get("sug"), d[-1].get("amr"))
