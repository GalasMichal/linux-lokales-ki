#!/usr/bin/env bash
# Install Ollama 0.40.21 from /srv/ai/cache/ollama-0.40.21/extract.
# Touches only /usr/local/bin/ollama and /usr/local/lib/ollama — not Qwen, not models, not override.
# Prepared 2026-12-05. Archive SHA256 (sha256sum.txt + GitHub asset digest):
#   cd138f8e33433ad7d5c227859e7dc04f6333e69fb1ad1729da5d972602064d7b  ollama-linux-amd64.tar.zst
# Do not run while the night benchmark still uses Ollama. Mike runs this in the morning.
set -euo pipefail

SRC="/srv/ai/cache/ollama-0.40.21/extract"
OVERRIDE="/etc/systemd/system/ollama.service.d/override.conf"
BACKUP_ROOT="${OLLAMA_BACKUP_DIR:-/mnt/ai-archive/backups/runtime-update-pending/ollama}"
WANT_CLIENT="0.40.21"
WANT_FROM="0.40.9"
WANT_OVERRIDE_SHA="7fb44d5fbe5363ca9196bc92a95cb0d23766b4f853c491de19e134efa6d89bf4"
WANT_BIN_SHA="${OLLAMA_04021_BIN_SHA:-0b879e7ffffde8e814fd588c0699a3f0eca4bbc5d7dc86f8c80026c70e79997f}"

file_sha() {
  sha256sum -- "$1" | awk '{print $1}'
}

if [[ ! -x "$SRC/bin/ollama" || ! -d "$SRC/lib/ollama" ]]; then
  printf '%s\n' "ABBRUCH: Extrakt fehlt unter $SRC"
  exit 1
fi
if [[ "$(file_sha "$SRC/bin/ollama")" != "$WANT_BIN_SHA" ]]; then
  printf '%s\n' "ABBRUCH: Neue ollama-Binary-SHA stimmt nicht."
  exit 1
fi
if [[ ! -f "$OVERRIDE" ]]; then
  printf '%s\n' "ABBRUCH: Override fehlt: $OVERRIDE"
  exit 1
fi
before_override="$(file_sha "$OVERRIDE")"
if [[ "$before_override" != "$WANT_OVERRIDE_SHA" ]]; then
  printf 'ABBRUCH: Override-SHA unerwartet.\n  ist  %s\n' "$before_override"
  exit 1
fi
if ! mountpoint -q /mnt/ai-archive; then
  printf '%s\n' "ABBRUCH: /mnt/ai-archive ist nicht eingehängt."
  exit 1
fi
if ! /usr/local/bin/ollama --version 2>&1 | grep -Fq "$WANT_FROM"; then
  printf 'ABBRUCH: Installierte Version ist nicht %s.\n' "$WANT_FROM"
  /usr/local/bin/ollama --version || true
  exit 1
fi

STAMP="$(date +%Y%m%d-%H%M%S)"
BACKUP="$BACKUP_ROOT/live-before-0.40.21-$STAMP"

printf '%s\n' "Ollama-Update 0.40.9 -> 0.40.21"
sudo -v

install -d -m 0755 "$BACKUP"
sudo cp -a /usr/local/bin/ollama "$BACKUP/ollama"
sudo cp -a /usr/local/lib/ollama "$BACKUP/lib-ollama"
sudo cp -a "$OVERRIDE" "$BACKUP/override.conf"
/usr/local/bin/ollama --version | tee "$BACKUP/old-version.txt"
printf 'Backup %s\n' "$BACKUP"

sudo systemctl stop ollama
sudo rm -rf /usr/local/lib/ollama
sudo install -m755 "$SRC/bin/ollama" /usr/local/bin/ollama
sudo cp -a "$SRC/lib/ollama/." /usr/local/lib/ollama/
sudo chown -R root:root /usr/local/lib/ollama

after_override="$(file_sha "$OVERRIDE")"
if [[ "$after_override" != "$before_override" ]]; then
  sudo cp -a "$BACKUP/ollama" /usr/local/bin/ollama
  sudo rm -rf /usr/local/lib/ollama
  sudo cp -a "$BACKUP/lib-ollama" /usr/local/lib/ollama
  sudo systemctl start ollama
  exit 1
fi

sudo systemctl daemon-reload
sudo systemctl start ollama
sleep 2
sudo systemctl is-active ollama

/usr/local/bin/ollama --version
if ! /usr/local/bin/ollama --version 2>&1 | grep -Fq "$WANT_CLIENT"; then
  sudo systemctl stop ollama
  sudo cp -a "$BACKUP/ollama" /usr/local/bin/ollama
  sudo rm -rf /usr/local/lib/ollama
  sudo cp -a "$BACKUP/lib-ollama" /usr/local/lib/ollama
  sudo systemctl start ollama
  exit 1
fi
printf 'OK Ollama 0.40.21. Rollback: scripts/rollback-ollama.sh %s\n' "$BACKUP"
