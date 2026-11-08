# Medien-Nachttest 08./09.11.2026 — Stimme, Bild, Video, Shorts

RTX 5080 16 GB, 32 GB RAM. GPU-Aufgaben laufen strikt nacheinander. Vor und nach jedem Block wird der GPU-Speicher über `/api/gpu/cleanup` geleert. Rohlog: `chain.log`, `short-run2.log`.

## Stimme

| Engine | Ergebnis | Tempo | VRAM |
|---|---|---|---|
| Piper Thorsten (Repo-`ki-tts`, neue Route `/v1/audio/speech`) | 15 s Sprache | < 1 s (CPU) | 0 |
| Qwen3-TTS 1.7B VoiceDesign „energisch-männlich“ (lag schon im Cache) | 15,5 s Audio | 27 s (RTF 1,77, inkl. Aufwärmen) | 4,7 GB |
| Qwen3-TTS „ruhig-weiblich“ | 18,2 s Audio | 10 s (RTF 0,57) | 4,8 GB |

Hörproben: `audio/piper-thorsten.wav`, `audio/qwen3tts-*.wav`. Bitte anhören. Qwen3-TTS kann eine Stimme aus einer Beschreibung erzeugen, damit bekommt jedes Video eine passende Sprecherstimme. Piper ist schneller und gleichmäßiger, klingt aber monoton. Qwen3-TTS ist noch nicht in `make_short.py` eingebaut (Entscheidung C1).

## Bild (FLUX über KI-Arbeitsplatz, ausgerollte Version)

| Größe | Zeit |
|---|---:|
| 768×1024 | 67 s (inkl. Laden) |
| 1024×1024 | 63 s |
| 768×1344 (9:16) | abgelehnt: die ausgerollte Version erlaubt nur 512/768/1024. Im Repo ist das freigeschaltet, aber nicht ausgerollt (A4). Das Skript fällt auf 768×1024 zurück und schneidet auf 9:16 zu. |

Im Short: 11 Bilder in 482 s (≈ 44 s pro Bild).

## Video (Wan 2.2 TI2V 5B)

Ein Clip hat 81 Frames (≈ 3,4 s) bei 704×1280 und braucht **200–214 s**. 60 s komplett als Wan-Video wären also ≈ 60 min. Deshalb mischt die Pipeline: Wan-Clips für die ersten N Szenen (Hook) und für den Rest Standbilder mit Ken-Burns-Zoom.

## 60-s-Short (`apps/short-video/make_short.py`)

| Lauf | Länge | Gesamtzeit | Problem |
|---|---:|---:|---|
| 1 | 32 s | 18 min | `local-fast` schrieb zu kurze Sprechertexte und siezte |
| 2 (Storyboard-Fix: Wörter pro Szene, Längenprüfung + Nachforderung, Du-Form) | **67 s** | **15,6 min** | — |

Lauf 2: Storyboard 10 s, Stimme 3 s, Bilder 482 s, 2 Clips 414 s, ffmpeg 28 s. Ergebnis 1080×1920, H.264/AAC, große Untertitel (3 Wörter, Großbuchstaben), Hook am Anfang, Kommentar-Aufforderung am Ende.
Datei: `/mnt/ai-archive/ki-videos/shorts/20261109-004023/short.mp4`.

Beobachtungen aus den Frames: Die Bilder sind gut und filmisch. FLUX malt manchmal Pseudo-Schrift in Handy-Screens. Die Untertitel sind gut lesbar.

## Was geht und was nicht

- **60 s und länger: ja**, über Szenen-Verkettung. Die Länge begrenzt nur die Renderzeit: ≈ 15 min pro Minute Video mit 2 Clips, oder ≈ 9 min nur mit Standbildern. 3–5 min für YouTube wären ≈ 45–75 min Rechenzeit, gut als Nachtjob.
- **Durchgehendes KI-Video über 60 s in einem Stück: nein**, nicht auf 16 GB. Kandidaten zum Ausprobieren: LTX-2.3 und SkyReels-V2 (Downloads → Entscheidung C3).
- **Verbesserungen ohne Download:** Whisper-small (im Cache) für wortgenaue Untertitel-Timings. Qwen3-TTS als Sprecher. Hochformat-Bilder ausrollen (spart den Zuschnitt). Ein Negativ-Prompt bzw. „blank screen“ gegen Fake-Schrift.
- **Interaktiv:** siehe Entscheidungsdatei Abschnitt D (Kommentar-CTA eingebaut; Quiz/A-B-Serien als Vorlagen möglich).
