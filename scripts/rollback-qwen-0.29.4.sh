#!/usr/bin/env bash
# Rollback Qwen Code 0.29.4 -> behaltener 0.29.1-Tree. No sudo.
# Für den Umstieg, den scripts/upgrade-qwen-0.29.4.sh vorbereitet.
set -euo pipefail

APP="/srv/ai/apps/qwen-code"
LIVE="$APP/lib/qwen-code"
KEEP="$APP/lib/qwen-code.0.29.1"
WRAPPER="$APP/bin/qwen"
FAIL_TREE="$APP/lib/qwen-code.0.29.4-failed"

if [[ ! -d "$KEEP" ]]; then
  printf '%s\n' "ABBRUCH: Keep-Tree fehlt: $KEEP"
  exit 1
fi

systemctl --user stop qwen-code-web.service 2>/dev/null || true

if [[ -d "$LIVE" ]]; then
  if [[ -e "$FAIL_TREE" ]]; then
    rm -rf "$FAIL_TREE"
  fi
  mv "$LIVE" "$FAIL_TREE"
fi
mv "$KEEP" "$LIVE"
got="$("$WRAPPER" --version | tr -d '[:space:]')"
if [[ "$got" != "0.29.1" ]]; then
  printf 'ABBRUCH: nach Rollback Version %s\n' "$got"
  exit 1
fi
printf 'OK   Rollback auf Qwen 0.29.1. Failed tree: %s\n' "$FAIL_TREE"
printf '%s\n' "Der behaltene 0.29.1-Tree inklusive seiner Patches ist wieder live."
printf '%s\n' "Danach: systemctl --user start qwen-code-web.service"
printf '%s\n' "scripts/apply-qwen-toolsearch-mcp-alias-patch.sh kennt 0.29.1 nicht. --check bricht auf 0.29.1 ab."
