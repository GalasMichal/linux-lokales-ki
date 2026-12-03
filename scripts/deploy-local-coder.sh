#!/usr/bin/env bash
# Rolle local-coder (Inkling 2 Mini über llama-server) installieren. Mike: "Ja, local-coder" (30.11.2026).
set -euo pipefail

REPO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET="/srv/ai/apps/local-coder"
USER_UNITS="$HOME/.config/systemd/user"
MODEL="/srv/ai/models/gguf/inkling-2-mini/Inkling-2-Mini-GSQ-RCO-IQ3_S.gguf"
LLAMA="/srv/ai/apps/llama.cpp-b12957/llama-b12957/llama-server"

for f in "$MODEL" "$LLAMA"; do
  [[ -e "$f" ]] || { echo "ABBRUCH: $f fehlt"; exit 1; }
done

install -d -m 0755 "$TARGET" /srv/ai/logs/local-coder
install -m 0644 "$REPO_ROOT/benchmarks/tool_adapter_proxy.py" "$TARGET/tool_adapter_proxy.py"
install -m 0644 "$REPO_ROOT/apps/local-coder/systemd/local-coder.service" "$USER_UNITS/local-coder.service"
install -m 0644 "$REPO_ROOT/apps/local-coder/systemd/local-coder-server.service" "$USER_UNITS/local-coder-server.service"
systemctl --user daemon-reload
systemctl --user enable local-coder.service
systemctl --user restart local-coder.service
systemctl --user --no-pager status local-coder.service | head -5
