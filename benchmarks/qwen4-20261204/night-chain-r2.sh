#!/usr/bin/env bash
# Lauf 2: Probelauf mit Qwen Code 0.29.4, Download abwarten, dann alle Modelle
cd "$(dirname "$0")"
SMOKE=1 TUNE=0 PHASES=coding LOG=orchestrator-smoke-r2b.log ./run.sh
ok=$(python3 -c "
import json,glob
fs=glob.glob('qwen4-smoke-r2/coding/*-a1.json')
bad=[f for f in fs if any(x['name'].startswith('ToolCall') for x in json.load(open(f)).get('tools') or [])]
print(1 if fs and not bad else 0)")
mkdir -p smoke-run; mv qwen4-smoke-r2 smoke-run/qwen4-smoke-r2-q0294; mv orchestrator-smoke-r2b.log smoke-run/
if [[ "$ok" != 1 ]]; then echo "Probelauf 0.29.4 fehlgeschlagen" > SMOKE-FEHLER-r2.txt; exit 1; fi
G=/srv/ai/models/gguf/qwen4-35b-a3b/ud-iq3xxs
until (cd $G && sha256sum -c --quiet SHA256SUMS 2>/dev/null); do sleep 60; done
LOG=orchestrator-r2.log TUNE=0 ./run.sh
