#!/usr/bin/env bash
# Live 0.29.1 -> offizielles 0.29.4-Tarball, danach Host-Patches.
# Vorbereitet am 5.12.2026, nicht ausgeführt: der Nachttest läuft noch gegen 0.29.1.
# SHAs aus dem Trockenlauf auf /srv/ai/cache/qwen-code-0.29.4/dry (Patches dort gegriffen).
# Zweiter Aufruf prüft nur Version und Patch-SHAs.
# No sudo. Does not change Ollama, models, or ~/.qwen/settings.json trust/approval.
set -euo pipefail

REPO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
TAR="/srv/ai/cache/qwen-code-0.29.4/qwen-code-linux-x64.tar.gz"
WANT_TAR_SHA="d771f81404d13541ce8befc7151bdbe3b3b2ad2e8fa4cfb65a4e8d4247ada970"
APP="/srv/ai/apps/qwen-code"
LIVE="$APP/lib/qwen-code"
KEEP="$APP/lib/qwen-code.0.29.1"
WRAPPER="$APP/bin/qwen"
WANT_VERSION="0.29.4"
WANT_FROM="0.29.1"
PATCH_DIR="$REPO_ROOT/patches/qwen-code/0.29.4"
CHUNKS="$LIVE/lib/chunks"
TOOLSEARCH_TARGET="$CHUNKS/chunk-ACLN7PHQ.js"
REGISTRY_TARGET="$CHUNKS/chunk-E7GV6DAC.js"
GIT_TARGET="$CHUNKS/chunk-LL6R3Y4S.js"
TOOLSEARCH_STOCK_SHA="c678fcfe058886cf699ac8817958a8ae1ee7c277c2672f054dce4b108b06cdf2"
REGISTRY_STOCK_SHA="f7212fa8076e224d31723fb7279347436e7159b9ef94e028eeaa0097f3fc204b"
GIT_STOCK_SHA="c3f65675e4d314107dcae0db862501bab31c256cadcfa98173537f60a86289df"
# SHA nach allen vier Patches (Ledger liegt auf dem Registry-Chunk)
TOOLSEARCH_PATCHED_SHA="7e2a139f27b18f1aa9bc17cf8788201589264515cb50906502542be003482e67"
REGISTRY_PATCHED_SHA="2bdd38c663ff5c7d33bec012605b2b2b540f1499ac56dc63010ce6fc04d60706"
GIT_PATCHED_SHA="2209f290f6fc8b1221cf54d7c5c8eb38b1e355d3c2d15bc6314a034942b5c624"
LEDGER_MARKER="linux-lokales-ki-compact-state-ledger"
KIW_SERVER="/srv/ai/apps/ki-workplace/server.py"
# Dieselben Marker wie beim 0.29.1-Umstieg. Neue 0.29.4-Pfade sind damit nicht abgedeckt.
PROXY_MARKERS=("QWEN_BLOCKED_MUTATION_PATHS" "/remote-access" "startupConfig" "approval-mode" "identity")

file_sha() {
  sha256sum -- "$1" | awk '{print $1}'
}

restore_keep() {
  printf '%s\n' "$1 Stelle 0.29.1 wieder her."
  rm -rf "$LIVE"
  mv "$KEEP" "$LIVE"
  exit 1
}

if [[ ! -f "$TAR" ]]; then
  printf '%s\n' "ABBRUCH: Tarball fehlt: $TAR"
  exit 1
fi
if [[ "$(file_sha "$TAR")" != "$WANT_TAR_SHA" ]]; then
  printf '%s\n' "ABBRUCH: Tarball-SHA stimmt nicht."
  exit 1
fi
if [[ ! -x "$WRAPPER" || ! -d "$LIVE" ]]; then
  printf '%s\n' "ABBRUCH: Wrapper oder Live-Tree fehlt."
  exit 1
fi
for marker in "${PROXY_MARKERS[@]}"; do
  if ! grep -Fq "$marker" "$KIW_SERVER"; then
    printf 'ABBRUCH: KI-Arbeitsplatz-Proxy kennt "%s" nicht.\n' "$marker"
    exit 1
  fi
done

current="$("$WRAPPER" --version | tr -d '[:space:]')"
if [[ "$current" == "$WANT_VERSION" ]]; then
  printf '%s\n' "OK   Qwen $WANT_VERSION ist bereits installiert. Nur Patch-Check:"
  for pair in "$TOOLSEARCH_TARGET:$TOOLSEARCH_PATCHED_SHA" "$REGISTRY_TARGET:$REGISTRY_PATCHED_SHA" "$GIT_TARGET:$GIT_PATCHED_SHA"; do
    [[ "$(file_sha "${pair%%:*}")" == "${pair##*:}" ]] || { printf 'FAIL %s\n' "${pair%%:*}"; exit 1; }
  done
  grep -Fq "$LEDGER_MARKER" "$REGISTRY_TARGET" || { printf '%s\n' "FAIL Ledger-Marker fehlt"; exit 1; }
  printf '%s\n' "OK   Patches"
  exit 0
fi
if [[ "$current" != "$WANT_FROM" ]]; then
  printf 'ABBRUCH: Unerwartete Live-Version %s (erwartet %s).\n' "$current" "$WANT_FROM"
  exit 1
fi
if [[ -e "$KEEP" ]]; then
  printf '%s\n' "ABBRUCH: $KEEP existiert schon. Rollback prüfen, nicht überschreiben."
  exit 1
fi

systemctl --user stop qwen-code-web.service 2>/dev/null || true

printf '%s\n' "Qwen-Update 0.29.1 -> 0.29.4"
mv "$LIVE" "$KEEP"
tar -xzf "$TAR" -C "$APP/lib" || restore_keep "ABBRUCH: tar fehlgeschlagen."
[[ -x "$LIVE/bin/qwen" ]] || restore_keep "ABBRUCH: Extract ohne bin/qwen."
got="$("$WRAPPER" --version | tr -d '[:space:]')"
[[ "$got" == "$WANT_VERSION" ]] || restore_keep "ABBRUCH: Version nach Extract ist $got."

[[ "$(file_sha "$TOOLSEARCH_TARGET")" == "$TOOLSEARCH_STOCK_SHA" ]] || restore_keep "ABBRUCH: ToolSearch-Chunk ist nicht Stock."
[[ "$(file_sha "$REGISTRY_TARGET")" == "$REGISTRY_STOCK_SHA" ]] || restore_keep "ABBRUCH: Registry-Chunk ist nicht Stock."
[[ "$(file_sha "$GIT_TARGET")" == "$GIT_STOCK_SHA" ]] || restore_keep "ABBRUCH: Git-Chunk ist nicht Stock."

python3 "$PATCH_DIR/patch_toolsearch.py" "$TOOLSEARCH_TARGET" "$PATCH_DIR/tool-search-insert.js" || restore_keep "ABBRUCH: ToolSearch-Patch."
python3 "$PATCH_DIR/patch_registry.py" "$REGISTRY_TARGET" || restore_keep "ABBRUCH: Registry-Patch."
python3 "$PATCH_DIR/patch_git_snapshot.py" "$GIT_TARGET" || restore_keep "ABBRUCH: Git-Snapshot-Patch."
python3 "$PATCH_DIR/patch_compact_state_ledger.py" apply "$REGISTRY_TARGET" || restore_keep "ABBRUCH: Compact-State-Ledger."
grep -Fq "$LEDGER_MARKER" "$REGISTRY_TARGET" || restore_keep "ABBRUCH: Ledger-Marker fehlt."

for f in "$TOOLSEARCH_TARGET" "$REGISTRY_TARGET" "$GIT_TARGET"; do
  "$LIVE/node/bin/node" --check "$f" 2>/dev/null || node --check "$f" || restore_keep "ABBRUCH: Syntaxfehler in $f."
done
[[ "$(file_sha "$TOOLSEARCH_TARGET")" == "$TOOLSEARCH_PATCHED_SHA" ]] || restore_keep "ABBRUCH: ToolSearch-SHA nach Patch."
[[ "$(file_sha "$REGISTRY_TARGET")" == "$REGISTRY_PATCHED_SHA" ]] || restore_keep "ABBRUCH: Registry-SHA nach Patch."
[[ "$(file_sha "$GIT_TARGET")" == "$GIT_PATCHED_SHA" ]] || restore_keep "ABBRUCH: Git-SHA nach Patch."

printf 'OK   Live %s  Keep %s\n' "$got" "$KEEP"
printf '%s\n' "OK   ToolSearch-Alias, Registry-Kurzname, Git-Snapshot, Compact-State-Ledger"
printf '%s\n' "Danach: systemctl --user start qwen-code-web.service"
printf '%s\n' "Prüfen: /srv/ai/apps/qwen-code/bin/qwen --version und scripts/apply-qwen-toolsearch-mcp-alias-patch.sh --check"
printf '%s\n' "Hinweis: 0.29.4 hat zusätzliche Serve-Pfade (/daemon-link/sub-sessions, /session/:id/events/push, /session/:id/move, /workspace/image-models). Der Proxy sperrt sie noch nicht."
