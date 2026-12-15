#!/usr/bin/env bash
# Kurze Test-WAVs mit dem lokalen Piper (dieselben Stimmen wie ki-tts, Port 8792).
# Kein Cloud-TTS. Piper nutzt espeak-ng nur als Phonem-Bibliothek, nicht als Stimme.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ZIEL="$ROOT/app/src/main/assets/testaudio"
TSV="$ZIEL/erwartet.tsv"
PIPER="${PIPER:-/srv/ai/apps/piper/piper/piper}"
PIPER_LIB="$(dirname "$PIPER")"
STIMME_DE="${STIMME_DE:-/srv/ai/models/piper/voices/de/de_DE-thorsten-medium.onnx}"
STIMME_PL="${STIMME_PL:-/srv/ai/models/piper/voices/pl/pl_PL-gosia-medium.onnx}"

[[ -x "$PIPER" ]] || { echo "Piper fehlt: $PIPER" >&2; exit 1; }
[[ -f "$STIMME_DE" && -f "$STIMME_PL" ]] || { echo "Piper-Stimme fehlt" >&2; exit 1; }
command -v ffmpeg >/dev/null || { echo "ffmpeg fehlt" >&2; exit 1; }

mkdir -p "$ZIEL"
while IFS=$'\t' read -r datei sprache text; do
  [[ -z "${datei:-}" || "$datei" == "datei" ]] && continue
  case "$sprache" in
    de) stimme="$STIMME_DE" ;;
    pl) stimme="$STIMME_PL" ;;
    *) echo "Unbekannte Sprache: $sprache" >&2; exit 1 ;;
  esac
  roh="$(mktemp --suffix=.wav)"
  printf '%s' "$text" | LD_LIBRARY_PATH="$PIPER_LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" \
    "$PIPER" --model "$stimme" --output_file "$roh"
  ffmpeg -y -hide_banner -loglevel error -i "$roh" -af "apad=pad_dur=0.3" \
    -ac 1 -ar 16000 -c:a pcm_s16le "$ZIEL/$datei"
  rm -f "$roh"
  echo "$datei"
done < "$TSV"

cat > "$ZIEL/quelle.txt" <<'EOF'
Erzeugt lokal mit Piper (CPU), dieselben Stimmen wie der Dienst ki-tts.
Deutsch: de_DE-thorsten-medium
Polnisch: pl_PL-gosia-medium
16 kHz, mono, PCM 16 bit, 0,3 s Stille am Ende.
Der HTTP-Dienst 127.0.0.1:8792 war beim Erzeugen nicht gestartet.
Kein Cloud-TTS. Keine espeak-Stimme.
EOF

echo "Testaudio fertig: $ZIEL"
