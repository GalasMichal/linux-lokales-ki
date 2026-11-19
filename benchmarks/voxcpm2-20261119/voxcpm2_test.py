"""VoxCPM2 smoke: German/Polish voice design, NPC voices, cloning. Timing, RTF, peak VRAM per case."""
import json
import sys
import time
from pathlib import Path

import soundfile as sf
import torch
from voxcpm import VoxCPM

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
REF = Path(sys.argv[2])  # reference voice for cloning (German, ~18 s)

DE = (
    "Wusstest du, dass dein eigener Computer heute Bilder, Videos und sogar Stimmen erzeugen kann, ganz ohne Cloud? "
    "In diesem Video zeige ich dir, wie ein lokaler KI-Arbeitsplatz funktioniert. "
    "Schreib mir in die Kommentare, welches Thema ich als Nächstes automatisch erstellen soll!"
)
PL = (
    "Czy wiesz, że twój własny komputer potrafi dziś tworzyć obrazy, filmy, a nawet głosy, zupełnie bez chmury? "
    "Napisz w komentarzu, jaki temat mam przygotować następnym razem!"
)
NPC = "Na, Reisender? Drei Goldstücke für das Schwert, und keinen Kupferling weniger. Die Zombies vor dem Tor warten nicht auf Schnäppchenjäger!"
CASES = [
    ("design-de-energisch-maennlich", "Junger deutscher Mann, energisch und begeistert, schnelles Tempo, wie ein TikTok-Creator", DE, None),
    ("design-de-ruhig-weiblich", "Ruhige, warme deutsche Frauenstimme, klar und freundlich, wie eine Dokumentarsprecherin", DE, None),
    ("design-pl-kobieta", "Ciepły, przyjazny kobiecy głos, wyraźna polska wymowa", PL, None),
    ("npc-de-zwerg-haendler", "Alter, mürrischer Zwergenhändler mit tiefer, rauer Stimme, leicht genervt", NPC, None),
    ("clone-de", None, "Willkommen zurück in der Stadt. Deine Truppen sind bereit, und die Allianz wartet auf deinen Befehl.", REF),
    ("clone-pl-crosslingual", None, PL, REF),
]

t0 = time.time()
model = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False, device="cuda")
sr = model.tts_model.sample_rate
report = {"load_s": round(time.time() - t0, 1), "sample_rate": sr, "cases": []}
print(f"load {report['load_s']}s sr={sr}", flush=True)

for name, control, text, ref in CASES:
    torch.cuda.reset_peak_memory_stats()
    final = f"({control}){text}" if control else text
    t0 = time.time()
    wav = model.generate(text=final, reference_wav_path=str(ref) if ref else None, cfg_value=2.0, inference_timesteps=10)
    dt = time.time() - t0
    sf.write(OUT / f"voxcpm2-{name}.wav", wav, sr)
    audio_s = len(wav) / sr
    row = {"case": name, "audio_s": round(audio_s, 1), "gen_s": round(dt, 1), "rtf": round(dt / audio_s, 2), "peak_vram_gb": round(torch.cuda.max_memory_allocated() / 1e9, 1)}
    report["cases"].append(row)
    print(row, flush=True)

(OUT / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
