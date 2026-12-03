#!/usr/bin/env bash
# Startet ein Inkling-Quant mit den Live-Flags von local-coder (128K, KV q4_0, --fit) auf :8096,
# den Live-Tool-Adapter auf :11439 und einen Wächter, der bei aktivem ComfyUI stoppt.
#   ./start_server.sh <name> <gguf>
set -uo pipefail
NAME=$1 MODEL=$2
L=/srv/ai/apps/llama.cpp-b12847/llama-b12847
B="/home/mike/Projects/Linux Lokales KI/benchmarks/inkling-quants-20261202/$NAME"
mkdir -p "$B"
systemctl --user is-active -q comfyui.service && { echo "comfyui aktiv, kein Start"; exit 2; }
systemctl --user stop inkling-guard inkling-adapter-11439 inkling-test-8096 2>/dev/null
systemd-run --user --unit=inkling-test-8096 --collect -E LD_LIBRARY_PATH=$L \
  -p StandardOutput=append:"$B/llama-server.log" -p StandardError=append:"$B/llama-server.log" \
  $L/llama-server -m "$MODEL" --alias bench-llama --fit on -fitt 768 -fa on -c 131072 -ctk q4_0 -ctv q4_0 \
  -np 1 --jinja --host 127.0.0.1 --port 8096 --metrics
systemd-run --user --unit=inkling-adapter-11439 --collect -E PYTHONUNBUFFERED=1 -E ADAPTER_MAX_TOKENS_REQUIRED=4096 \
  -p StandardOutput=append:"$B/adapter.log" -p StandardError=append:"$B/adapter.log" \
  /usr/bin/python3 -I /srv/ai/apps/local-coder/tool_adapter_proxy.py "$B/adapter.jsonl" 11439 http://127.0.0.1:8096
systemd-run --user --unit=inkling-guard --collect /bin/bash -c 'while systemctl --user is-active -q inkling-test-8096; do if systemctl --user is-active -q comfyui.service; then echo "$(date -Iseconds) comfyui aktiv -> stoppe inkling-test" >> "'"$B"'/guard.log"; systemctl --user stop inkling-test-8096; fi; sleep 2; done'
for i in $(seq 120); do
  curl -sf 127.0.0.1:8096/health >/dev/null && { echo ready; exit 0; }
  systemctl --user is-active -q inkling-test-8096 || { echo died; tail -20 "$B/llama-server.log"; exit 3; }
  sleep 2
done
exit 4
