#!/usr/bin/env bash
# Langer Task (colony_sim) mit Ollama-Modellen, gleiche Bedingungen wie run_flint_realistic.sh
# (isoliertes Serve :4171, strenger Voter, Tool-Adapter :11437 für Flint).
#   ./run_long_ollama.sh <name> <model-id> <ctx> <reasoning>
set -euo pipefail
REPO='/home/mike/Projects/Linux Lokales KI'
BASE="$REPO/benchmarks/inkling-20261129"
HELPER="$REPO/benchmarks/night_scoped_shell.py"
PY="$REPO/benchmarks/realistic_80k_coding.py"
NAME=$1 MODEL=$2 CTX=$3 REASONING=$4
mkdir -p "$BASE/$NAME"
exec >>"$BASE/orchestrator.log" 2>&1
echo "=== $NAME START $(date -Iseconds) model=$MODEL ctx=$CTX reasoning=$REASONING ==="

python3 -I "$REPO/benchmarks/tool_adapter_proxy.py" "$BASE/$NAME/adapter.jsonl" >>"$BASE/$NAME/adapter.log" 2>&1 &
ADAPTER_PID=$!
trap 'kill $ADAPTER_PID 2>/dev/null || true; python3 "$HELPER" stop >/dev/null 2>&1 || true' EXIT
sleep 1

export CBD_SERVE='http://127.0.0.1:4171'
export CBD_FAMILY=quality
export CBD_EXTRA_PROVIDERS="$REPO/benchmarks/flint-realistic-20261108/providers.json"
export CBD_OUT="$BASE/$NAME"
export CBD_TURN_TIMEOUT=2400
export R80_CTX=$CTX R80_MODEL=$MODEL R80_REASONING=$REASONING
export R80_TASKS_DIR=/srv/ai/bench-hidden/long_tasks
export R80_RUN_ROOT="/srv/ai/workspaces/llamacpp-night-20261129/$NAME"

python3 "$HELPER" check-user
python3 "$HELPER" stop >/dev/null 2>&1 || true
probe_ok=0
for i in 1 2 3; do
  if python3 "$HELPER" probe; then probe_ok=1; break; fi
  echo "probe retry $i"; sleep 15
done
[[ "$probe_ok" -eq 1 ]] || { echo "PROBES FAILED for $NAME"; exit 2; }
python3 "$PY" || echo "harness rc=$? for $NAME"
python3 "$HELPER" stop || true
python3 "$HELPER" check-user
echo "=== $NAME END $(date -Iseconds) ==="
