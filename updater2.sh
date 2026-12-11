#!/bin/bash
# Post-mortem collector: runs until tonight 23:00 WIB, appending LLM post-mortem analyses.
cd /home/cangka/app/vp-timeline || exit 1
DEADLINE=$(date -d "2026-12-11 23:00 +0700" +%s)
i=0
while [ "$(date +%s)" -lt "$DEADLINE" ] && [ $i -lt 60 ]; do
  i=$((i+1))
  python3 postmortem.py
  echo "[$(date +%T)] post-mortem cycle $i"
  sleep 600
done
echo "post-mortem updater exited at $(date +%T)"
