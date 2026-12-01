#!/usr/bin/env bash
# Startet Inkling 64K (:8096) mit Wächter, der bei aktivem ComfyUI stoppt.
L=/srv/ai/apps/llama.cpp-b12847/llama-b12847; B="/home/mike/Projects/Linux Lokales KI/benchmarks/qwen-0.29.1-20261130/bench"
systemctl --user is-active -q comfyui.service && { echo "comfyui aktiv, kein Start"; exit 2; }
systemctl --user stop inkling-guard 2>/dev/null
systemctl --user is-active -q inkling-test-8096 || systemd-run --user --unit=inkling-test-8096 --collect -E LD_LIBRARY_PATH=$L -p StandardOutput=append:"$B/llama-server.log" -p StandardError=append:"$B/llama-server.log" $L/llama-server -m /srv/ai/models/gguf/inkling-2-mini/Inkling-2-Mini-GSQ-RCO-IQ3_S.gguf --alias bench-llama -ngl 99 -fa on -c 65536 -ctk q8_0 -ctv q8_0 -np 1 --jinja --host 127.0.0.1 --port 8096 --metrics
systemctl --user is-active -q inkling-adapter-11439 || systemd-run --user --unit=inkling-adapter-11439 --collect -E ADAPTER_DUMP="$B/last-request.json" -p StandardOutput=append:"$B/adapter.log" -p StandardError=append:"$B/adapter.log" /usr/bin/python3 -I "/home/mike/Projects/Linux Lokales KI/benchmarks/tool_adapter_proxy.py" "$B/adapter.jsonl" 11439 http://127.0.0.1:8096
systemd-run --user --unit=inkling-guard --collect /bin/bash -c 'while systemctl --user is-active -q inkling-test-8096; do if systemctl --user is-active -q comfyui.service; then echo "$(date) comfyui aktiv -> stoppe inkling-test" >> "'"$B"'/guard.log"; systemctl --user stop inkling-test-8096; fi; sleep 2; done'
for i in $(seq 90); do curl -sf 127.0.0.1:8096/health >/dev/null && { echo ready; exit 0; }; systemctl --user is-active -q inkling-test-8096 || { echo died; exit 3; }; sleep 2; done; exit 4
