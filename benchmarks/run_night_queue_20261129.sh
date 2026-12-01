#!/usr/bin/env bash
# Warteschlange Nacht 29./30.11. – startet, sobald der Inkling-Benchmark fertig ist.
set -uo pipefail
B='/home/mike/Projects/Linux Lokales KI/benchmarks'
IQ=/srv/ai/models/gguf/inkling-2-mini/Inkling-2-Mini-GSQ-RCO-IQ3_S.gguf
BQ=/srv/ai/models/gguf/bonsai-2.5-27b/Ternary-Bonsai-2.5-27B-Q2_0.gguf
BONSAI_SAMPLING=(--temp 1.0 --top-p 0.95 --top-k 20 --min-p 0)
Q="$B/inkling-20261129/queue.log"
step() { echo "$(date -Iseconds) $*" >>"$Q"; }

while pgrep -f "run_llamacpp_night.sh inkling-medium" >/dev/null; do sleep 20; done
step "Inkling-Benchmark fertig"

step "1 Bonsai 11x3 64K"
"$B/run_llamacpp_night2.sh" bonsai-medium "$BQ" 65536 medium "${BONSAI_SAMPLING[@]}"; step "rc=$?"

export R80_TASKS_DIR=/srv/ai/bench-hidden/long_tasks CBD_TURN_TIMEOUT=2400
step "2 Langer Task Inkling 128K (KV q8_0)"
"$B/run_llamacpp_night2.sh" long-inkling "$IQ" 131072 medium -ctk q8_0 -ctv q8_0; step "rc=$?"
step "3 Langer Task Bonsai 128K"
"$B/run_llamacpp_night2.sh" long-bonsai "$BQ" 131072 medium "${BONSAI_SAMPLING[@]}"; step "rc=$?"
unset R80_TASKS_DIR CBD_TURN_TIMEOUT

step "4 Langer Task Flint 64K"
"$B/run_long_ollama.sh" long-flint bench-flint-64k-think 65536 medium; step "rc=$?"
step "5 Langer Task Quality 64K"
"$B/run_long_ollama.sh" long-quality local-quality 65536 none; step "rc=$?"
step "QUEUE FERTIG"
