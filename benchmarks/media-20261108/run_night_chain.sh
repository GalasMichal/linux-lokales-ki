#!/usr/bin/env bash
# Nacht 08./09.11.2026: GPU-Aufgaben strikt nacheinander. Erst Flint-Coding (11 Aufgaben), dann Medien.
set -uo pipefail
REPO='/home/mike/Projects/Linux Lokales KI'
OUT="$REPO/benchmarks/media-20261108"
SCRATCH="${SCRATCH:?SCRATCH dir required}"
LOG="$OUT/chain.log"
exec >>"$LOG" 2>&1
step() { echo; echo "=== $1 $(date -Iseconds) ==="; }

step "flint-final11"
ONLY_VARIANT=flint-final11 "$REPO/benchmarks/run_flint_realistic.sh"; echo "rc=$?"

step "gpu cleanup"
curl -s -m 60 -X POST http://127.0.0.1:8790/api/gpu/cleanup; echo
nvidia-smi --query-gpu=memory.used --format=csv,noheader

step "qwen3-tts"
/srv/ai/venvs/qwen-tts/bin/python "$SCRATCH/qwen_tts_test.py" "$OUT/audio" 2>&1 | grep -v -i warn | tail -8

step "piper reference (repo ki-tts on 8792)"
python3 -I "$REPO/apps/ki-tts/server.py" >"$OUT/ki-tts.log" 2>&1 &
TTS_PID=$!
sleep 2
mkdir -p "$OUT/audio"
TEXT='Wusstest du, dass dein eigener Computer heute Bilder, Videos und sogar Stimmen erzeugen kann, ganz ohne Cloud? In diesem Video zeige ich dir, wie ein lokaler KI-Arbeitsplatz funktioniert. Schreib mir in die Kommentare, welches Thema ich als Nächstes automatisch erstellen soll!'
curl -s -o "$OUT/audio/piper-thorsten.wav" http://127.0.0.1:8792/v1/audio/speech -H 'Content-Type: application/json' \
  -d "$(jq -n --arg t "$TEXT" '{input:$t,voice:"de",response_format:"wav"}')"
ls -la "$OUT/audio"

step "image + clip timing"
for size in "768 1024" "1024 1024" "768 1344"; do
  read -r w h <<<"$size"
  /usr/bin/time -f "image ${w}x${h}: %e s" curl -s -m 600 http://127.0.0.1:8790/api/images/generate -H 'Content-Type: application/json' \
    -d "{\"prompt\":\"a cozy desk with a glowing computer at night, cinematic\",\"width\":$w,\"height\":$h,\"seed\":11}" | head -c 300; echo
done

step "60s short"
cd "$REPO"
/usr/bin/time -f "short total: %e s" python3 -I apps/short-video/make_short.py \
  --topic "Wie ein lokaler KI-PC Bilder, Videos und Stimmen ohne Cloud erzeugt – und warum das für Datenschutz wichtig ist" \
  --seconds 60 --clips 2 --out "/mnt/ai-archive/ki-videos/shorts"
kill "$TTS_PID" 2>/dev/null

step "final cleanup"
curl -s -m 60 -X POST http://127.0.0.1:8790/api/gpu/cleanup; echo
nvidia-smi --query-gpu=memory.used --format=csv,noheader
echo "=== CHAIN DONE $(date -Iseconds) ==="
