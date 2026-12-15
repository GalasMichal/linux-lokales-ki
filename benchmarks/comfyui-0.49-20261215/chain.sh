#!/usr/bin/env bash
# Regressionstest: 0.46 (heute) -> Umschalten auf 0.49 -> gleicher Test. Bei Fehlern in 0.49 automatisch zurück.
set -uo pipefail
cd "$(dirname "$0")"; R="/home/mike/Projects/Linux Lokales KI"
log(){ echo "$(date -Iseconds) $*" | tee -a chain.log; }
log "baseline 0.46"; python3 smoke.py baseline-0.46 >> chain.log 2>&1; log "baseline rc=$?"
log "apply 0.49"; bash "$R/scripts/apply-comfyui-0.49.0.sh" >> chain.log 2>&1 || { log "apply fehlgeschlagen"; exit 1; }
sleep 10; log "after 0.49"; python3 smoke.py after-0.49 >> chain.log 2>&1; log "after rc=$?"
if ! python3 -c "import json,sys;d=json.load(open('after-0.49/smoke.json'));sys.exit(0 if all(v.get('ok') for v in d.values() if isinstance(v,dict) and 'ok' in v) else 1)"; then
  log "0.49 FEHLER -> rollback"; bash "$R/scripts/rollback-comfyui-0.49.0.sh" >> chain.log 2>&1
fi
log ENDE
