#!/usr/bin/env bash
# Rollback productive ComfyUI 0.46.0 -> 0.38.0 unit + workplace input path.
# HINWEIS 2026-11-29: Tree und venv von 0.38.0 sind gelöscht, dieses Skript funktioniert nicht mehr.
set -euo pipefail
UNIT="$HOME/.config/systemd/user/comfyui.service"
WP_LIVE="/srv/ai/apps/ki-workplace/server.py"
WP_REPO="/home/mike/Projects/Linux Lokales KI/apps/ki-workplace/server.py"

systemctl --user stop comfyui.service 2>/dev/null || true
cat > "$UNIT" <<'UNIT'
[Unit]
Description=Local ComfyUI 0.38.0
Documentation=file:///home/mike/Projects/Linux Lokales KI/docs/COMFYUI_0_38_UPGRADE.md
After=network.target
StartLimitIntervalSec=180
StartLimitBurst=12

[Service]
Type=simple
WorkingDirectory=/srv/ai/apps/ComfyUI-0.38.0
Environment=HF_HOME=/srv/ai/cache/huggingface
ExecStartPre=/bin/bash -c 'for i in $(seq 1 30); do [ -e /dev/nvidia0 ] && exit 0; sleep 1; done; exit 0'
ExecStart=/srv/ai/venvs/comfyui-0.38/bin/python main.py --listen 127.0.0.1 --port 8188 --output-directory /srv/ai/apps/ComfyUI/output --disable-comfy-compiler
Restart=on-failure
RestartSec=8

[Install]
WantedBy=default.target graphical-session.target
UNIT
systemctl --user daemon-reload
for f in "$WP_LIVE" "$WP_REPO"; do
  [[ -f "$f" ]] && sed -i 's|/srv/ai/apps/ComfyUI-0.46.0/input|/srv/ai/apps/ComfyUI-0.38.0/input|' "$f"
done
systemctl --user restart ki-workplace.service
printf 'OK Rollback ComfyUI unit -> 0.38.0; COMFY_INPUT -> 0.38.0/input\n'
