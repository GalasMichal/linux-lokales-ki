# MiniCPM-V 4.7 Ladetest — 2026-10-13

## Ziel
Ollama-Update + prüfen, ob `openbmb/minicpm-v4.7` (Vision/OCR) lokal lädt und ein Bild verarbeitet. Qwen-Patches und Aliase unverändert lassen.

## Hardware / Kontext
- RTX 5080 16 GB VRAM, 32 GB RAM
- Override unverändert (SHA `7fb44d5f…`)
- `local-quality` num_ctx 65536, `local-fast` 32k

## Durchführung

| Schritt | Ergebnis |
|--------|----------|
| Ollama **0.35.1 → 0.40.3** stable | OK, Backup `…/live-before-0.40.3-20261013-113105` |
| Qwen 0.24.7 Patch-Check (`--check`) | OK (ToolSearch, Registry, Git-Omit) |
| `local-fast` Smoke | OK (~107 tok/s eval in Kurztest) |
| Pull `openbmb/minicpm-v4.7:1b` (~1,8 GB) | OK |
| Vision-Chat (PNG, `/api/chat`) auf **0.40.3** | **FAIL** HTTP 500 |
| Ollama **0.40.4-rc1** (MiniCPM erneut) | Vision **FAIL** (gleicher Fehler) |
| Rollback Runtime → **0.40.3** stable | OK, Backup RC `…/live-before-0.40.4-rc1-20261013-113536` |
| `ollama rm openbmb/minicpm-v4.7:1b` | Gewichte entfernt |
| Pull `35b-a3b` | **Abgebrochen** nach 1b-FAIL (~wenige % von 21 GB) |

## Fehler (entscheidend)
```
clip_init: … unknown projector type: minicpmv4_7
```
Der Multimodal-Projektor ist in Ollama **0.40.3** und **0.40.4-rc1** noch nicht implementiert — trotz verfügbarem Ollama-Tag und llama.cpp-Merge (10.10.) upstream.

## Produktiv-Stand nach Test
- **Ollama: 0.40.3** (Upgrade von 0.35.1 bleibt)
- **Qwen / Aliase:** unverändert, Patches verifiziert
- **MiniCPM:** nicht nutzbar bis Ollama-Release mit `minicpmv4_7`-Support
- **PDF/Bild-Vision:** weiter `local-quality` (`pdf_vision_qa`)

## Rollback Ollama (falls 0.40.3 Probleme macht)
```bash
scripts/rollback-ollama.sh /mnt/ai-archive/backups/runtime-update-pending/ollama/live-before-0.40.3-20261013-113105
```

## Nächster Schritt (optional)
Bei Ollama **> 0.40.4 stable** Release Notes auf MiniCPM-V / `minicpmv4_7` prüfen, dann nur `1b`-Vision-Smoke wiederholen bevor `35b-a3b` gezogen wird.
