#!/usr/bin/env bash
# Tempo-Vergleich llama.cpp b12957 (live) gegen ein neueres Release mit den Fix #33256 (Compute-Buffer, Issue #32910).
# Gleiche Flags wie local-coder (128K, KV q4_0, --fit on -fitt 768), GSQ-RCO IQ3_S, abwechselnd je 2 Runden,
# damit beide Builds denselben Desktop-VRAM-Zustand sehen. local-coder.service bleibt unverändert.
#   ./compare.sh <neuer-build-ordner>
set -uo pipefail
NEW=$1
OLD=/srv/ai/apps/llama.cpp-b12957/llama-b12957
MODEL=/srv/ai/models/gguf/inkling-2-mini/Inkling-2-Mini-GSQ-RCO-IQ3_S.gguf
R="$(cd "$(dirname "$0")" && pwd)"
SPEED="$R/../inkling-quants-20261202/speed.py"
systemctl --user is-active -q comfyui.service && { echo "comfyui aktiv, Abbruch"; exit 2; }
systemctl --user stop local-coder-server.service 2>/dev/null || true

run() {  # <label> <ordner> <runde>
  local L=$2 out="$R/$1-r$3"
  systemd-run --user --unit=llamacpp-cmp-8096 --collect -E LD_LIBRARY_PATH=$L \
    -p StandardOutput=append:"$out.log" -p StandardError=append:"$out.log" \
    $L/llama-server -m "$MODEL" --fit on -fitt 768 -fa on -c 131072 -ctk q4_0 -ctv q4_0 \
    -np 1 --jinja --host 127.0.0.1 --port 8096
  for i in $(seq 120); do curl -sf 127.0.0.1:8096/health >/dev/null && break; sleep 2; done
  nvidia-smi --query-gpu=memory.used --format=csv,noheader | sed "s/^/$1-r$3 vram: /"
  python3 "$SPEED" "$out.json" || echo "speed rc=$?"
  systemctl --user stop llamacpp-cmp-8096; sleep 5
}
for r in 1 2; do run b12957 "$OLD" $r; run new "$NEW" $r; done
