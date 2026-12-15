#!/usr/bin/env bash
# JDK 21 nur für diesen Benutzer, unter ~/.local/jdks. Kein Systempaket.
set -euo pipefail

ZIEL="${JDK21:-$HOME/.local/jdks/jdk-21}"
if [[ -x "$ZIEL/bin/javac" ]]; then
  echo "JDK 21 ist schon da: $ZIEL"
  "$ZIEL/bin/javac" -version
  exit 0
fi

mkdir -p "$(dirname "$ZIEL")"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
echo "Lade Temurin JDK 21 …"
curl -fL --retry 3 -o "$tmp/jdk.tar.gz" \
  "https://api.adoptium.net/v3/binary/latest/21/ga/linux/x64/jdk/hotspot/normal/eclipse?project=jdk"
tar -xzf "$tmp/jdk.tar.gz" -C "$tmp"
src="$(find "$tmp" -maxdepth 1 -type d -name 'jdk-*' | head -1)"
[[ -n "$src" && -x "$src/bin/javac" ]] || { echo "Archiv ohne javac" >&2; exit 1; }
rm -rf "$ZIEL"
mv "$src" "$ZIEL"
echo "JDK 21 liegt in $ZIEL"
"$ZIEL/bin/javac" -version
