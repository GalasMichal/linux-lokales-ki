#!/usr/bin/env bash
# Nach Warteschlange + Wiederholung langer Task: GDScript-Check (alle 4 Modelle) + Kontext-Test Bonsai.
set -uo pipefail
B='/home/mike/Projects/Linux Lokales KI/benchmarks'
O="$B/inkling-20261129"
L=/srv/ai/apps/llama.cpp-b12847/llama-b12847
IQ=/srv/ai/models/gguf/inkling-2-mini/Inkling-2-Mini-GSQ-RCO-IQ3_S.gguf
BQ=/srv/ai/models/gguf/bonsai-2.5-27b/Ternary-Bonsai-2.5-27B-Q2_0.gguf
Q="$O/queue.log"
step() { echo "$(date -Iseconds) $*" >>"$Q"; }

until grep -q "RERUN FERTIG" "$Q" 2>/dev/null; do sleep 30; done

unload() { ollama ps | awk 'NR>1 && $1 {print $1}' | xargs -r -n1 ollama stop || true; }

serve() {  # serve <gguf> <ctx> [args...]
  local m=$1 c=$2; shift 2
  unload
  for i in $(seq 1 60); do [[ $(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1) -lt 2500 ]] && break; sleep 2; done
  LD_LIBRARY_PATH=$L "$L/llama-server" -m "$m" -ngl 99 -fa on -c "$c" -np 1 --jinja \
    --host 127.0.0.1 --port 8095 "$@" >"$O/after-server.log" 2>&1 &
  SP=$!
  for i in $(seq 1 120); do curl -sf http://127.0.0.1:8095/health >/dev/null && return 0; kill -0 $SP 2>/dev/null || return 1; sleep 2; done
  return 1
}

step "6 GDScript Inkling"
serve "$IQ" 32768 && python3 -I "$B/gdscript_check.py" llama inkling "$O/gdscript.jsonl" >>"$O/after.log" 2>&1
kill $SP 2>/dev/null; sleep 3
step "6 GDScript Bonsai"
serve "$BQ" 32768 --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0 && python3 -I "$B/gdscript_check.py" llama bonsai "$O/gdscript.jsonl" >>"$O/after.log" 2>&1
step "7 Kontext Bonsai 64K (Server läuft noch mit 32K -> neu starten)"
kill $SP 2>/dev/null; sleep 3
for spec in "65536 f16" "131072 f16" "196608 q8_0" "262144 q8_0"; do
  read -r c kv <<<"$spec"
  if serve "$BQ" "$c" -ctk "$kv" -ctv "$kv" --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0; then
    timeout 1800 python3 -I "$B/needle_context.py" llama "bonsai-kv$kv" "$c" "$O/needle.jsonl" >>"$O/after.log" 2>&1
  else
    echo "{\"model\": \"bonsai-kv$kv\", \"ctx\": $c, \"error\": \"server start failed (VRAM?)\"}" >>"$O/needle.jsonl"
  fi
  kill $SP 2>/dev/null; sleep 4
done
step "8 GDScript Flint + Quality"
python3 -I "$B/gdscript_check.py" ollama local-flint "$O/gdscript.jsonl" >>"$O/after.log" 2>&1
unload
python3 -I "$B/gdscript_check.py" ollama local-quality "$O/gdscript.jsonl" >>"$O/after.log" 2>&1
unload
step "AFTER FERTIG"
