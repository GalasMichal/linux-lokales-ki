#!/usr/bin/env bash
# Tempo/VRAM: local-coder (Inkling GSQ-RCO IQ3_S, 128K, --fit on -fitt 768) auf b13146 (live) gegen b13304,
# jeweils KV q4_0 (live) und q8_0. Abwechselnd je 2 Runden. local-coder-server.service bleibt unverändert.
set -uo pipefail
MODEL=/srv/ai/models/gguf/inkling-2-mini/Inkling-2-Mini-GSQ-RCO-IQ3_S.gguf
B146=/srv/ai/apps/llama.cpp-b13146/llama-b13146
B304=/srv/ai/apps/llama.cpp-b13304/llama-b13304
R="$(cd "$(dirname "$0")" && pwd)"
SPEED="$R/../inkling-quants-20261202/speed.py"
systemctl --user is-active -q comfyui.service && { echo "comfyui aktiv, Abbruch"; exit 2; }
systemctl --user stop local-coder-server.service 2>/dev/null || true

run() {  # <label> <ordner> <kv> <runde>
  local L=$2 out="$R/$1-r$4"
  systemd-run --user --unit=llamacpp-cmp-8096 --collect -E LD_LIBRARY_PATH=$L \
    -p StandardOutput=append:"$out.log" -p StandardError=append:"$out.log" \
    $L/llama-server -m "$MODEL" --fit on -fitt 768 -fa on -c 131072 -ctk $3 -ctv $3 \
    -np 1 --jinja --host 127.0.0.1 --port 8096
  for i in $(seq 120); do curl -sf 127.0.0.1:8096/health >/dev/null && break; sleep 2; done
  nvidia-smi --query-gpu=memory.used --format=csv,noheader | sed "s/^/$1-r$4 vram: /"
  grep -E "offloaded|layers to GPU|fit" "$out.log" | tail -2 | sed "s/^/$1-r$4 /"
  python3 "$SPEED" "$out.json" || echo "speed rc=$?"
  systemctl --user stop llamacpp-cmp-8096; sleep 5
}
for r in 1 2; do
  run b13146-q4 "$B146" q4_0 $r; run b13304-q4 "$B304" q4_0 $r
  run b13304-q8 "$B304" q8_0 $r; run b13146-q8 "$B146" q8_0 $r
done
