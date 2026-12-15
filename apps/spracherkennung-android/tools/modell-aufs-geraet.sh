#!/usr/bin/env bash
# Modell in den internen App-Speicher streamen (run-as, nur Debug-APK).
# Ohne Zwischenkopie, damit auch Cohere (2,7 GB) auf kleine Geräte passt.
# Unter Android 16 ist /sdcard/Android/data/<paket> für adb push oft gesperrt.
#
#   tools/modell-aufs-geraet.sh <modell-id> [quelle]
#   tools/modell-aufs-geraet.sh --entfernen <modell-id>
set -euo pipefail
P=de.galas.spracherkennung
export PATH="$PATH:$HOME/Android/Sdk/platform-tools"

if [[ "${1:-}" == "--entfernen" ]]; then
  adb shell run-as $P rm -rf "files/models/$2"
  exit 0
fi
m="${1:?Modell-ID fehlt}"
quelle="${2:-/srv/ai/models/stt/$m}"
[[ -d "$quelle" ]] || { echo "Nicht gefunden: $quelle" >&2; exit 1; }

# App einmal starten, damit ihr Datenordner existiert
adb shell run-as $P true 2>/dev/null || { echo "App nicht installiert oder kein Debug-Build" >&2; exit 1; }
(cd "$quelle" && find . -type d) | while read -r d; do
  adb shell run-as $P mkdir -p "files/models/$m/$d" </dev/null
done
while read -r f; do
  echo "  $f"
  adb exec-in run-as $P sh -c "cat > 'files/models/$m/$f'" < "$quelle/$f"
done < <(cd "$quelle" && find . -type f | sed 's|^\./||')
adb shell run-as $P du -sh "files/models/$m"
