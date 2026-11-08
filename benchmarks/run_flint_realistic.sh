#!/usr/bin/env bash
# Realistic coding: Flint (thinking on/off) vs local-quality, je 3 Tasks x 3 Runs bei 64K.
# Isoliertes :4171 + scoped Shell (nur pytest/unittest). ~/.qwen/settings.json bleibt unverändert.
set -euo pipefail
REPO='/home/mike/Projects/Linux Lokales KI'
BASE="$REPO/benchmarks/flint-realistic-20261108"
HELPER="$REPO/benchmarks/night_scoped_shell.py"
PY="$REPO/benchmarks/realistic_80k_coding.py"
LOG="$BASE/orchestrator.log"
mkdir -p "$BASE"
exec >>"$LOG" 2>&1

export CBD_SERVE='http://127.0.0.1:4171'
export CBD_FAMILY=quality
export CBD_EXTRA_PROVIDERS="$BASE/providers.json"
export R80_CTX=65536

# Tool-Adapter :11437 übersetzt Flint-Toolnamen/-Parameter auf Qwen-Schemas (benchmarks/tool_adapter_proxy.py).
python3 -I "$REPO/benchmarks/tool_adapter_proxy.py" "$BASE/adapter.jsonl" >>"$BASE/adapter.log" 2>&1 &
ADAPTER_PID=$!
trap 'kill $ADAPTER_PID 2>/dev/null || true; python3 "$HELPER" stop >/dev/null 2>&1 || true' EXIT
sleep 1

# name model reasoning
VARIANTS=(
  "flint-think bench-flint-64k-think medium"
  "flint-nothink bench-flint-64k none"
  "quality-nothink local-quality none"
  "flint-think-v2 bench-flint-64k-think medium"
  "flint-think-strict bench-flint-64k-think medium"
  "quality-strict local-quality none"
  "flint-final11 bench-flint-64k-think medium"
  "quality-final11 local-quality none"
)
[[ -n "${ONLY_VARIANT:-}" ]] && VARIANTS=("$(printf '%s\n' "${VARIANTS[@]}" | grep "^$ONLY_VARIANT ")")

for v in "${VARIANTS[@]}"; do
  read -r name model reasoning <<<"$v"
  export CBD_OUT="$BASE/$name"
  export R80_MODEL="$model" R80_REASONING="$reasoning"
  export R80_RUN_ROOT="/srv/ai/workspaces/flint-realistic-20261108/$name"
  mkdir -p "$CBD_OUT"
  echo "=== $name START $(date -Iseconds) model=$model reasoning=$reasoning ==="
  python3 "$HELPER" check-user
  python3 "$HELPER" stop >/dev/null 2>&1 || true
  probe_ok=0
  for i in 1 2 3; do
    if python3 "$HELPER" probe; then probe_ok=1; break; fi
    echo "probe retry $i (daemon may still be starting)"; sleep 15
  done
  if [[ "$probe_ok" -ne 1 ]]; then
    echo "PROBES FAILED for $name"; exit 2
  fi
  python3 "$PY" || echo "harness rc=$? for $name"
  python3 "$HELPER" stop || true
  python3 "$HELPER" check-user
  echo "=== $name END $(date -Iseconds) ==="
done
echo "=== ALL DONE $(date -Iseconds) ==="
