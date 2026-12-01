#!/usr/bin/env bash
# Live 0.24.7 -> offizielles 0.29.1-Tarball, danach Host-Patches. Ausgeführt am 1.12.2026 (siehe
# benchmarks/qwen-0.29.1-20261130/SUMMARY.md, Abschnitt 7). Zweiter Aufruf prüft nur die Patches.
# Vorher muss der KI-Arbeitsplatz-Proxy die neuen 0.29.1-Endpunkte sperren (siehe PROXY_MARKERS).
# No sudo. Does not change Ollama, models, or ~/.qwen/settings.json trust/approval.
set -euo pipefail

REPO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
TAR="/srv/ai/cache/qwen-code-0.29.1/qwen-code-linux-x64.tar.gz"
WANT_TAR_SHA="724ffe24194a77dfe92667d867d600c87cda3d57532a89358946cc96e879ab9c"
APP="/srv/ai/apps/qwen-code"
LIVE="$APP/lib/qwen-code"
KEEP="$APP/lib/qwen-code.0.24.7"
WRAPPER="$APP/bin/qwen"
WANT_VERSION="0.29.1"
PATCH_DIR="$REPO_ROOT/patches/qwen-code/0.29.1"
CHUNKS="$LIVE/lib/chunks"
TOOLSEARCH_TARGET="$CHUNKS/chunk-PJNFTNKZ.js"
REGISTRY_TARGET="$CHUNKS/chunk-RRL3IGYS.js"
GIT_TARGET="$CHUNKS/chunk-XWMXBHCH.js"
TOOLSEARCH_STOCK_SHA="f302bae532b4ae3b6d7936c463364a933b9d52ce3375d5dc7a9ce3f58c242170"
REGISTRY_STOCK_SHA="078669ed7efa78f27ac129067301a40300316765098eb2da2de0d07e928735cc"
GIT_STOCK_SHA="ada154122bb46fd7e88e92a638a55cefbcb2625d7e525c257538b47f87464a2d"
# SHA nach allen vier Patches (im Test-Tree /srv/ai/apps/qwen-code-0.29.1-test gemessen)
TOOLSEARCH_PATCHED_SHA="cec927d959a4c69db49980e48ef62deea0bf85f01a3faeb1bb494eb660d9e960"
REGISTRY_PATCHED_SHA="aa182540c768392813ef8ca5d30cf088aaf458fa60e29c9a4df691a88fdf0a71"
GIT_PATCHED_SHA="45a7649ead95fa629241bb219a2dce23fe1647fd1e1cfef7fa50e826b15cedd3"
LEDGER_MARKER="linux-lokales-ki-compact-state-ledger"
KIW_SERVER="/srv/ai/apps/ki-workplace/server.py"
# Proxy muss diese 0.29.1-Pfade kennen, sonst Abbruch (Sicherheitsbefund aus dem Nachttest).
PROXY_MARKERS=("QWEN_BLOCKED_MUTATION_PATHS" "/remote-access" "startupConfig" "approval-mode" "identity")

file_sha() {
  sha256sum -- "$1" | awk '{print $1}'
}

restore_keep() {
  printf '%s\n' "$1 Stelle 0.24.7 wieder her."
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
    printf 'ABBRUCH: KI-Arbeitsplatz-Proxy kennt "%s" nicht. Erst den Proxy-Fix deployen.\n' "$marker"
    exit 1
  fi
done

current="$("$WRAPPER" --version | tr -d '[:space:]')"
if [[ "$current" == "$WANT_VERSION" ]]; then
  printf '%s\n' "OK   Qwen $WANT_VERSION ist bereits installiert. Nur Patch-Check:"
  for pair in "$TOOLSEARCH_TARGET:$TOOLSEARCH_PATCHED_SHA" "$REGISTRY_TARGET:$REGISTRY_PATCHED_SHA" "$GIT_TARGET:$GIT_PATCHED_SHA"; do
    [[ "$(file_sha "${pair%%:*}")" == "${pair##*:}" ]] || { printf 'FAIL %s\n' "${pair%%:*}"; exit 1; }
  done
  printf '%s\n' "OK   Patches"
  exit 0
fi
if [[ "$current" != "0.24.7" ]]; then
  printf 'ABBRUCH: Unerwartete Live-Version %s (erwartet 0.24.7).\n' "$current"
  exit 1
fi
if [[ -e "$KEEP" ]]; then
  printf '%s\n' "ABBRUCH: $KEEP existiert schon. Rollback prüfen, nicht überschreiben."
  exit 1
fi

systemctl --user stop qwen-code-web.service 2>/dev/null || true

printf '%s\n' "Qwen-Update 0.24.7 -> 0.29.1"
mv "$LIVE" "$KEEP"
tar -xzf "$TAR" -C "$APP/lib"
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
printf '%s\n' "Danach: systemctl --user start qwen-code-web.service und Proxy-Smoke (benchmarks/qwen-0.29.1-20261130/SUMMARY.md)."
printf '%s\n' "Hinweis: scripts/apply-qwen-toolsearch-mcp-alias-patch.sh kennt 0.29.1 noch nicht (--check bricht ab)."
