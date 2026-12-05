#!/usr/bin/env bash
# Tempo-Varianten für Qwen4-35B-A3B Q4_K_M auf der RTX 5080 (128K, KV q4_0, --fit on). Ergebnis: tune/<variante>.json
# Bricht ab, sobald ComfyUI oder ein Emulator läuft.
set -uo pipefail
R=$(cd "$(dirname "$0")" && pwd)
G=/srv/ai/models/gguf/qwen4-35b-a3b
SAMP="--temp 1.0 --top-p 0.95 --top-k 20 --min-p 0"
VARIANTS=(
  "default|"
  "loadnone|--load-mode none"
  "lazyoff|--load-mode none --lazy-mode off"
  "mtp|--spec-type draft-mtp --spec-draft-n-max 3 -md $G/mtp-Qwen4-35B-A3B-Q4_K_M.gguf"
  "loadnone-mtp|--load-mode none --spec-type draft-mtp --spec-draft-n-max 3 -md $G/mtp-Qwen4-35B-A3B-Q4_K_M.gguf"
)
mkdir -p "$R/tune"
for v in "${VARIANTS[@]}"; do
  name=${v%%|*} flags=${v#*|}
  if systemctl --user is-active -q comfyui.service || pidof qemu-system-x86_64 qemu-system-x86_64-headless >/dev/null; then echo "GPU belegt, Abbruch"; exit 2; fi
  # shellcheck disable=SC2086
  out=$("$R/start_server.sh" "tune-$name" "$G/Qwen4-35B-A3B-Q4_K_M.gguf" /srv/ai/apps/llama.cpp-b12974/llama-b12974 $SAMP $flags | tail -1)
  echo "$name: $out $(nvidia-smi --query-gpu=memory.used --format=csv,noheader) RAM $(free -g | awk 'NR==2{print $3}')G"
  [[ "$out" == ready ]] && python3 "$R/../inkling-quants-20261202/speed.py" "$R/tune/$name.json"
  systemctl --user stop inkling-guard inkling-adapter-11439 inkling-test-8096; sleep 5
done
