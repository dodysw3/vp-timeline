#!/bin/bash
# Runs an LLM read-and-score cycle now, then every 10 min, until the MPR decision is FINAL.
cd /home/cangka/app/vp-timeline || exit 1
is_final(){ [ -f final.json ] && python3 -c "import json,sys;sys.exit(0 if json.load(open('final.json')).get('final') else 1)"; }
i=0
while [ $i -lt 300 ]; do
  i=$((i+1))
  python3 score_update.py
  echo "[$(date +%T)] cycle $i done; final=$(cat final.json 2>/dev/null)"
  if is_final; then echo "FINAL reached at cycle $i — stopping."; break; fi
  sleep 600
done
echo "updater exited"
