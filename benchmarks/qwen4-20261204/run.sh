#!/usr/bin/env bash
# Nachttest 4.12.2026: Qwen4-35B-A3B Q4_K_M (b12974, Reasoning high) gegen Inkling-2-Mini
# GSQ-RCO IQ3_S (Live-Build b12957, Reasoning medium). Flags wie local-coder (128K, KV q4_0, --fit on),
# isoliertes Qwen 0.29.1 (:4172). App-Phase standardmäßig lenient: Inkling bricht nach abgelehntem Befehl ab.
# Je Modell: Tempo (speed.py), Coding 11x3 (64K), langer Task (128K), App x3, GDScript direkt gegen :8096.
# local-coder.service, Live-Qwen und ~/.qwen/settings.json bleiben unverändert (check-user).
set -uo pipefail
R=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
REPO=$(cd "$R/../.." && pwd)
# Probelauf: SMOKE=1 (nur Qwen4, business_days + kanban_app; gdscript entfällt)
SMOKE=${SMOKE:-0}
# App-Phase: BENCH_VOTER standardmäßig lenient. Gesetztes BENCH_VOTER gilt für alle Phasen.
PHASES=${PHASES:-coding long app gdscript} APP_DIR=${APP_DIR:-app} APP_RUNS=${APP_RUNS:-3} LOG=${LOG:-orchestrator.log}
HELPER="$REPO/benchmarks/qwen-0.29.1-20261130/scoped_0291.py"
PY="$REPO/benchmarks/realistic_80k_coding.py"
# name gguf llama-dir [extra llama-server-flags…]
# Lauf 1 (4./5.12.): qwen4-q4km (Standardflags) und inkling-gsq-b12957, tools.eager noch leer.
# Lauf 2 (5.12.): tools.eager gesetzt, Qwen4 mit --load-mode none (Prompt doppelt so schnell), dazu UD-IQ3_XXS.
SAMPLING="--temp 1.0 --top-p 0.95 --top-k 20 --min-p 0"
MODELS=(
  "qwen4-iq3xxs-r2 /srv/ai/models/gguf/qwen4-35b-a3b/ud-iq3xxs/Qwen4-35B-A3B-UD-IQ3_XXS-00001-of-00002.gguf /srv/ai/apps/llama.cpp-b12974/llama-b12974 --load-mode none $SAMPLING"
  "inkling-gsq-r2 /srv/ai/models/gguf/inkling-2-mini/Inkling-2-Mini-GSQ-RCO-IQ3_S.gguf /srv/ai/apps/llama.cpp-b12957/llama-b12957"
  "qwen4-q4km-r2 /srv/ai/models/gguf/qwen4-35b-a3b/Qwen4-35B-A3B-Q4_K_M.gguf /srv/ai/apps/llama.cpp-b12974/llama-b12974 --load-mode none $SAMPLING"
)
if [[ "$SMOKE" == 1 ]]; then
  MODELS=("qwen4-smoke-r2 /srv/ai/models/gguf/qwen4-35b-a3b/Qwen4-35B-A3B-Q4_K_M.gguf /srv/ai/apps/llama.cpp-b12974/llama-b12974 --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0")
  SMOKE_ENV=(R80_RUNS=1 R80_TASK=business_days)
  SMOKE_APP=(R80_RUNS=1 R80_TASK=kanban_app)
else
  SMOKE_ENV=() SMOKE_APP=()
fi
exec >>"$R/$LOG" 2>&1
log() { echo "$(date -Iseconds) $*"; }

providers() {  # <datei> <ctx>  — nutzt EFFORT des aktuellen Modells
  cat >"$1" <<EOF
[
  {
    "id": "bench-llama",
    "name": "Qwen4-Nachttest",
    "envKey": "OLLAMA_API_KEY",
    "baseUrl": "http://127.0.0.1:11439/v1",
    "generationConfig": {
      "timeout": 900000,
      "maxRetries": 1,
      "contextWindowSize": $2,
      "extra_body": {"reasoning_effort": "$EFFORT", "chat_template_kwargs": {"reasoning_effort": "$EFFORT"}}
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
  # Ein laufender Android-Emulator gehört Mike: nur warten, nie beenden
  while pidof qemu-system-x86_64 qemu-system-x86_64-headless >/dev/null; do log "Emulator läuft, warte"; sleep 300; done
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
export R80_MODEL=bench-llama R80_SKIP_WARMUP=1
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

# Tempo-Varianten für Qwen4 (tune.sh), schnellste nach Ausgabe bei 28K wird für alle Phasen übernommen
if [[ "${TUNE:-1}" == 1 && "${MODELS[0]}" == qwen4-* ]]; then
  log "Qwen4 Tempo-Varianten"
  wait_gpu
  "$R/tune.sh" || log "tune rc=$?"
  best=$(python3 - "$R/tune" <<'PY'
import json, sys
from pathlib import Path
res = {p.stem: json.loads(p.read_text()) for p in Path(sys.argv[1]).glob("*.json")}
if res:
    print(max(res, key=lambda k: (res[k]["long_28k"]["gen_tps"], res[k]["long_28k"]["prompt_tps"])))
PY
)
  flags=$(grep -oP "^  \"$best\|\K[^\"]*" "$R/tune.sh" | sed "s#\$G#/srv/ai/models/gguf/qwen4-35b-a3b#g")
  log "Qwen4 beste Variante: ${best:-keine} ($flags)"
  [[ -n "$best" ]] && MODELS[0]="${MODELS[0]} $flags"
fi

for entry in "${MODELS[@]}"; do
  read -r -a PARTS <<<"$entry"
  NAME=${PARTS[0]} MODEL=${PARTS[1]} LLAMA_DIR=${PARTS[2]}
  EXTRA=("${PARTS[@]:3}")
  # Qwen4: high (off/low/high/xhigh). Inkling versteht das nicht, bleibt medium.
  if [[ "$NAME" == qwen4-* ]]; then EFFORT=high; else EFFORT=medium; fi
  export R80_REASONING=$EFFORT
  D="$R/$NAME"; mkdir -p "$D/coding" "$D/long"
  log "=== $NAME ($MODEL) effort=$EFFORT llama=$LLAMA_DIR ==="
  wait_gpu
  out=$("$R/start_server.sh" "$NAME" "$MODEL" "$LLAMA_DIR" "${EXTRA[@]}")
  rc=$?
  log "start_server: $out rc=$rc"
  [[ $rc -eq 0 ]] || { log "$NAME übersprungen"; continue; }
  nvidia-smi --query-gpu=memory.used --format=csv,noheader | sed "s/^/[vram nach Laden] /"
  grep -E "offloaded|CUDA0 model buffer|CPU_Mapped model buffer|fit" "$D/llama-server.log" | tail -8

  python3 "$R/../inkling-quants-20261202/speed.py" "$D/speed.json" || log "speed rc=$?"

  if [[ " $PHASES " == *" coding "* ]]; then
  log "$NAME Coding 11x3 64K"
  providers "$D/coding/providers.json" 65536
  export CBD_OUT="$D/coding" CBD_EXTRA_PROVIDERS="$D/coding/providers.json"
  python3 "$HELPER" start
  env "${SMOKE_ENV[@]}" R80_CTX=65536 CBD_TURN_TIMEOUT=900 \
    R80_RUN_ROOT="/srv/ai/workspaces/qwen4-20261204/$NAME/coding" python3 "$PY" || log "coding rc=$?"
  python3 "$HELPER" stop || log "check-user nach coding fehlgeschlagen"
  fi

  if [[ "$SMOKE" != 1 && " $PHASES " == *" long "* ]]; then
  log "$NAME langer Task 128K x3"
  providers "$D/long/providers.json" 131072
  export CBD_OUT="$D/long" CBD_EXTRA_PROVIDERS="$D/long/providers.json"
  python3 "$HELPER" start
  R80_CTX=131072 CBD_TURN_TIMEOUT=2400 R80_TASKS_DIR=/srv/ai/bench-hidden/long_tasks \
    R80_RUN_ROOT="/srv/ai/workspaces/qwen4-20261204/$NAME/long" python3 "$PY" || log "long rc=$?"
  python3 "$HELPER" stop || log "check-user nach long fehlgeschlagen"
  fi

  if [[ " $PHASES " == *" app "* ]]; then
  log "$NAME App-Aufgaben (Kanban-App, Präsentation) 128K x$APP_RUNS voter=${BENCH_VOTER:-lenient}"
  mkdir -p "$D/$APP_DIR"
  providers "$D/$APP_DIR/providers.json" 131072
  export CBD_OUT="$D/$APP_DIR" CBD_EXTRA_PROVIDERS="$D/$APP_DIR/providers.json"
  python3 "$HELPER" start
  # Voter gilt im Benchmark-Prozess (night_scoped_shell beim Import). Nur diese Phase lenient,
  # außer BENCH_VOTER steht schon in der Umgebung — dann gilt der Wert für alle Phasen.
  env BENCH_VOTER="${BENCH_VOTER:-lenient}" R80_RUNS=$APP_RUNS "${SMOKE_APP[@]}" R80_CTX=131072 CBD_TURN_TIMEOUT=2400 R80_PYTEST_TIMEOUT=180 R80_TASKS_DIR=/srv/ai/bench-hidden/app_tasks \
    R80_RUN_ROOT="/srv/ai/workspaces/qwen4-20261204/$NAME/$APP_DIR" python3 "$PY" || log "app rc=$?"
  python3 "$HELPER" stop || log "check-user nach app fehlgeschlagen"
  fi

  # gdscript_check.py: kein Aufgaben-Filter, Reasoning über GDS_REASONING. SMOKE kann das nicht auf 1 Aufgabe begrenzen.
  if [[ " $PHASES " == *" gdscript "* ]]; then
    if [[ "$SMOKE" == 1 ]]; then
      log "$NAME gdscript übersprungen (SMOKE: keine Einzelaufgabe möglich)"
    else
      log "$NAME GDScript direkt gegen llama-server :8096 (reasoning $EFFORT)"
      GDS_REASONING=$EFFORT python3 "$REPO/benchmarks/gdscript_check.py" llama "$NAME" "$D/gdscript.jsonl" http://127.0.0.1:8096 || log "gdscript rc=$?"
    fi
  fi

  [[ -s "$D/guard.log" ]] && log "ACHTUNG $NAME: Wächter hat wegen ComfyUI gestoppt, Ergebnisse unvollständig"
  systemctl --user stop inkling-guard inkling-adapter-11439 inkling-test-8096 2>/dev/null || true
  log "=== $NAME ENDE ==="
done

CBD_OUT="$R" python3 "$HELPER" check-user
log "=== ENDE ==="
