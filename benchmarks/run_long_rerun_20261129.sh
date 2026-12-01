#!/usr/bin/env bash
# Wiederholung langer Task für llama-server-Modelle mit Runner v3 (erst Probe, dann Server).
# Grund: v2 startete llama-server vor der Probe -> CUDA OOM bei 128K (siehe PROGRESS.md 23:45).
set -uo pipefail
B='/home/mike/Projects/Linux Lokales KI/benchmarks'
Q="$B/inkling-20261129/queue.log"
step() { echo "$(date -Iseconds) $*" >>"$Q"; }
until grep -q "QUEUE FERTIG" "$Q" 2>/dev/null; do sleep 30; done
export R80_TASKS_DIR=/srv/ai/bench-hidden/long_tasks CBD_TURN_TIMEOUT=2400
step "R1 Langer Task Inkling 128K (KV q8_0, Runner v3)"
"$B/run_llamacpp_night3.sh" long-inkling-v3 /srv/ai/models/gguf/inkling-2-mini/Inkling-2-Mini-GSQ-RCO-IQ3_S.gguf 131072 medium -ctk q8_0 -ctv q8_0; step "rc=$?"
step "R2 Langer Task Bonsai 128K (KV q8_0, Runner v3)"
"$B/run_llamacpp_night3.sh" long-bonsai-v3 /srv/ai/models/gguf/bonsai-2.5-27b/Ternary-Bonsai-2.5-27B-Q2_0.gguf 131072 medium -ctk q8_0 -ctv q8_0 --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0; step "rc=$?"
step "RERUN FERTIG"
