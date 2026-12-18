# Linux Lokales KI

**Ein kompletter KI-Arbeitsplatz auf dem eigenen PC:** Coding-Agent, Chat, Bilder, Video und Sprache. Ohne Cloud, alles nur auf `127.0.0.1`.

> **Stand: 10.12.2026.** Der Coding-Agent läuft jetzt mit **Inkling 2 Mini** über llama.cpp. Er löst 32 von 33 Coding-Aufgaben, das Qwen3.8 27B von vorher schaffte 22, und ist dabei gut viermal so schnell. Details stehen unter [Benchmarks](#benchmarks).

![KI-Arbeitsplatz — Systemstatus](docs/assets/readme/ki-arbeitsplatz-system.png)

Dieses Repo versioniert Apps, Skripte, Workflows, Patches, Benchmarks und Doku. Modellgewichte liegen absichtlich **nicht** in Git. Cursor auf demselben Rechner nutzt den Stack ebenfalls über localhost, also Bilder, Video und TTS (Beispiel: [`docs/cursor-agent-handoff/README.md`](docs/cursor-agent-handoff/README.md)).

## Neu

| Datum | Änderung |
|---|---|
| 17.12.2026 | Spracherkennung (Android): **Cohere Transcribe 2 Nano** erkennt deutsche und polnische Sätze fehlerfrei bei 0,63 GB RAM (altes Cohere 2,9 GB) ([Emulator-Test](apps/spracherkennung-android/emulator-ergebnisse/2026-12-17/ERGEBNIS.md)) |
| 15.12.2026 | Wan-Video mit **Sparse Attention** (sol-attn): 58 s statt 84 s, Qualität vergleichbar, noch nicht im Arbeitsplatz ([Test](benchmarks/wan-sparse-20261215/SUMMARY.md)) |
| 15.12.2026 | **llama.cpp b13304** für `local-coder`: Ausgabe +2–10 %, 300–500 MiB weniger VRAM, Coding unverändert. KV q8_0 bringt nichts ([Messung](benchmarks/llamacpp-b13304-20261215/SUMMARY.md)) |
| 15.12.2026 | **ACE Music V1 Flash** in ComfyUI: Spielmusik und Lieder (auch Deutsch), 44 s Musik in 39 s ([Test](benchmarks/ace-music-20261215/SUMMARY.md)) |
| 15.12.2026 | **ComfyUI 0.49.0** im Einsatz: Qwen-Image-Edit 66 s statt 98 s, neu nahtlose Texturen (Seamless Tiling) und ACE Music ([Upgrade](docs/COMFYUI_0_49_UPGRADE.md)) |
| 15.12.2026 | Getestet, nicht übernommen: **ZAYA1.5-8B** (Coding 23/33, langer Task 0/3) und **Bienenelfe-Mini** (Coding 22/33, GDScript 0/6, aber 250 t/s). `local-coder` bleibt Inkling ([ZAYA](benchmarks/zaya15-20261215/SUMMARY.md), [Bienenelfe](benchmarks/bienenelfe-20261215/SUMMARY.md)) |
| 15.12.2026 | Test-App **Spracherkennung für Android** (Sherpa-ONNX, offline): Qwen3-ASR 0.6B erkennt deutsche Sätze fehlerfrei, Einzelwörter scheitern bei allen Modellen ([App](apps/spracherkennung-android/README.md), [Emulator-Test](apps/spracherkennung-android/emulator-ergebnisse/ERGEBNIS.md)) |
| 10.12.2026 | **llama.cpp b13146** für `local-coder`: Ausgabe **+5–10 %**, VRAM gleich ([Messung](benchmarks/llamacpp-b13146-20261210/SUMMARY.md)) |
| 05.12.2026 | **Qwen Code 0.29.4** (alle Patches portiert) und **Ollama 0.40.21** ([Update](docs/UPDATE_2026-12-05.md)) |
| 05.12.2026 | Nachttest **Qwen4-35B-A3B gegen Inkling**: Qwen4 ist robuster, aber auf 16 GB rund dreimal langsamer. Inkling bleibt `local-coder` ([Auswertung](benchmarks/qwen4-20261204/SUMMARY.md)) |
| 03.12.2026 | **llama.cpp b12957** mit den Inkling-Fixes (#33504, #33507): Ausgabe **+11–13 %** ([Messung](benchmarks/llamacpp-b12953-20261203/SUMMARY.md)) |
| 02.12.2026 | Nachttest mit **drei Inkling-Quants** und neuen App-Aufgaben (Kanban-App, Präsentation). GSQ-RCO IQ3_S bleibt ([Auswertung](benchmarks/inkling-quants-20261202/SUMMARY.md)) |
| 01.12.2026 | `local-coder` mit `--fit on`: läuft auch, wenn der Desktop Grafikspeicher belegt |
| 30.11.2026 | Neue Rolle **`local-coder`** (Inkling 2 Mini, 128K Kontext) über llama.cpp und Tool-Adapter ([Doku](docs/LOCAL_CODER.md)) |
| 30.11.2026 | Qwen Code **0.29.1** mit eigenen Patches; KI-Arbeitsplatz wartet beim Start auf die Qwen-Oberfläche |
| 29.11.2026 | **ComfyUI 0.46.0** im Einsatz |

Ältere Einträge: [`docs/CHANGELOG.md`](docs/CHANGELOG.md).

## Was drin ist

| Baustein | Rolle | Port (localhost) |
|---|---|---:|
| **Qwen Code** | Coding-Agent (Dateien, Git, Builds, MCP-Tools) | `4170` |
| **local-coder** | Inkling 2 Mini über llama.cpp, mit Tool-Adapter davor, startet bei Bedarf | `11438` → `8095` |
| **Ollama** | weitere LLMs (`local-fast`, `local-quality`, `local-flint`, `local-vision`) | `11434` |
| **Open WebUI** | allgemeiner Chat (eigene Desktop-App) | `3000` |
| **ComfyUI** | Bild- und Video-Workflows (FLUX.2, Qwen-Image-2.1, Wan) | `8188` |
| **KI-Arbeitsplatz** | gemeinsame Oberfläche plus HTTP-API für Bilder, Bearbeitung, Video | `8790` |
| **KI-TTS (Piper)** | Offline-Sprache auf der CPU (DE/EN/PL/ES/FR/TR) | `8792` |
| **Spracherkennung (Android)** | Test-App, Erkennung auf dem Gerät mit Sherpa-ONNX (Qwen3-ASR, Cohere, Whisper) | – |
| **local-tools MCP** | Agent-Werkzeuge: Memory, Wissen, PDF, Browser, Desktop, Bilder, Video, MoE | `8765` |

Alles bindet nur an `127.0.0.1`. Es gibt kein LAN und keinen automatischen Cloud-Fallback. Text- und Bildmodelle teilen sich die GPU **nacheinander**, nie gleichzeitig: Vor einem Bildjob werden Ollama und `local-coder` entladen, ein untätiges ComfyUI wird beendet, wenn der Coder startet.

## Modelle

| Rolle | Modell | Quant / Größe | Kontext | Wofür |
|---|---|---|---:|---|
| **`local-coder`** (Standard im Agent) | Inkling 2 Mini (MoE) | GSQ-RCO IQ3_S, 11,4 GB | **131 072** | Python, agentisches Coding, lange Aufgaben |
| `local-fast` | Qwen3.5 9B | Q4_K_M, 6,6 GB | 32 768 | schnelle kleine Aufgaben, Compact |
| `local-quality` | Qwen3.8 27B | Q4_K_M, 17 GB | 65 536 | Review, Architektur, Godot/GDScript |
| `local-flint` | Flint 39,8B MoE (2,5B aktiv) | NVFP4, 22 GB | 32 768 | Vergleichsmodell, Zweitmeinung |
| `local-vision` | MiniCPM-V 4.7 1B | 1,8 GB | – | Bilder und PDFs prüfen |

**Bilder und Video** (ComfyUI, `/srv/ai/models/comfyui`):
- **FLUX.2 [klein] 4B** fp8: Text zu Bild
- **Qwen-Image-2.1**: Bildbearbeitung
- **Wan 2.2 TI2V 5B**: kurze Videos

## Benchmarks

Alle Tests laufen nachts im echten Workflow: Qwen Code als Agent, ein strenger Prüfer für Shell-Befehle und **versteckte Tests** außerhalb von `/home`, die der Agent nicht sehen kann. Skripte und Rohdaten liegen unter [`benchmarks/`](benchmarks/).

| | Qwen3.8 27B (`local-quality`) | Flint | **Inkling 2 Mini (`local-coder`)** |
|---|---:|---:|---:|
| Coding, 11 Aufgaben × 3 | 22/33 | 21/33 | **32/33** |
| Zeit für alle 33 Läufe | 77 min | 36 min | **18 min** |
| Langer Task (3 Dateien, 18 versteckte Tests) | 1/3 | 0/3 | **3/3** |
| Kanban-App + Präsentation von Grund auf | – | – | **5/6** |
| GDScript (Godot 4 nimmt das Skript an) | **5/6** | 4/6 | 3/6 |
| Ausgabe / Prompt einlesen (Tokens/s) | – / ~500 | – / ~900 | **~100–115 / ~2 300** |

- **Coding-Aufgaben:** zum Beispiel JSON-Patch, LRU-Cache mit TTL, Rate-Limiter, Lagerreservierung, Rechnungen aufteilen, Raumbuchung.
- **Langer Task:** eine Kolonie-Simulation über drei Dateien mit Lager, Bauen, Hunger, Moral sowie Speichern und Laden.
- **App-Aufgaben:** Die Kanban-App (Server und Frontend) und der Präsentations-Generator werden in einem echten Headless-Chromium angeklickt und geprüft.
- **Qwen und Flint** wurden am 8.11. gemessen, Inkling zwischen 29.11. und 3.12. Aufgaben und Prüfer waren gleich.
- Auswertungen:
  - [Inkling gegen Qwen und Flint](benchmarks/inkling-20261129/SUMMARY.md)
  - [drei Inkling-Quants](benchmarks/inkling-quants-20261202/SUMMARY.md)
  - [llama.cpp-Update](benchmarks/llamacpp-b12953-20261203/SUMMARY.md)
  - [Qwen4-35B-A3B gegen Inkling](benchmarks/qwen4-20261204/SUMMARY.md)
  - [llama.cpp b13146](benchmarks/llamacpp-b13146-20261210/SUMMARY.md)
  - [llama.cpp b13304 und KV q8_0](benchmarks/llamacpp-b13304-20261215/SUMMARY.md)

| Kanban-App (Inkling, von Grund auf gebaut) | Präsentation (Inkling-Generator) |
|---|---|
| ![Kanban](benchmarks/inkling-quants-20261202/screenshots/kanban-gsq-r1.png) | ![Folie](benchmarks/inkling-quants-20261202/screenshots/deck-gsq-r1-folie5.png) |

## Referenz-Hardware

| | |
|---|---|
| CPU | Intel Core i9-14900KF (24 Kerne / 32 Threads) |
| RAM | 32 GiB |
| GPU | NVIDIA GeForce **RTX 5080**, 16 GiB VRAM |
| OS | Nobara Linux 44 (KDE), Treiber 615.78 / CUDA 13.4 |
| Schneller Workspace | `/srv/ai` auf SATA-SSD (~1 TB, gemeinsam mit `/home`) |
| Archiv | `/mnt/ai-archive` (~1,4 TB) für Bilder, Backups, große Downloads |

**Zum Nachbauen empfohlen:**
- Linux mit aktuellem NVIDIA-Treiber;
- mindestens 16 GiB VRAM und 32 GiB RAM;
- genug SSD für die Modelle, etwa 100 GB plus Reserve.

## Versionen

| Komponente | Version |
|---|---|
| Qwen Code | **0.29.4** mit eigenen Patches (ToolSearch-MCP-Alias, Compact State Ledger, …) |
| llama.cpp | **b13304** (offizielles CUDA-Release, nur für `local-coder`) |
| Ollama | **0.40.21** |
| Open WebUI | **0.11.4** (Podman, festes Image-Tag) |
| ComfyUI | **0.49.0** |
| MCP `local-tools` | **1.8.0**, 34 Tools |
| TTS | Piper (CPU) hinter `ki-tts` |

## Screenshots & Beispiele

| Oberfläche / Ergebnis | |
|---|---|
| KI-Arbeitsplatz (Bilder) | ![Bilder](docs/assets/readme/ki-arbeitsplatz-bilder.png) |
| ComfyUI (Workflow-Ansicht) | ![ComfyUI](docs/assets/readme/comfyui.png) |
| FLUX.2 aus dem Arbeitsplatz | ![FLUX sample](docs/assets/readme/flux2-sample-result.png) |
| Qwen-Image-2.1 Bearbeitung | ![Edit](docs/assets/readme/qwen-image-21-edit-sample.png) |

## Architektur (kurz)

```text
Desktop / Cursor / Qwen
  ├─ Lokaler Chat ──► Open WebUI :3000 ──► Ollama :11434
  ├─ KI-Arbeitsplatz :8790
  │     ├─ Agent ──► Qwen Code :4170 ──┬─► local-coder :11438 (Tool-Adapter) ──► llama-server :8095 (Inkling)
  │     │                              ├─► Ollama :11434 (fast / quality)
  │     │                              └─► MCP local-tools :8765
  │     ├─ Bilder / Video ──► ComfyUI :8188 (erst nach dem Entladen der Textmodelle)
  │     └─ System ──► Status / VRAM / Ports
  └─ KI-TTS :8792 ──► Piper (CPU, kein GPU-Konflikt)
```

## Werkzeuge (localhost)

HTTP, nur `127.0.0.1` — Cursor, Open WebUI und der Qwen-Agent rufen dieselben Endpunkte:

| Werkzeug | Aufruf |
|---|---|
| Bild erzeugen | `POST http://127.0.0.1:8790/api/images/generate` |
| Bild ändern | `POST http://127.0.0.1:8790/api/images/edit` |
| Video | `POST http://127.0.0.1:8790/api/videos/generate` |
| Sprache (WAV) | `POST http://127.0.0.1:8792/api/tts/synthesize` JSON `text`, `lang` (`de` `en` `pl` `es` `fr` `tr`, max. 500 Zeichen). Status: `GET /api/tts/status` |

MCP `local-tools` (`:8765`) gruppiert dieselben Fähigkeiten plus Agent-Helfer:

- Bilder und Video: `generate_image`, `edit_image`, `generate_video`
- Gedächtnis und Wissen: `memory_*`, `knowledge_*`
- PDF: lesen, erzeugen, ändern, OCR, Vision-QA
- Browser und Desktop: eigener Agent-Browser und native Fenster, mit Sperren (kein Terminal, kein Passwort, kein Löschen)
- Zweitmeinung auf der CPU: `moe_consult` (kein zweites GPU-Modell parallel)

Open WebUI nutzt für Bilder das Tool `local_images` gegen den Arbeitsplatz, nicht ComfyUI direkt. Details: [`docs/OPEN_WEBUI_IMAGE_TOOLS.md`](docs/OPEN_WEBUI_IMAGE_TOOLS.md), [`docs/BROWSER_AGENT.md`](docs/BROWSER_AGENT.md), [`docs/DESKTOP_AGENT.md`](docs/DESKTOP_AGENT.md).

Startverhalten:

1. `ki-workplace` + `local-tools-mcp` starten mit der Benutzersitzung.
2. Qwen Code und ComfyUI starten **nur on-demand** (Tabs Agent / Bilder).
3. Beim Schließen des letzten KI-Fensters: Qwen/Comfy stoppen, Ollama entladen, GPU frei.

Details: [`docs/KI_ARBEITSPLATZ.md`](docs/KI_ARBEITSPLATZ.md).

## Tokenbudget & Lazy Tool Loading

Mit vielen MCP-Tools explodiert der erste Prompt, wenn alle JSON-Schemas eager geladen werden. Gemessen mit dem **Ollama-Tokenizer** (`POST /api/generate`, `raw: true`, Feld `prompt_eval_count`) — keine Zeichenschätzung.

Beleg: [`benchmarks/lazy-tool-budget-20260922/budget.json`](benchmarks/lazy-tool-budget-20260922/budget.json), Bericht: [`docs/QWEN_LAZY_TOOL_LOADING.md`](docs/QWEN_LAZY_TOOL_LOADING.md).

| Komponente | Tokens (ca.) |
|---|---:|
| alle 29 Tool-Schemas zusammen | **3102** |
| davon PDF-Gruppe | 1034 |
| Desktop-Gruppe | 645 |
| Browser-Gruppe | 568 |
| Image-Gruppe | 551 |
| Memory-Gruppe | 304 |
| `memory_load`-Ergebnis (Beispiel) | **4246** |
| Folge-Prompt mit allen Schemas eager | bis **17216** → Abbruch am 16K-Limit |
| Folge-Prompt mit Lazy Loading | typisch **~9,7k–9,8k** |

Lösung produktiv:

- `alwaysLoadTools: false` am MCP-Server `local-tools`
- Agent findet Tools über `tool_search` / `select:<kurzname>`, lädt Schema erst bei Bedarf
- Compact State Ledger hält die Kette nach Compact stabil ([`docs/QWEN_COMPACT_STATE_LEDGER.md`](docs/QWEN_COMPACT_STATE_LEDGER.md))

FAST bleibt bei **32K** Kontext, damit Tools + Nutzerauftrag im Fenster bleiben.

## Installation (Referenz-Setup)

> Die Deploy-Skripte schreiben User-systemd-Units und Desktop-Starter. Nur ausführen, wenn du weißt, dass Pfade wie `/srv/ai` und `/mnt/ai-archive` bei dir existieren — oder vorher anpassen.

### 1. Voraussetzungen

```bash
# NVIDIA-Treiber + CUDA-Runtime (Distro-üblich)
nvidia-smi

# Python 3.12+, Podman, git, curl
# Ollama offiziell:
# https://ollama.com/download
```

### 2. Verzeichnisse

```bash
sudo mkdir -p /srv/ai/{apps,models/ollama,models/comfyui,venvs,cache,workspaces}
# Archiv-HDD (Beispiel) nach /mnt/ai-archive mounten — Bilder & Backups
```

### 3. Ollama

```bash
# Models-Pfad auf die SSD legen (systemd drop-in), nur localhost:
# OLLAMA_HOST=127.0.0.1:11434
# OLLAMA_MODELS=/srv/ai/models/ollama

ollama pull qwen3.5:9b
ollama pull qwen3.8:27b

# Aliase mit festem Kontext — siehe config/modelfiles/
ollama create local-fast -f config/modelfiles/local-fast.Modelfile
# local-quality analog (QUALITY-Modelfile im gleichen Ordner / apply-Skripte)
```

Apply-Skripte für Context-Cutover:

```bash
./scripts/apply-local-fast-context.sh      # FAST → 32K
./scripts/apply-local-quality-64k.sh       # QUALITY → 64K (produktiv auf der Referenzmaschine)
```

### 4. Qwen Code

Offizielle Standalone-Installation nach `/srv/ai/apps/qwen-code` (siehe [Qwen Code](https://github.com/QwenLM/qwen-code)). Danach optionale Patches aus `patches/qwen-code/` und Skills:

```bash
./scripts/setup-qwen-skills.sh
# Docs: docs/QWEN_SKILLS.md
```

Erlaubte Provider sind nur `local-coder` (Standard), `local-fast` und `local-quality`, alle über localhost. Der KI-Arbeitsplatz blockiert einen Wechsel zu Cloud-Providern.

### 4b. local-coder (Inkling 2 Mini über llama.cpp)

```bash
# offizielles CUDA-Release nach /srv/ai/apps/llama.cpp-b13304/llama-b13304 entpacken (inkl. cudart)
# GGUF nach /srv/ai/models/gguf/inkling-2-mini/Inkling-2-Mini-GSQ-RCO-IQ3_S.gguf
./scripts/deploy-local-coder.sh   # Tool-Adapter :11438 + llama-server :8095 (Start bei Bedarf)
# Doku: docs/LOCAL_CODER.md
```

### 5. Open WebUI

```bash
# Podman Quadlet / Container, Bind 127.0.0.1:3000 → 8080
# Referenz-Image: ghcr.io/open-webui/open-webui:v0.11.4
# Daten unter /srv/ai (nicht auf die System-Root knallen)
```

### 6. ComfyUI + Bildmodelle

```bash
# Tree unter /srv/ai/apps/ComfyUI-0.49.0, venv /srv/ai/venvs/comfyui-0.49 (0.46.0 bleibt für Rollback)
# Modelle nach /srv/ai/models/comfyui (extra_model_paths.yaml)

# FLUX.2 [klein] / Qwen-Image-2.1 — Gewichte von Hugging Face / Comfy-Org
# (Links und Hashes in docs/QWEN_IMAGE_2_1_*.md, docs/COMFYUI_0_38_UPGRADE.md, docs/COMFYUI_0_46_UPGRADE.md und docs/COMFYUI_0_49_UPGRADE.md)

./scripts/download-qwen-image-21.sh   # wenn vorbereitet
```

ComfyUI hat **keinen** Dauer-Autostart — Start über den Bilder-Tab oder:

```bash
systemctl --user start comfyui.service   # Port 8188
```

### 7. KI-Arbeitsplatz + MCP

```bash
./scripts/deploy-local-tools-mcp.sh      # nach Bestätigung
./scripts/deploy-local-ui.sh             # nach Bestätigung — sichert vorher nach /mnt/ai-archive/backups/ki-ui/
```

### 8. Sprache (Piper, CPU)

Stimmen kommen von Hugging Face (`rhasspy/piper-voices`), Binary von den [Piper-Releases](https://github.com/rhasspy/piper/releases). Kein Cloud-TTS.

```bash
./scripts/install-piper-tts.sh
./scripts/deploy-ki-tts.sh
curl -s http://127.0.0.1:8792/api/tts/status
```

Health-Checks:

```bash
curl -s http://127.0.0.1:11434/api/version
curl -s http://127.0.0.1:8765/health
curl -s http://127.0.0.1:8790/ >/dev/null && echo workplace_ok
curl -s http://127.0.0.1:8792/api/tts/status
curl -s http://127.0.0.1:3000/api/version
```

Desktop: **KI-Arbeitsplatz** und **Lokaler Chat** (`.desktop` unter `apps/ki-workplace/desktop/`).

## Tests

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v \
  tests/test_ki_workplace.py \
  tests/test_local_tools_gateway.py \
  tests/test_agent_memory.py \
  tests/test_pdf_tools.py \
  tests/test_ki_tts.py
```

## Wichtige Docs

| Thema | Datei |
|---|---|
| Arbeitsplatz / Ports / Start | [`docs/KI_ARBEITSPLATZ.md`](docs/KI_ARBEITSPLATZ.md) |
| local-coder (Inkling, llama.cpp) | [`docs/LOCAL_CODER.md`](docs/LOCAL_CODER.md) |
| Benchmarks | [`benchmarks/`](benchmarks/) |
| Lazy Tools & Tokenmessung | [`docs/QWEN_LAZY_TOOL_LOADING.md`](docs/QWEN_LAZY_TOOL_LOADING.md) |
| Compact nach Tool-Ketten | [`docs/QWEN_COMPACT_STATE_LEDGER.md`](docs/QWEN_COMPACT_STATE_LEDGER.md) |
| Bild-Edit Qwen-Image-2.1 | [`docs/QWEN_IMAGE_2_1_EDIT.md`](docs/QWEN_IMAGE_2_1_EDIT.md) |
| Open-WebUI Bild-Tools | [`docs/OPEN_WEBUI_IMAGE_TOOLS.md`](docs/OPEN_WEBUI_IMAGE_TOOLS.md) |
| Cursor ↔ lokale Agenten (mg-games) | [`docs/cursor-agent-handoff/README.md`](docs/cursor-agent-handoff/README.md) |
| Browser-Agent | [`docs/BROWSER_AGENT.md`](docs/BROWSER_AGENT.md) |
| Desktop-Agent | [`docs/DESKTOP_AGENT.md`](docs/DESKTOP_AGENT.md) |
| Changelog / Bauphasen | [`docs/CHANGELOG.md`](docs/CHANGELOG.md) |

Dateien mit einem Datum im Namen sind das Protokoll von diesem Tag. Der aktuelle Stand steht in dieser README.

## Sicherheit & was nicht in Git liegt

- Keine API-Keys, keine `.env`, keine Modellgewichte (`*.gguf`, `*.safetensors`, …) — siehe [`.gitignore`](.gitignore)
- Dienste nur localhost; Agent-Shell ohne `--yolo`; Browser/Desktop-Tools mit Policy-Whitelist
- Persönliche ChatGPT-Handoffs und Firecrawl-Caches bleiben lokal

## Lizenz / Herkunft

Dieses Repo dokumentiert ein persönliches Homelab-Setup. Enthaltene Upstream-Projekte behalten ihre eigenen Lizenzen (Ollama, Qwen Code, ComfyUI, Open WebUI, Modellgewichte). Skripte und eigene Apps hier: nach Nutzung auf eigenes Risiko anpassen.
