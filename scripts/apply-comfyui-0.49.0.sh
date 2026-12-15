#!/usr/bin/env bash
# Umschalten ComfyUI 0.46.0 -> 0.49.0 (eigener Tree + venv; 0.46 bleibt für Rollback).
# Rollback: scripts/rollback-comfyui-0.49.0.sh
set -euo pipefail
UNIT="$HOME/.config/systemd/user/comfyui.service"
WP_LIVE="/srv/ai/apps/ki-workplace/server.py"
WP_REPO="/home/mike/Projects/Linux Lokales KI/apps/ki-workplace/server.py"
systemctl --user stop comfyui.service 2>/dev/null || true
sed -i -e 's|ComfyUI 0.46.0|ComfyUI 0.49.0|' -e 's|/srv/ai/apps/ComfyUI-0.46.0|/srv/ai/apps/ComfyUI-0.49.0|' \
  -e 's|/srv/ai/venvs/comfyui-0.46/|/srv/ai/venvs/comfyui-0.49/|' -e 's|COMFYUI_0_46_UPGRADE|COMFYUI_0_49_UPGRADE|' "$UNIT"
systemctl --user daemon-reload
for f in "$WP_LIVE" "$WP_REPO"; do
  [[ -f "$f" ]] && sed -i 's|/srv/ai/apps/ComfyUI-0.46.0/input|/srv/ai/apps/ComfyUI-0.49.0/input|' "$f"
done
systemctl --user restart ki-workplace.service
printf 'OK ComfyUI unit -> 0.49.0; COMFY_INPUT -> 0.49.0/input\n'
