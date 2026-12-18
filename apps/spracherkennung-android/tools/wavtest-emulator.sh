#!/usr/bin/env bash
# WAV-Test einer Modellliste im laufenden Emulator/Gerät: Modell aufs Gerät streamen (falls nötig),
# WAV-Test per Intent starten, auf WAVTEST_FERTIG warten, Ergebnis nach <ausgabe>/ holen.
#   tools/wavtest-emulator.sh <ausgabe-ordner> <modell-id>[:entfernen] ...
# ":entfernen" löscht das Modell danach wieder vom Gerät (Platz).
set -uo pipefail
P=de.galas.spracherkennung
export PATH="$PATH:$HOME/Android/Sdk/platform-tools"
T="$(cd "$(dirname "$0")" && pwd)"
OUT=$(realpath -m "$1"); shift; mkdir -p "$OUT"
adb shell monkey -p $P -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1; sleep 3
for arg in "$@"; do
  m=${arg%%:*}; weg=0; [[ "$arg" == *:entfernen ]] && weg=1
  if ! adb shell run-as $P test -d "files/models/$m"; then echo "== $m aufs Gerät"; "$T/modell-aufs-geraet.sh" "$m" | tail -1; fi
  echo "== $m WAV-Test"
  # frischer Prozess je Modell, sonst misst PSS das vorherige Modell mit
  adb shell am force-stop $P; adb shell monkey -p $P -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1; sleep 3
  adb logcat -c
  adb shell am start -n $P/.MainActivity --ez wavtest true --es modell "$m" --es sprache auto >/dev/null
  timeout 1800 bash -c 'until adb logcat -d | grep -q WAVTEST_FERTIG; do sleep 5; done' || echo "TIMEOUT $m"
  adb logcat -d | grep -E "WAVTEST_FERTIG" | tail -1
  adb shell run-as $P cat files/wavtest-letzter-lauf.txt > "$OUT/$m.txt" 2>/dev/null
  adb logcat -d -s Spracherkennung:* > "$OUT/$m.logcat" 2>/dev/null
  [[ $weg == 1 ]] && adb shell run-as $P rm -rf "files/models/$m"
done
adb shell run-as $P cat files/messungen.csv > "$OUT/messungen.csv"
