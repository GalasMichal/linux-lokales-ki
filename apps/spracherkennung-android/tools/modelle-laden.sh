#!/usr/bin/env bash
# Lädt die Sherpa-ONNX-ASR-Modelle nach /srv/ai/models/stt/<id>.
# Kleine Modelle werden nach app/src/main/assets/models verlinkt.
# Größere bleiben draußen; die App liest sie nach adb push.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ZIEL="${STT_MODELL_ZIEL:-/srv/ai/models/stt}"
ASSETS="$ROOT/app/src/main/assets/models"
# Darüber nicht in die APK. Whisper und Qwen liegen darüber, Cohere erst recht.
GRENZE="${STT_ASSETS_MAX_BYTES:-150000000}"
PAKET="de.galas.spracherkennung"
CACHE="$ZIEL/.cache"

AAR_URL="https://github.com/k2-fsa/sherpa-onnx/releases/download/v2.0.4/sherpa-onnx-2.0.4.aar"
AAR_SHA="1a0408dd0b315e20c2f7a340476c56e5581e923f44e0dc38e9f7750640905efc"
AAR="$ROOT/app/libs/sherpa-onnx-2.0.4.aar"

mkdir -p "$ZIEL" "$CACHE" "$ROOT/app/libs"

sha256_von() {
  sha256sum "$1" | awk '{print $1}'
}

lade_datei() {
  local url="$1" datei="$2" bytes="$3" sha="$4"
  if [[ -f "$datei" ]]; then
    local ist_bytes ist_sha
    ist_bytes="$(stat -c%s "$datei")"
    if [[ -n "$sha" ]]; then
      ist_sha="$(sha256_von "$datei")"
      if [[ "$ist_sha" == "$sha" ]]; then
        echo "Schon geprüft: $(basename "$datei")"
        return
      fi
    elif [[ "$ist_bytes" == "$bytes" ]]; then
      echo "Größe stimmt: $(basename "$datei") ($bytes Bytes, kein veröffentlichter sha256)"
      return
    fi
    rm -f "$datei"
  fi
  echo "Lade $(basename "$datei") …"
  curl -fL --retry 3 --retry-delay 2 -o "$datei" "$url"
  local ist_bytes
  ist_bytes="$(stat -c%s "$datei")"
  if [[ "$ist_bytes" != "$bytes" ]]; then
    echo "Größe falsch: $ist_bytes statt $bytes ($(basename "$datei"))" >&2
    exit 1
  fi
  if [[ -n "$sha" ]]; then
    local ist_sha
    ist_sha="$(sha256_von "$datei")"
    if [[ "$ist_sha" != "$sha" ]]; then
      echo "sha256 falsch: $ist_sha ($(basename "$datei"))" >&2
      exit 1
    fi
  else
    echo "sha256 (nicht von GitHub veröffentlicht): $(sha256_von "$datei")"
  fi
}

lade_aar() {
  mkdir -p "$(dirname "$AAR")"
  if [[ -f "$AAR" ]] && [[ "$(sha256_von "$AAR")" == "$AAR_SHA" ]]; then
    echo "AAR schon geprüft."
    return
  fi
  rm -f "$AAR"
  echo "Lade Sherpa-ONNX-AAR …"
  curl -fL --retry 3 --retry-delay 2 -o "$AAR" "$AAR_URL"
  local ist
  ist="$(sha256_von "$AAR")"
  if [[ "$ist" != "$AAR_SHA" ]]; then
    echo "AAR sha256 falsch: $ist" >&2
    exit 1
  fi
}

sentinel_ok() {
  local id="$1" dir="$2"
  case "$id" in
    qwen3-asr-0.6b-int8)
      [[ -f "$dir/conv_frontend.onnx" && -f "$dir/encoder.int8.onnx" && -f "$dir/decoder.int8.onnx" && -f "$dir/tokenizer/vocab.json" ]]
      ;;
    cohere-transcribe-14lang-int8)
      [[ -f "$dir/encoder.int8.onnx" && -f "$dir/encoder.int8.onnx.data" && -f "$dir/decoder.int8.onnx" && -f "$dir/tokens.txt" ]]
      ;;
    whisper-tiny|whisper-base)
      compgen -G "$dir/*encoder*.onnx" >/dev/null
      ;;
    *)
      return 1
      ;;
  esac
}

verknuepfen() {
  local id="$1"
  local src="$ZIEL/$id"
  local bytes
  bytes="$(du -sb "$src" | awk '{print $1}')"
  mkdir -p "$ASSETS"
  local link="$ASSETS/$id"
  if [[ "$bytes" -le "$GRENZE" || "${STT_IN_ASSETS:-0}" == "1" ]]; then
    ln -sfn "$src" "$link"
    echo "In der APK verlinkt: $link -> $src ($bytes Bytes)"
  else
    rm -f "$link"
    echo "Zu groß für die APK ($bytes Bytes): $id"
    echo "Auf das Gerät (Emulator, App vorher einmal installieren):"
    echo "  adb shell mkdir -p /sdcard/Android/data/$PAKET/files/models"
    echo "  adb push \"$src\" /sdcard/Android/data/$PAKET/files/models/$id"
  fi
}

lade_modell() {
  local id="$1" url="$2" bytes="$3" sha="$4"
  local dir="$ZIEL/$id"
  local name archiv
  name="$(basename "$url")"
  archiv="$CACHE/$name"
  if [[ -f "$dir/.herkunft" ]] && sentinel_ok "$id" "$dir" && grep -q "$url" "$dir/.herkunft"; then
    if [[ -z "$sha" || "$(grep '^sha256=' "$dir/.herkunft" | cut -d= -f2-)" == "$sha" ]]; then
      echo "Vorhanden: $id"
      verknuepfen "$id"
      return
    fi
  fi
  lade_datei "$url" "$archiv" "$bytes" "$sha"
  local tmp="$ZIEL/.tmp-$id"
  rm -rf "$tmp"
  mkdir -p "$tmp"
  tar -xjf "$archiv" -C "$tmp"
  mapfile -t dirs < <(find "$tmp" -mindepth 1 -maxdepth 1 -type d)
  if [[ "${#dirs[@]}" -ne 1 ]]; then
    echo "Archiv $name hat nicht genau einen Ordner" >&2
    exit 1
  fi
  rm -rf "$dir"
  mv "${dirs[0]}" "$dir"
  rm -rf "$tmp"
  if ! sentinel_ok "$id" "$dir"; then
    echo "Nach dem Entpacken fehlen Dateien in $dir" >&2
    exit 1
  fi
  rm -f "$archiv"
  {
    echo "url=$url"
    echo "bytes=$bytes"
    echo "sha256=$sha"
    echo "id=$id"
  } > "$dir/.herkunft"
  echo "Entpackt: $dir"
  verknuepfen "$id"
}

frei_bytes() {
  df -B1 --output=avail "$ZIEL" | awk 'NR==2 {print $1}'
}

lade_aar

# Veröffentlichte Größen und, wo GitHub sie liefert, sha256.
# Whisper-Archive haben in der GitHub-API keinen Digest, deshalb nur die Größe.
# Whisper: GitHub-API liefert keinen Digest. Größe ist veröffentlicht.
# sha256 unten ist vom offiziellen Archiv berechnet (Größe wurde vorher geprüft).
lade_modell whisper-tiny \
  "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-whisper-tiny.tar.bz2" \
  116204861 "c46116994e539aa165266d96b325252728429c12535eb9d8b6a2b10f129e66b1"

lade_modell whisper-base \
  "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-whisper-base.tar.bz2" \
  207557382 "911b2083efd7c0dca2ac3b358b75222660dc09fb716d64fbfc417ba6c99ff3de"

lade_modell qwen3-asr-0.6b-int8 \
  "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-qwen3-asr-0.6B-int8-2026-03-25.tar.bz2" \
  878702423 "393f8a14e2f5fb96746aaab342997a40641001fbd5bf9592a080a8329178ee96"

frei="$(frei_bytes)"
if [[ "$frei" -lt 6000000000 ]]; then
  echo "Zu wenig freier Platz für Cohere ($frei Bytes, braucht etwa 6 GB)." >&2
  exit 1
fi

lade_modell cohere-transcribe-14lang-int8 \
  "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-cohere-transcribe-14-lang-int8-2026-04-01.tar.bz2" \
  1699791751 "bd582588d50685a795dcd2807ab77e11361b8312d96c53884682def45ab4206d"

echo "Fertig. Modelle unter $ZIEL"
