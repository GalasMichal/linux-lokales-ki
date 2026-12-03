#!/usr/bin/env bash
# Nachttest 2./3.12.2026: drei Inkling-2-Mini-Quants mit den Live-Flags von local-coder (128K, KV q4_0, --fit on)
# gegen isoliertes Qwen 0.29.1 (live Binary, Test-HOME mit Auto-Memory aus, :4172, strenger Voter).
# Je Quant: Tempo-Test (speed.py), Coding 11x3 (64K wie inkling-20261129), langer Task colony_sim x3 (128K).
# local-coder.service, Live-Qwen und ~/.qwen/settings.json bleiben unverändert (check-user).
set -uo pipefail
REPO='/home/mike/Projects/Linux Lokales KI'
R="$REPO/benchmarks/inkling-quants-20261202"
# Probelauf: SMOKE=1 (nur ein Quant, je Phase eine Aufgabe, Ausgabe nach smoke/)
SMOKE=${SMOKE:-0}
# Zweiter Durchlauf: PHASES="app" APP_DIR=app-lenient APP_RUNS=3 BENCH_VOTER=lenient
PHASES=${PHASES:-coding long app} APP_DIR=${APP_DIR:-app} APP_RUNS=${APP_RUNS:-2} LOG=${LOG:-orchestrator.log}
HELPER="$REPO/benchmarks/qwen-0.29.1-20261130/scoped_0291.py"
PY="$REPO/benchmarks/realistic_80k_coding.py"
M=/srv/ai/models/gguf/inkling-2-mini
QUANTS=(
  "mungert-iq3s $M/Inkling-2-Mini-iq3_s.gguf"
  "jakemannix-ff1024-q3k $M/Inkling-2-Mini-FF1024-ZS-imatrix-Q3_K.gguf"
  "gsq-rco-iq3s $M/Inkling-2-Mini-GSQ-RCO-IQ3_S.gguf"
)
if [[ "$SMOKE" == 1 ]]; then
  QUANTS=("smoke $M/Inkling-2-Mini-FF1024-ZS-imatrix-Q3_K.gguf")
  SMOKE_ENV=(R80_RUNS=1 R80_TASK=business_days)
  SMOKE_APP=(R80_RUNS=1 R80_TASK=kanban_app)
else
  SMOKE_ENV=() SMOKE_APP=()
fi
exec >>"$R/$LOG" 2>&1
log() { echo "$(date -Iseconds) $*"; }

providers() {  # <datei> <ctx>
  cat >"$1" <<EOF
[
  {
    "id": "bench-llama",
    "name": "Inkling-Quant-Test",
    "envKey": "OLLAMA_API_KEY",
    "baseUrl": "http://127.0.0.1:11439/v1",
    "generationConfig": {
      "timeout": 900000,
      "maxRetries": 1,
      "contextWindowSize": $2,
      "extra_body": {"reasoning_effort": "medium", "chat_template_kwargs": {"reasoning_effort": "medium"}}
    }
  }
]
EOF
}

comfy_state() {  # "<laufend+wartend> <anzahl history>"
  local q h
  q=$(curl -sf --max-time 5 127.0.0.1:8188/queue | python3 -c 'import json,sys; q=json.load(sys.stdin); print(len(q["queue_running"])+len(q["queue_pending"]))' 2>/dev/null || echo x)
  h=$(curl -sf --max-time 5 127.0.0.1:8188/history | python3 -c 'import json,sys; print(len(json.load(sys.stdin)))' 2>/dev/null || echo x)
  echo "$q $h"
}

wait_gpu() {  # nie parallel zu Bildjobs; ein untätiges ComfyUI wird beendet (wie beim Moduswechsel im KI-Arbeitsplatz)
  local idle=0 last="" now
  while systemctl --user is-active -q comfyui.service; do
    now=$(comfy_state)
    if [[ "$now" == 0\ * && "$now" == "$last" ]]; then idle=$((idle + 1)); else idle=0; fi
    last=$now
    if [[ $idle -ge 3 ]]; then
      log "ComfyUI seit 3 min untätig ($now), stoppe comfyui.service"
      systemctl --user stop comfyui.service
      break
    fi
    log "ComfyUI aktiv ($now), warte"; sleep 60
  done
  ollama ps | awk 'NR>1 && $1 {print $1}' | xargs -r -n1 ollama stop || true
  systemctl --user stop local-coder-server.service 2>/dev/null || true
  sleep 5
  nvidia-smi --query-gpu=memory.used --format=csv,noheader | sed "s/^/[vram belegt vor Start] /"
}

stop_all() {
  systemctl --user stop inkling-guard inkling-adapter-11439 inkling-test-8096 2>/dev/null || true
  python3 "$HELPER" stop >/dev/null 2>&1 || true  # stoppt das Serve aus dem aktuellen CBD_OUT
}
trap stop_all EXIT

log "=== START ==="
/srv/ai/apps/qwen-code/bin/qwen --version
export CBD_SCOPED_PORT=4172 CBD_SERVE='http://127.0.0.1:4172' CBD_FAMILY=quality
export R80_MODEL=bench-llama R80_REASONING=medium R80_SKIP_WARMUP=1
export CBD_OUT="$R"
stop_all
wait_gpu
probe_ok=0
for i in 1 2 3; do
  if env -u BENCH_VOTER python3 "$HELPER" probe; then probe_ok=1; break; fi
  log "probe retry $i"; sleep 15
done
[[ "$probe_ok" -eq 1 ]] || { log "PROBES FAILED"; exit 2; }
python3 "$HELPER" stop >/dev/null 2>&1 || true

for entry in "${QUANTS[@]}"; do
  read -r NAME MODEL <<<"$entry"
  D="$R/$NAME"; mkdir -p "$D/coding" "$D/long"
  log "=== $NAME ($MODEL) ==="
  wait_gpu
  out=$("$R/start_server.sh" "$NAME" "$MODEL"); rc=$?
  log "start_server: $out rc=$rc"
  [[ $rc -eq 0 ]] || { log "$NAME übersprungen"; continue; }
  nvidia-smi --query-gpu=memory.used --format=csv,noheader | sed "s/^/[vram nach Laden] /"
  grep -E "offloaded|CUDA0 model buffer|CPU_Mapped model buffer|fit" "$D/llama-server.log" | tail -8

  python3 "$R/speed.py" "$D/speed.json" || log "speed rc=$?"

  if [[ " $PHASES " == *" coding "* ]]; then
  log "$NAME Coding 11x3 64K"
  providers "$D/coding/providers.json" 65536
  export CBD_OUT="$D/coding" CBD_EXTRA_PROVIDERS="$D/coding/providers.json"
  python3 "$HELPER" start
  env "${SMOKE_ENV[@]}" R80_CTX=65536 CBD_TURN_TIMEOUT=900 \
    R80_RUN_ROOT="/srv/ai/workspaces/inkling-quants-20261202/$NAME/coding" python3 "$PY" || log "coding rc=$?"
  python3 "$HELPER" stop || log "check-user nach coding fehlgeschlagen"
  fi

  if [[ "$SMOKE" != 1 && " $PHASES " == *" long "* ]]; then
  log "$NAME langer Task 128K x3"
  providers "$D/long/providers.json" 131072
  export CBD_OUT="$D/long" CBD_EXTRA_PROVIDERS="$D/long/providers.json"
  python3 "$HELPER" start
  R80_CTX=131072 CBD_TURN_TIMEOUT=2400 R80_TASKS_DIR=/srv/ai/bench-hidden/long_tasks \
    R80_RUN_ROOT="/srv/ai/workspaces/inkling-quants-20261202/$NAME/long" python3 "$PY" || log "long rc=$?"
  python3 "$HELPER" stop || log "check-user nach long fehlgeschlagen"
  fi

  if [[ " $PHASES " == *" app "* ]]; then
  log "$NAME App-Aufgaben (Kanban-App, Präsentation) 128K x$APP_RUNS voter=${BENCH_VOTER:-strict}"
  mkdir -p "$D/$APP_DIR"
  providers "$D/$APP_DIR/providers.json" 131072
  export CBD_OUT="$D/$APP_DIR" CBD_EXTRA_PROVIDERS="$D/$APP_DIR/providers.json"
  python3 "$HELPER" start
  env R80_RUNS=$APP_RUNS "${SMOKE_APP[@]}" R80_CTX=131072 CBD_TURN_TIMEOUT=2400 R80_PYTEST_TIMEOUT=180 R80_TASKS_DIR=/srv/ai/bench-hidden/app_tasks \
    R80_RUN_ROOT="/srv/ai/workspaces/inkling-quants-20261202/$NAME/$APP_DIR" python3 "$PY" || log "app rc=$?"
  python3 "$HELPER" stop || log "check-user nach app fehlgeschlagen"
  fi

  [[ -s "$D/guard.log" ]] && log "ACHTUNG $NAME: Wächter hat wegen ComfyUI gestoppt, Ergebnisse unvollständig"
  systemctl --user stop inkling-guard inkling-adapter-11439 inkling-test-8096 2>/dev/null || true
  log "=== $NAME ENDE ==="
done

CBD_OUT="$R" python3 "$HELPER" check-user
log "=== ENDE ==="
