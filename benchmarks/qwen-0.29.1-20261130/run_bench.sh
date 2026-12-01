#!/usr/bin/env bash
# Nachttest 30.11./1.12.2026: Coding-Harness (11 Aufgaben x 1) mit Inkling 2 Mini (local-coder-Modell, 64K wie im
# Vergleichslauf inkling-20261129) gegen isoliertes Qwen 0.29.1 (Test-Tree, :4172), Auto-Memory aus.
# Live-Qwen, qwen-code-web.service und ~/.qwen/settings.json bleiben unverändert (check-user).
# Inkling läuft als eigener llama-server :8096 + Adapter :11439 (local-coder.service bleibt unberührt),
# ein Wächter stoppt ihn, sobald ComfyUI startet.
set -euo pipefail
REPO='/home/mike/Projects/Linux Lokales KI'
R="$REPO/benchmarks/qwen-0.29.1-20261130"
BASE="$R/bench"
HELPER="$R/scoped_0291.py"
PY="$REPO/benchmarks/realistic_80k_coding.py"
START_INKLING="${START_INKLING:?Pfad zu start_inkling.sh}"
exec >>"$BASE/orchestrator.log" 2>&1
echo "=== START $(date -Iseconds) ==="
export QWEN_BIN=/srv/ai/apps/qwen-code-0.29.1-test/bin/qwen
export CBD_SCOPED_PORT=4172
export CBD_SERVE='http://127.0.0.1:4172'
export CBD_FAMILY=quality
export CBD_OUT="$BASE"
export CBD_EXTRA_PROVIDERS="$BASE/providers.json"
export R80_CTX=65536 R80_MODEL=bench-llama R80_REASONING=medium R80_SKIP_WARMUP=1 R80_RUNS=1
export CBD_TURN_TIMEOUT=900
export R80_RUN_ROOT="/srv/ai/workspaces/qwen-0291-bench"
"$QWEN_BIN" --version
python3 "$HELPER" check-user
python3 "$HELPER" stop >/dev/null 2>&1 || true
trap 'python3 "$HELPER" stop >/dev/null 2>&1 || true' EXIT
# Probes laden local-fast in Ollama -> vorher Inkling stoppen
systemctl --user stop inkling-guard inkling-test-8096 2>/dev/null || true
probe_ok=0
for i in 1 2 3; do
  if python3 "$HELPER" probe; then probe_ok=1; break; fi
  echo "probe retry $i"; sleep 15
done
[[ "$probe_ok" -eq 1 ]] || { echo "PROBES FAILED"; exit 2; }
ollama ps | awk 'NR>1 && $1 {print $1}' | xargs -r -n1 ollama stop || true
sleep 3
"$START_INKLING"
nvidia-smi --query-gpu=memory.used --format=csv,noheader | sed "s/^/[vram nach Laden] /"
python3 "$PY" || echo "harness rc=$?"
python3 "$HELPER" stop || true
python3 "$HELPER" check-user
echo "=== END $(date -Iseconds) ==="
