# Kandinsky ImageSR 2.0 fürs Märchenschloss (Test 1.12.2026)

**Kurz:** Ja, es lohnt sich. ImageSR macht unsere Bilder auf Tablet-Größe deutlich schärfer als Lanczos und hält den Stil (dicke Pflaumen-Kontur, flache Farben, Kawaii-Augen). Es ist schnell und passt in 8 GB VRAM. Empfehlung: **x2 mit Creativity 2**, für Räume x2 oder x4 und dann auf Zielgröße verkleinern.

Vergleichsseite: `compare.html` (lokal öffnen über `python3 -m http.server` in diesem Ordner, sonst fehlt die Messtabelle). Ausschnitte: `crops/`. Alle Bilder: `out/`. Messwerte: `out/measurements.json`.

## Aufbau

- Modell: `Kandinsky-ImageSR-2.0-x1-Q8_0.gguf` (4,24 GB; eine Datei für x1, x2 und x4) + FLUX.1-schnell-VAE (0,17 GB) + Configs, alle aus `kandinskylab/Kandinsky-ImageSR-2.0-GGUF`. SHA256 stimmt mit den LFS-Prüfsummen überein (`4e56a9da…`, `f5b59a26…`).
- Code: offizielles Wheel `kandinsky_image_sr-1.1.1` aus demselben HF-Repo (Lizenz MIT, VAE Apache 2.0).
- Eigene venv `/srv/ai/apps/imagesr-test/venv` (80 MB). Torch 2.13/CUDA 13 kommt **nur lesend** aus der ComfyUI-venv (per `.pth`). In der Live-venv wurde nichts installiert oder geändert. ComfyUI, Arbeitsplatz und Workflows sind unverändert.
- **Abweichung von der Download-Regel:** Das Wheel braucht ein paar kleine Python-Pakete, die es lokal nicht gab: `diffusers 0.43.0`, `accelerate 1.16.0`, `gguf 0.19.0`, `loguru`, `omegaconf`, `antlr4-python3-runtime` (zusammen einige MB, von PyPI, nur in die Test-venv). Ohne sie läuft der offizielle Code nicht. Kein Torch-Download.
- Skript: `scripts/run_sr.py` (Python-Runtime direkt, kein ComfyUI). Attention: Standard (PyTorch SDPA).
- Speicher: `/srv/ai/apps/imagesr-test/` 4,2 GB, dieser Ordner 139 MB. Auf `/` sind noch 50 GB frei.

## Ausgangslage im Spiel

- Unter `assets/` liegen **491 Bilder** (72 MB). Die genannten 212 sind vermutlich die 210 Puppen-Teile (`doll/`, 420×532) plus Kleinkram. Räume: 15× 1024×768, 23× 1024×512, 23× 768×384 (RGB). Figuren und Gegenstände: 200–750 px, fast alle mit Alpha.
- Laut Doku: logische Fläche 1920×1080, Räume gestaltet für 2400×1350, `@2x`-Atlanten für Tablets (1920×1200 bis 2560×1600), `@1x` für kleine Handys.
- Heute werden die 1024er-Räume also auf etwa das 2,3- bis 2,5-Fache gestreckt. Genau dafür ist x2 (bzw. x4 und dann runterrechnen) gedacht.

## Testbilder (Kopien)

2 Räume (`wardrobe`, `kitchen`), 2 Figuren (`fadenfein` mit Brille, `locke` mit Stacheln), 3 Gegenstände (`clock`, `bookshelf`, `paint-castle`), dazu ein **synthetisches Schrift-Testbild**, weil in den Assets keine Schrift vorkommt. Je Bild x2 und x4 mit Creativity 2 und 4, beim Kleiderzimmer zusätzlich x1 (nur verbessern). Vergleich jeweils Lanczos (Pillow).

## Messwerte (RTX 5080, Q8_0, Modell geladen in 3,6 s)

| Bild (Eingang) | x2 | x4 | VRAM (Torch) |
|---|---:|---:|---:|
| Raum 1024×768 | 6,2 s → 2048×1536 | 20,6 s → 4096×3072 | 7,8–7,9 GB |
| Figur ~390×520 | 2,2 s | 6,3 s | 7,7–7,8 GB |
| Gegenstand ~260–420 px | 1,1 s | 4,1–4,3 s | 7,7 GB |
| x1 Raum 1024×768 | 1,1 s (warm) | – | 7,7 GB |

- Ganze GPU im Peak: 11,5 GB, davon ~2,7 GB Desktop. ImageSR selbst also ~8 GB.
- Creativity ändert die Zeit nicht.
- **Hochrechnung für alle 491 Bilder:** x2 etwa **12–15 min**, x4 etwa **50 min**. Für 212 Bilder (Puppenteile) x2 etwa 4–5 min.

## Was ich gesehen habe

- **Schärfe:** Konturen werden sauber und gleichmäßig dick, Lanczos bleibt weich. Bei x4 ist der Unterschied sehr deutlich.
- **Gesichter und Augen:** Augen, Glanzpunkte und Brille bleiben richtig und werden klarer. Nichts verformt, keine fremden Details. Bei Creativity 4 kommen etwas mehr Glanz-Details in die Pupille, sonst kaum Unterschied zu 2.
- **Stil:** passt zum Spiel. Flächen bleiben flach, keine Foto-Textur, keine neuen Muster. Die Farben bleiben gleich.
- **Gittermuster / Kachelnähte:** keine gesehen, auch nicht bei Creativity 4 in großen Flächen (Schrankwand, Wände).
- **Kleine Schrift:** Echte Schrift bleibt korrekt, sogar 9 px (Umlaute, Zahlen, Häkchen). **Aber:** Was im Original schon unleserlich ist, wird zu erfundenen Zeichen. Beispiel: das Display am Kühlschrank zeigt nach SR „C6 7“. Bei Schildern oder Text im Bild also immer prüfen.
- **Transparenz:** Alpha geht nicht durch das Modell. So mache ich es: (1) transparente Pixel mit der Farbe der Nachbarn füllen („ausbluten“), damit keine hellen oder dunklen Säume entstehen, (2) nur RGB hochskalieren, (3) Alpha klassisch mit Lanczos hochskalieren und wieder anfügen. Ergebnis: keine Halos, die Randpixel sind sogar dunkler (sauberere Kontur) als bei Lanczos. Die Alpha-Kante selbst bleibt so weich bzw. leicht stufig wie im Original-Freisteller. Wer das besser will, müsste die Maske nach dem Hochskalieren neu schneiden (z. B. `tools/cutout.py` auf dem SR-Bild).
- **x1 (nur verbessern):** ändert wenig (mittlere Abweichung 3–5 von 255). Lohnt sich bei unseren sauberen FLUX-Bildern kaum.

## Speicherbedarf der Assets

Gemessen an den 7 Testbildern (PNG):

| | Größe | Faktor |
|---|---:|---:|
| Original | 2,8 MB | 1× |
| Lanczos x2 / ImageSR x2 | 7,5 / 11,7 MB | 2,7× / 4,2× |
| Lanczos x4 / ImageSR x4 | 19,8 / 37,4 MB | 7,1× / 13,4× |
| ImageSR x2 als WebP q90 | 1,1 MB | 0,4× |

Für alle Assets: x2 als PNG etwa 300 MB, als WebP q90 (so plant es die Asset-Pipeline für Flächenbilder) eher **30–40 MB**. Für die APK unbedingt WebP nehmen, PNG nur als Arbeitskopie.

## Grenzen

- Erfindet Details, wo das Original verwaschen ist (Mini-Schrift, Mini-Symbole).
- Alpha wird nicht verbessert, nur mitgezogen.
- Braucht die GPU exklusiv (~8 GB). Nicht parallel mit Flux/Qwen-Edit, Ollama-QUALITY oder local-coder, und nie, während der Emulator läuft.
- 16-GB-Karte: x4 von 1024er-Bildern läuft in Kacheln, ging problemlos.

## Wie man es dauerhaft einbinden würde (nur Vorschlag, nichts eingebunden)

1. **Empfohlen: Skript in der Asset-Pipeline des Spiels**, z. B. `tools/upscale.py` im Märchenschloss, das die venv unter `/srv/ai/apps/imagesr-test` (später umbenennen, z. B. `/srv/ai/apps/imagesr`) aufruft. Ablauf: Original → ausbluten → ImageSR x2 C2 → Alpha anfügen → auf Atlas-Zielgröße (`@2x`) verkleinern → WebP. Vorher wie alle GPU-Jobs `POST /api/gpu/cleanup` und danach die GPU wieder freigeben. Ergebnis als neue `@2x`-Stufe, die 1024er-Originale bleiben Quelle.
2. **Alternativ: eigener Workflow im KI-Arbeitsplatz** (`/api/images/upscale`). Dafür müsste der ComfyUI-Node `kandinsky-imagesr` in die Live-ComfyUI. Der Node zieht das Paket per `git+https` und will `diffusers` usw. in der Live-venv. Das wäre eine Änderung an der Live-Umgebung und vorher einen eigenen Test wert. Lohnt sich erst, wenn du auch einzelne Bilder per Klick hochskalieren willst.

Einstellung: **x2, Creativity 2** (für Räume: x4, C2 → auf 2400×1350 bzw. 2560 Breite verkleinern, wenn es sehr scharf sein soll; sonst x2 reicht). Creativity 4 bringt bei unserem Stil keinen sichtbaren Vorteil und erfindet eher Kleinkram.

## Aufräumen

Test-Prozesse beendet (`imagesr-test`, Wächter), GPU frei (2,9 GB = Desktop). ComfyUI nicht gestartet. Liegen bleiben: `/srv/ai/apps/imagesr-test/` (Modelle 4,2 GB, venv 80 MB, Wheel) und dieser Ordner (139 MB).
