#!/usr/bin/env bash
# Nachtlauf 29./30.11. (v3: erst Probe, dann GPU freiräumen, dann llama-server): Modelle über llama-server (:8095) im selben Coding-Harness
# wie Flint/Quality (11 Aufgaben x 3, 64K, strenger Voter, isoliertes Qwen-Serve :4171).
# Ollama bleibt unverändert; ~/.qwen/settings.json bleibt unverändert (check-user).
#   ./run_llamacpp_night.sh <name> <gguf> <ctx> <reasoning> [extra llama-server args...]
set -euo pipefail
REPO='/home/mike/Projects/Linux Lokales KI'
BASE="$REPO/benchmarks/inkling-20261129"
LLAMA=/srv/ai/apps/llama.cpp-b12847/llama-b12847
HELPER="$REPO/benchmarks/night_scoped_shell.py"
PY="$REPO/benchmarks/realistic_80k_coding.py"
NAME=$1 MODEL=$2 CTX=$3 REASONING=$4; shift 4
mkdir -p "$BASE/$NAME"
exec >>"$BASE/orchestrator.log" 2>&1
echo "=== $NAME START $(date -Iseconds) model=$MODEL ctx=$CTX reasoning=$REASONING extra=$* ==="

# Ollama-Modelle entladen, damit llama-server den ganzen Grafikspeicher bekommt
ollama ps | awk 'NR>1 && $1 {print $1}' | xargs -r -n1 ollama stop || true

cat >"$BASE/$NAME/providers.json" <<EOF
[
  {
    "id": "bench-llama",
    "name": "Bench llama-server $NAME",
    "envKey": "OLLAMA_API_KEY",
    "baseUrl": "http://127.0.0.1:11438/v1",
    "generationConfig": {
      "timeout": 900000,
      "maxRetries": 1,
      "contextWindowSize": $CTX,
      "extra_body": {
        "reasoning_effort": "$REASONING",
        "chat_template_kwargs": {"reasoning_effort": "$REASONING"}
      }
    }
  }
]
EOF

export CBD_SERVE='http://127.0.0.1:4171'
export CBD_FAMILY=quality
export CBD_EXTRA_PROVIDERS="$BASE/$NAME/providers.json"
export CBD_OUT="$BASE/$NAME"
export R80_CTX=$CTX R80_MODEL=bench-llama R80_REASONING=$REASONING R80_SKIP_WARMUP=1
export CBD_TURN_TIMEOUT=${CBD_TURN_TIMEOUT:-900}
[[ -n "${R80_TASKS_DIR:-}" ]] && export R80_TASKS_DIR
export R80_RUN_ROOT="/srv/ai/workspaces/llamacpp-night-20261129/$NAME"

python3 "$HELPER" check-user
python3 "$HELPER" stop >/dev/null 2>&1 || true
probe_ok=0
for i in 1 2 3; do
  if python3 "$HELPER" probe; then probe_ok=1; break; fi
  echo "probe retry $i"; sleep 15
done
[[ "$probe_ok" -eq 1 ]] || { echo "PROBES FAILED for $NAME"; exit 2; }
# Probe lädt local-fast in Ollama -> wieder entladen
ollama ps | awk 'NR>1 && $1 {print $1}' | xargs -r -n1 ollama stop || true
# GPU muss wirklich frei sein, bevor llama-server startet (sonst OOM bei 128K)
ollama ps | awk 'NR>1 && $1 {print $1}' | xargs -r -n1 ollama stop || true
for i in $(seq 1 60); do
  used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)
  [[ "$used" -lt 2500 ]] && break; sleep 2
done
nvidia-smi --query-gpu=memory.used --format=csv,noheader | sed "s/^/[vram vor Start] /"
LD_LIBRARY_PATH="$LLAMA" "$LLAMA/llama-server" -m "$MODEL" -ngl 99 -fa on -c "$CTX" -np 1 \
  --jinja --host 127.0.0.1 --port 8095 --alias bench-llama --metrics "$@" \
  >"$BASE/$NAME/llama-server.log" 2>&1 &
SERVER_PID=$!
python3 -I "$REPO/benchmarks/tool_adapter_proxy.py" "$BASE/$NAME/adapter.jsonl" 11438 http://127.0.0.1:8095 \
  >>"$BASE/$NAME/adapter.log" 2>&1 &
ADAPTER_PID=$!
trap 'kill $ADAPTER_PID $SERVER_PID 2>/dev/null || true; python3 "$HELPER" stop >/dev/null 2>&1 || true' EXIT

for i in $(seq 1 120); do
  curl -sf http://127.0.0.1:8095/health >/dev/null && break
  kill -0 $SERVER_PID 2>/dev/null || { echo "llama-server gestorben"; tail -20 "$BASE/$NAME/llama-server.log"; exit 3; }
  sleep 2
done
nvidia-smi --query-gpu=memory.used --format=csv,noheader | sed "s/^/[vram nach Laden] /"

python3 "$PY" || echo "harness rc=$? for $NAME"
python3 "$HELPER" stop || true
python3 "$HELPER" check-user
echo "=== $NAME END $(date -Iseconds) ==="
