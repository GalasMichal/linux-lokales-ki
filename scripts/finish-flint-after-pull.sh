#!/usr/bin/env bash
# Wait for `flint` base model, create local-flint, run short benchmark, append to SUMMARY.
set -euo pipefail
REPO="/home/mike/Projects/Linux Lokales KI"
LOG="/tmp/flint-overnight-pull.log"
SUMMARY="$REPO/benchmarks/stack-20261023/SUMMARY.md"

if ! ollama show flint >/dev/null 2>&1; then
  ollama pull flint 2>&1 | tee -a "$LOG"
fi

ollama create local-flint -f "$REPO/config/modelfiles/local-flint.Modelfile"

PROMPT='Schreibe eine Python-Funktion is_palindrome(s: str) -> bool in 8 Zeilen max, nur Code.'
for model in local-fast local-flint; do
  echo "=== $model ===" | tee -a "$LOG"
  ollama run "$model" "$PROMPT" --verbose 2>&1 | tee -a "$LOG" | tail -8
done

mkdir -p "$(dirname "$SUMMARY")"
{
  echo ""
  echo "## Flint (automatisch nach Pull $(date -Iseconds))"
  echo "- Alias \`local-flint\` aus \`flint\` (NVFP4, num_ctx 32768)"
  echo "- Kurzvergleich mit local-fast im Log: $LOG"
  ollama ps | sed 's/^/  /'
} >> "$SUMMARY"
