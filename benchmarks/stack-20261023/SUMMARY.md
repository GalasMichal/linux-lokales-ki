# Stack-Update + Zusatzmodelle — 2026-10-23

## Hardware
RTX 5080 16 GB, 32 GB RAM, Override SHA `7fb44d5f…` unverändert.

## 1) Ollama 0.40.3 → 0.40.9
- **Ergebnis:** OK
- **Backup:** `/mnt/ai-archive/backups/runtime-update-pending/ollama/live-before-0.40.9-20261023-084022`
- **Rollback:** `scripts/rollback-ollama.sh` mit obigem Pfad
- **Skript:** `scripts/upgrade-ollama-0.40.9.sh`

## 2) Qwen 0.24.7 Patches
- `scripts/apply-qwen-toolsearch-mcp-alias-patch.sh --check` → **OK**

## 3) Produktiv-Aliase (Smoke)
| Alias | num_ctx | Kurztest |
|-------|---------|----------|
| local-fast | 32768 | eval ~123 tok/s (kurzer Prompt) |
| local-quality | 65536 | eval ~5,3 tok/s (nach Load) |

## 4) MiniCPM-V — local-vision (Zusatz)
- Pull `openbmb/minicpm-v4.7:1b` → OK (auf 0.40.9, Projektor `minicpmv4_7` **lädt**)
- Vision-Smoke (example.png): **OK**, ~38 s, 100 % GPU, ctx 8192
- Alias **`local-vision`** (`config/modelfiles/local-vision.Modelfile`, num_ctx 16384)
- **Später:** optional `35b-a3b` für schwere PDF/OCR (nicht heute Nacht gezogen)

## 5) Flint — local-flint (Zusatz, drittes Modell)
- **Unsloth IQ3** von HF: Download instabil (~100–200 KB/s, Abbruch)
- **Offiziell `flint` (NVFP4 ~22 GB):** Pull läuft per `scripts/finish-flint-after-pull.sh` (Hintergrund, Log `/tmp/flint-overnight-pull.log`)
- Nach Abschluss: `local-flint` anlegen + Kurz-Bench vs. `local-fast`
- **Rolle:** schneller Coding-MoE-Zusatz; **`local-quality` bleibt Haupt-Coding**

## Dateien neu
- `scripts/upgrade-ollama-0.40.9.sh`
- `scripts/finish-flint-after-pull.sh`
- `config/modelfiles/local-flint.Modelfile`
- `config/modelfiles/local-vision.Modelfile`

## Flint (automatisch nach Pull 2026-10-23T09:35:57+02:00)
- Alias `local-flint` aus `flint` (NVFP4, num_ctx 32768)
- Kurzvergleich mit local-fast im Log: /tmp/flint-overnight-pull.log
  NAME                  ID              SIZE     PROCESSOR         CONTEXT    RUNNER      UNTIL              
  local-flint:latest    02e4b9906ea7    13 GB    8%/92% CPU/GPU    32768      llamacpp    4 minutes from now    
