# VoxCPM2 Stimmentest — 19.11.2026

VoxCPM2 (OpenBMB, 2B, Apache 2.0, 48 kHz) in eigener venv `/srv/ai/venvs/voxcpm` (Python 3.13, Torch 2.13 cu130, `voxcpm` von PyPI, 6,3 GB). Gewichte im HF-Cache `/srv/ai/cache/huggingface` (4,7 GB). Denoiser (ModelScope) nicht geladen. Kein Dienst, nichts an Produktion geändert.

Skripte: `voxcpm2_test.py` (Proben), `asr_check.py` (Verständlichkeit per Whisper-small). Proben: `audio/`.

## Geschwindigkeit und VRAM (RTX 5080)

| Probe | Audio | Rechenzeit | RTF | Peak-VRAM |
|---|---:|---:|---:|---:|
| Design DE „energisch, männlich“ | 13,1 s | 5,6 s | 0,43 | 5,9 GB |
| Design DE „ruhig, weiblich“ | 15,2 s | 4,7 s | 0,31 | 6,0 GB |
| Design PL „ciepły kobiecy głos“ | 11,0 s | 3,4 s | 0,31 | 5,9 GB |
| NPC DE „alter, mürrischer Zwergenhändler“ | 8,3 s | 2,6 s | 0,31 | 5,8 GB |
| Klon DE (Referenz: Qwen3-TTS-Frauenstimme) | 6,2 s | 3,5 s | 0,56 | 6,3 GB |
| Klon PL (gleiche deutsche Referenz) | 11,0 s | 3,5 s | 0,32 | 6,5 GB |

Laden beim ersten Mal 220 s (inkl. Download); `torch.compile` ist an. Zum Vergleich Qwen3-TTS 1.7B (08.11.): RTF 0,57–1,77, 4,7 GB.

## Verständlichkeit (Whisper-small, Wortfehlerrate)

| Engine | WER |
|---|---:|
| VoxCPM2, alle 6 Proben (DE + PL, Design + Klon) | **0 %** |
| Qwen3-TTS (2 Proben DE) | 2,4 % |
| Piper Thorsten | 4,8 % („Clude“ statt Cloud) |

WER prüft nur die Aussprache, nicht Klang, Emotion oder Ähnlichkeit der geklonten Stimme. Das muss Mike anhören.

## Bewertung

VoxCPM2 ist schneller als Qwen3-TTS (≈ 3× Echtzeit), spricht Deutsch und Polnisch fehlerfrei verständlich und kann Stimmdesign und Klonen in einem Modell, auch sprachübergreifend (deutsche Referenz → polnischer Text). Kandidat als Sprecher-Backend für `apps/short-video/make_short.py` und für NPC-Stimmen. Offen: Höreindruck, Ähnlichkeit der Klone, Lizenzhinweis der Card (KI-Inhalte kennzeichnen, keine Identitätstäuschung).
