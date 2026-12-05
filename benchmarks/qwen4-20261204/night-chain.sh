#!/usr/bin/env bash
# Probelauf, bei Erfolg echter Lauf (ohne Claude-Zwischenprüfung)
cd "$(dirname "$0")"
if SMOKE=1 TUNE=0 LOG=orchestrator-smoke.log ./run.sh; then
  mkdir -p smoke-run && mv qwen4-q4km orchestrator-smoke.log smoke-run/ 2>/dev/null
  ./run.sh
else
  echo "Probelauf fehlgeschlagen" > SMOKE-FEHLER.txt
fi
