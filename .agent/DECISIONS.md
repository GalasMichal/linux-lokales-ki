# Decisions

Append-only. To change a decision, add a new dated entry that supersedes the old one.

## 2026-09-15 — Persistent memory is `.agent/`, not Qwen auto-memory

Qwen `enableManagedAutoMemory` stays false. Managed files under `~/.qwen/projects/` are not the project source of truth. Compact markdown under `.agent/` is loaded via `memory_load` / `read_file` and updated via `memory_update`. DECISIONS.md is append-only; replacements snapshot the previous file into `.agent/history/`.

## 2026-09-15 — PDF tools extend existing local-tools MCP

No second MCP server. Tools are registered on `apps/local-tools` next to `generate_image`. Path access is limited to `/home/mike/Projects`, `/srv/ai/workspaces`, `/mnt/ai-archive`, and temp dirs.

## 2026-09-15 — Large PDF text edits recreate the document

In-place replace is only for small search/replace. Large rewrites go text → new PDF (ReportLab) or text → LibreOffice headless → PDF. Original layout is not reconstructed.

## 2026-09-15 — PDF Python libs via user site, CLIs via extracted Fedora RPMs

sudo was not available. PyMuPDF, pikepdf, reportlab, ocrmypdf installed with `pip install --user`. `tesseract` and `qpdf` binaries extracted from Fedora RPMs into `~/.local/bin` because `libtesseract` and `qpdf-libs` were already on the system. Poppler and LibreOffice were already installed.

## 2026-09-15 — Live MCP keeps trust:false; non-interactive agent cannot confirm MCP

Deployed `local-tools` 1.1.0. `trust: false` and `approvalMode: default` stay. Qwen `-p` correctly selected `memory_load`/`pdf_create` then got permission declined. Live proof is the MCP Python client. Do not set `--yolo` or `trust: true` to force headless MCP.

## 2026-09-15 — MCP PrivateTmp and PYTHONPATH

systemd `PrivateTmp=true` hides host `/tmp` from the service. PDF outputs go under the workspace (`.agent/tmp/`) or `/srv/ai/workspaces`. `PYTHONPATH` must include user-site and Fedora system site-packages so pikepdf/ocrmypdf import in the MCP venv.

## 2026-09-15 — No Ollama/Qwen runtime bump in this phase

Ollama stays 0.32.14: `/usr/local/bin/ollama` is root-owned; sudo password required. Qwen Code stays 0.21.15: ToolSearch/Git-omit patches are version-pinned. Latest stables verified 2026-09-15: Ollama v0.34.0, Qwen Code v0.23.4. Existing models are not replaced before the model benchmark.

## 2026-09-15 evening — Ollama 0.34.0 and Qwen 0.23.4 after KDE sudo

Ollama updated 0.32.14 → 0.34.0 without changing the systemd drop-in. Cursor cannot show a sudo password prompt; KDE `kdialog` via `SUDO_ASKPASS` is the local path. Qwen Code updated 0.21.15 → 0.23.4. Stock 0.23.4 still needs ToolSearch MCP short-name, registry resolver, and git-snapshot omit (now in `chunk-NXUZFW3G.js`). `trust: false` and `approvalMode: default` stay.

## 2026-09-15 evening — Do not auto-replace FAST/QUALITY after Fable bench

Additive tags `qwen3.8:27b` and `qwen3.6:27b-coding` plus 8K aliases `bench-qwen38-27b-8k` / `bench-qwen36-coding-8k`. Benchmark winner for QUALITY/coding/agent is Qwen3.8 27B 8K. FAST stays `local-fast` (9B, 32K, 100% GPU). `local-quality` is not retargeted until an explicit go-ahead.

## 2026-09-15 evening — QUALITY alias is qwen3.8:27b / 8192

Explicit go-ahead. `local-quality` rebuilt FROM `qwen3.8:27b` with `num_ctx 8192`. Same sampling parameters as before. FAST stays `local-fast`. Parents and bench aliases kept. Rollback: `scripts/rollback-local-quality-qwen36.sh`. Interactive Qwen-serve Memory/PDF E2E did not complete: 90 s of thought chunks, zero MCP tool calls. Smoke via Ollama `/api/chat` did emit `memory_load`.

## 2026-09-15 evening — QUALITY tool-call failure is 8k overflow, not missing MCP

Wire capture of `qwen serve` → Ollama `/v1/chat/completions` showed 44 tools including `mcp__local-tools__memory_load`. `think=false` reached Ollama but `/v1` ignores it for this model; `reasoning_effort=none` is the flag that disables thinking. When the tokenized request exceeds 8192, Ollama snaps `prompt_eval` to 4098 and the model emits thoughts/text instead of MCP calls. FAST 32k holds the same 44-tool prompt. Config-only fix: empty eager list, disable unused builtins (kills the ToolSearch catalog), disable user/bundled skills in Serve, Quality extra_body `reasoning_effort=none`. No 0.23.4 patch. `trust: false` and `approvalMode: default` stay. Do not raise QUALITY context in this phase. Do not implement Vision-QA yet.

## 2026-09-15 evening — Permission vote option is proceed_once

Qwen Serve ACP permission options use `proceed_once`, not `allow`. Voting `allow` returns 400. Interactive E2E must vote `{outcome:{outcome:"selected",optionId:"proceed_once"}}`.

## 2026-09-15 evening — QUALITY MCP E2E uses isolated short sessions

A single mega-prompt or long same-session history overflows 8k again even after the config fix. The passing E2E is five isolated `qwen serve` sessions with one MCP call each, votes `proceed_once`, cancel leftover essay only after tool status `completed`. Default model stays `local-fast`. Vision-QA is the next phase and is not implemented here.

## 2026-09-15 evening — PDF Vision-QA uses local-quality over Ollama /api/chat

No extra model pull. `pdf_vision_qa` on existing `local-tools` talks to `127.0.0.1:11434/api/chat` with `local-quality`, structured JSON, `think: false`. It does not go through Qwen Serve. Technical `qa_pdf` stays; vision is optional after final/layout-critical PDFs. Max two automatic correction loops. `trust: false`, no YOLO. Serve-side `pdf_create`/`pdf_render` remain 8k-sensitive; vision itself is a compact image+schema call.

## 2026-09-15T21:04:55.930562+02:00 — QUALITY MCP E2E short sessions

2026-09-15 — QUALITY E2E used short isolated sessions so 8k still sees MCP tools.

## 2026-09-15T21:06:02.199539+02:00 — QUALITY MCP E2E short sessions

2026-09-15 — QUALITY E2E used short isolated sessions so 8k still sees MCP tools.

## 2026-09-16T17:54:16.406108+02:00 — 16k QUALITY agent E2E

2026-09-16 — 16k agent E2E used bench-qwen38-27b-16k; local-quality stayed 8192.

## 2026-09-16 — QUALITY stays 8k; 16k is the next explicit cutover

Additive aliases `bench-qwen38-27b-16k` and `bench-qwen38-27b-32k` from `qwen3.8:27b`. Productive `local-quality` remains 8192. 16k single-session Serve E2E passed (Memory+PDF+Vision, `proceed_once`). 32k loads and holds the historic 44-tool dump (29653 tokens) but is slower (~10 tok/s, 41% CPU offload). Do not auto-switch. Next go-ahead should be a 16k `local-quality` cutover, not 32k and not prompt-shrink-only. Default model stays `local-fast`. `trust: false`.

## 2026-09-16T21:04:57.932864+02:00 — QUALITY 16k productive cutover

2026-09-16 — local-quality is qwen3.8:27b / 16384 after explicit cutover. FAST stays 32k. 32k QUALITY not productive.

## 2026-09-16 evening — Productive QUALITY context is 16384

Explicit go-ahead. `local-quality` rebuilt FROM `qwen3.8:27b` with `num_ctx 16384`. Qwen `contextWindowSize` 16384. FAST stays `local-fast` 32768 and remains the default. Apply `scripts/apply-local-quality-16k.sh`. Rollback `scripts/rollback-local-quality-16k.sh` restores 8k and forces `model.name=local-fast`. Single-session Serve E2E PASS with `proceed_once`. 32k stays bench-only. `trust: false`. No YOLO.

## 2026-09-16T22:22:58.642831+02:00 — QUALITY 16k A/B-Kontrolltest Variante B erfolgreich

2026-09-16: QUALITY 16k A/B-Kontrolltest (Variante B) nach Cutover erfolgreich abgelegt. memory_load, pdf_create und pdf_read liefen fehlerfrei; PDF-Erstellung, QA und Textausgabe stimmen überein.

## 2026-09-16T22:28:38.396240+02:00 — 2026-09-16 — Variante-D KONTROLLtest OK

QUALITY 16k A/B-Kontrolltest Variante D erfolgreich

## 2026-09-16T22:36:56.354764+02:00 — QUALITY essay-control fix

2026-09-16 — QUALITY agent tool-chain uses compact memory_load, Concise output style, and skipStartupContext. max_tokens output cap was tested and reverted because it truncated pdf_create. FAST stays 32k default.

## 2026-09-16T22:42:24.440158+02:00 — QUALITY essay-control fix

Compact memory_load plus Concise style and skipStartupContext. max_tokens cap reverted. FAST stays default.

## 2026-09-16T23:04:22.737207+02:00 — QUALITY hidden-gen compact fix

Hidden post-tool tokens were Qwen auto-compact analysis, not a bug in the tool chain. context.autoCompactThreshold=0.95 with compactionModel=local-fast absorbs them; no global max_tokens cap is set (which would truncate pdf_create). FAST stays the default model; QUALITY runs vision via local-quality without pulling extra weights. E2E sequence validated: all 6 tools in order succeed, memory_update terminates the chain.

## 2026-09-21T10:16:41.186915+02:00 — QUALITY hidden-gen compact fix

Hidden post-tool tokens were Qwen auto-compact analysis. context.autoCompactThreshold=0.95 and compactionModel=local-fast. No global max_tokens. FAST stays default.

## 2026-09-21T11:00:37.367373+02:00 — A01-A14 acceptance 2026-09-21

Acceptance matrix A01-A14 executed against live stack. No new features.

## 2026-09-21T11:02:12.967782+02:00 — A01-A14 acceptance 2026-09-21

Acceptance matrix A01-A14 executed against live stack. No new features.

## 2026-09-21T11:07:54.532900+02:00 — A01-A14 QUALITY E2E 2026-09-21

A01-A14 acceptance ran a full QUALITY agent chain after the MCP boot-cycle fix. No YOLO. FAST stays default.

## 2026-09-21 — MCP starts independently of KI-Arbeitsplatz

`ki-workplace After=default.target` plus `local-tools-mcp After/Wants=ki-workplace` created a systemd ordering cycle. Boot deleted the MCP start job. Fix: both units `After=network.target`, MCP no longer Wants the workplace. Qwen Serve and ComfyUI stay disabled/demand. Hardening directives unchanged. Apply `scripts/apply-mcp-independent-boot.sh`. Rollback from `/mnt/ai-archive/backups/mcp-boot-cycle/20260921-105949`. Reboot proof still manual.

## 2026-09-21T12:28:49.734457+02:00 — Qwen 0.24.2 QUALITY E2E 2026-09-21

Runtime update installed Qwen Code 0.24.2 with the three host patches. Ollama stays 0.34.2. No YOLO. FAST stays default.

## 2026-09-21T12:32:34.689674+02:00 — decision

Runtime update installed Qwen Code 0.24.2 with the three host patches. Ollama stays 0.34.2. No YOLO. FAST stays default.

## 2026-09-21 — Runtime-Update Ollama 0.34.2 and Qwen 0.24.2

Official stables only: Ollama v0.34.2 (skip v0.34.3-rc1), Qwen Code v0.24.2 (skip treating 0.24.1 as current). systemd drop-in unchanged. Stock 0.24.2 still needs ToolSearch MCP short-name, registry resolver, and git-snapshot omit under `patches/qwen-code/0.24.2/`. Keep `/srv/ai/apps/qwen-code/lib/qwen-code.0.23.4`. Qwen rollback does not revert Ollama. `trust: false`, `approvalMode: default`, FAST default, QUALITY 16384. Compact stays 0.95 / local-fast; no extra compact patch.

## 2026-09-21 — Next image-editing candidate is Qwen-Image-2.1, plan only

Do not download weights in this phase. Official Day-0 ComfyUI support exists (20.09.2026) via Comfy-Org/Qwen-Image-2.1 and docs.comfy.org. This host still runs ComfyUI 0.33.0, which is too old for those native nodes. 16 GB VRAM cannot load the template bf16 text encoder (17.53 GB); a later build would use int8 UNet (7.26 GB) plus w4a8 or int8 encoder. License is Qwen Research License. FLUX.2 [klein] T2I stays. No FAST/QUALITY alias retarget.

## 2026-09-21 — Qwen-Image-2.1 analysis: isolated Comfy 0.37.0 first

Full plan in `docs/QWEN_IMAGE_2_1_ANALYSIS.md`. Product T2I stays `flux2-klein-t2i-v1`. Later edit path is frozen workflow `qwen-image-21-edit-v1` plus MCP `edit_image` on existing `local-tools` (not built). Recommended weights: int8 DiT + w4a8 encoder + VAE (14.25 GB). Cap v1 at 3 references and 1024 px. Do not pull bf16 encoder or 9.47 GB PE files. Next build phase is only an isolated ComfyUI v0.37.0 checkout on port 8189 plus FLUX regression. No 2.1 download in that phase. `trust: false`. No YOLO. No alias retarget.

## 2026-09-21 — ComfyUI 0.37.0 cutover after isolated FLUX PASS

Official stable v0.37.0 (`73c9bad`). Isolated :8189 FLUX 512/42 passed, then systemd cutover to `/srv/ai/apps/ComfyUI-0.37.0` + `/srv/ai/venvs/comfyui-0.37`. Torch stays 2.13.0+cu130. Autostart stays disabled. `--output-directory` keeps workplace `COMFY_OUTPUT` at `/srv/ai/apps/ComfyUI/output`. Keep 0.33.0 tree and venv. Rollback `scripts/rollback-comfyui-0.33.0.sh` from `/mnt/ai-archive/backups/comfyui-0.33.0-20260921-140000`. No Qwen-Image-2.1 weights. No `edit_image`. `trust: false`. No YOLO.

## 2026-09-21 — Qwen-Image-2.1 isolated edit smoke PASS

Exactly three official files from Comfy-Org/Qwen-Image-2.1 revision `ace0edeb` (int8 DiT, w4a8 encoder, bf16 VAE). All SHA-256 match. Isolated official-template-derived edit on :8189: 512 cold 37.86s, 1024 warm 15.22s, apple red→green, no OOM. FLUX T2I hashes unchanged. License is Qwen Research; private local test only, not commercial. Do not add `edit_image` or editing UI in this phase. Next phase is frozen workflow + workplace backend + MCP `edit_image` only. `trust: false`. No YOLO. No git push.

## 2026-09-21 — Qwen-Image-2.1 edit backend + MCP PASS

Frozen workflow `qwen-image-21-edit-v1` (SHA `78a0d0f4…`) under `apps/ki-workplace/workflows/`. Workplace `POST /api/images/edit` server-controls the graph. MCP `edit_image` on existing `local-tools` 1.3.0 (13 tools). Live 1024 edit 81.9s peak 15250 MiB; MCP 43.5s peak 15525 MiB. FLUX hashes unchanged. `trust: false`, `approvalMode: default`, no YOLO. No visible UI. Backup `/mnt/ai-archive/backups/qwen-image-21-edit-20260921-144943`. Next phase is only the workplace editing UI. No git push.

## 2026-09-22 — Compact State Ledger PASS

Runtime-built `<tool_continuity>` after auto-compact. Large successful tool results shrink to an excerpt. Double-JSON `memory_load` outputs are parsed by first-object scan. Stock compact prompt stays. Marker `linux-lokales-ki-compact-state-ledger`. QUALITY E2E session `667d9bc2`: one FAST compact, continuation 9318 tokens, six tools once each. No 32K, no YOLO, `trust: false`. Next phase is Knowledge Base v2 only. Beleg: `docs/QWEN_COMPACT_STATE_LEDGER.md`.

## 2026-09-22T11:20:04.911730+02:00 — Compact continuity ledger4

Lazy tool loading kept every MCP tool discoverable. No YOLO. FAST stays default.

## 2026-09-22T12:32:32.909734+02:00 — KB compact compact-kb

Knowledge search before compact chain. No YOLO.

## 2026-09-22T12:33:26.351250+02:00 — KB compact compact-kb

Knowledge search before compact chain. No YOLO.

## 2026-09-22T12:35:54.968520+02:00 — decision

true

## 2026-09-22 — Knowledge Base v2 PASS

Long-term knowledge lives in `.agent/knowledge/entries.jsonl` with MCP `knowledge_search` / `knowledge_get` / `knowledge_record` on local-tools **1.6.0** (32 tools, lazy). Memory stays for current state. Seeded compact/lazy/ledger/boot/roadmap facts from existing docs only. Retrieval stays compact. Continuity ledger and lazy loading remain. No 32K, no 1536, no YOLO, `trust: false`. Next phase is Supervisor/Multi-Agent only. Beleg: `docs/KNOWLEDGE_BASE_V2.md`.

## 2026-09-22 — Supervisor / Multi-Agent v1 PASS

Produktive Orchestrierung = native Qwen-0.24.2 Named Subagents, nicht Agent Team und nicht ein eigenes Framework. Supervisor `local-fast`; `researcher` `local-fast` (RO + optional Browser); `architect`/`reviewer` `local-quality` (RO). `model.maxSubagentDepth=1`. Writer SKIP (kein paralleles Schreiben auf dem Hauptworkspace). Agent Team / `/coordinate` aus. Serve braucht Symlink `/srv/ai/workspaces/.qwen/agents`. Named `subagent_type` ist Pflicht (sonst general-purpose ohne Allowlist). Agent-Call braucht non-empty `description` + `prompt`. Desktop/Images Supervisor-only. Browser Single-Owner = researcher. Plattformwahl bleibt projektabhängig (kein Android-Hardcoding). MCP bleibt 1.6.0/32. Backup `/mnt/ai-archive/backups/supervisor-multi-agent-20260922-125913`. KB `KB-20260922-SUPERVISOR-MULTI-A-001`. Beleg: `docs/SUPERVISOR_MULTI_AGENT.md`, `benchmarks/supervisor-multi-agent-20260922/`. Next: Context 24K/32K Benchmark only — no auto cutover.

## 2026-10-01 — Daily stack check: no runtime cutover

Live bleibt Ollama **0.34.4**, Qwen Code **0.24.6** (Patches), ComfyUI **0.37.0**, MCP **1.7.0**, Open WebUI **0.11.0**.

Upstream vorhanden, aber nicht eingespielt:
- Ollama **0.35.0** — Decision-Models API `/v1/systemone` (Nimble/Tev1); Linux-Fixes gering; Feature optional.
- Qwen Code **0.24.7** — keine Breaking Changes laut Notes; Managed-Runtime/ACP; unsere ToolSearch/Ledger-Patches sind chunk-gebunden → erst Port + `--check`.
- ComfyUI **0.38.0** — Qwen-Image-2.1 KV/Compile + Partner-Nodes; braucht isolierten Smoke wie bei 0.37 inkl. FLUX.2-[klein]-Regression.

**Calibri** (CVPR 2026, arXiv 2603.24800): DiT-Kalibrierung (~100 Parameter, CMA-ES) für FLUX.1-dev / SD3.5 / Qwen-Image. Offene Gates auf HF. **Nicht** für produktives FLUX.2-[klein] T2I ohne eigene Research-Phase. Kein ComfyUI-Port gefunden.

Kein sudo/Runtime-Install heute. `trust: false` bleibt.

## 2026-10-02 — Runtime-Update Ollama 0.35.0 / Qwen 0.24.7 / ComfyUI 0.38.0 PASS

Explizite Freigabe zum kontrollierten Runtime-Update. Live vorher: Ollama 0.34.4, Qwen 0.24.6, ComfyUI 0.37.0 (nicht die älteren Prompt-Annahmen 0.34.2/0.24.2).

- Ollama **0.35.0** Stable (nicht 0.35.1-rc). Override unverändert (SHA `7fb44d5f…`). Modelle/Aliase unangetastet.
- Qwen Code **0.24.7** Stable. Patches neu portiert nach `patches/qwen-code/0.24.7/` (ToolSearch inkl. `collectCandidates(bindings)`, Registry, Git-Omit, Compact State Ledger). Keep `/srv/ai/apps/qwen-code/lib/qwen-code.0.24.6`.
- ComfyUI **0.38.0** Stable. FLUX PASS. Qwen-Image-2.1 Edit braucht **`--disable-comfy-compiler`** (sonst `aimdo memory compile error`). Workplace `COMFY_INPUT` → `ComfyUI-0.38.0/input`.
- Additive Context-Probe 16/24/32K ohne schwere Artefakte; **`local-quality` bleibt 16384**. Kein Cutover.
- Backup `/mnt/ai-archive/backups/runtime-update-20261002-084919`. `trust: false`, kein YOLO.
- Next: Serve/Agent-E2E vor optionalem QUALITY-Context-Cutover.

## 2026-10-23 — Ollama 0.40.9 + Zusatz local-vision / local-flint

- Ollama **0.40.9** stable (von 0.40.3). Backup `…/live-before-0.40.9-20261023-084022`. Qwen **0.24.7**-Patches `--check` OK. `local-quality`/`local-fast` unverändert.
- **local-vision** = MiniCPM-V 1b, num_ctx 16384 (`config/modelfiles/local-vision.Modelfile`). Vision-Smoke PASS auf 0.40.9. Schwere OCR/PDF optional später `35b-a3b`.
- **local-flint** = Flint NVFP4, num_ctx 32768 — Alias nach Abschluss des `flint`-Pulls (Hintergrund-Job). Coding-Hauptmodell bleibt **local-quality**.
- Beleg: `benchmarks/stack-20261023/SUMMARY.md`, `scripts/upgrade-ollama-0.40.9.sh`.

## 2026-10-13 — MiniCPM-V 4.7: warten auf Ollama-Support

Ollama **0.40.3** (Upgrade von 0.35.1) bleibt produktiv; Qwen **0.24.7**-Patches unverändert verifiziert. `openbmb/minicpm-v4.7` pullbar, Vision lädt **nicht** (`unknown projector type: minicpmv4_7` auch auf 0.40.4-rc1). **Kein** erneuter Pull bis Release Notes / Changelog explizit MiniCPM-V / `minicpmv4_7`. Dann: 1b-Bild-Smoke → optional 35b-a3b → Alias `local-vision` (Zusatz, `local-quality` bleibt Coding/PDF wie bisher). Prozedur: `benchmarks/minicpm-20261013/SUMMARY.md`, Skript `scripts/upgrade-ollama-0.40.3.sh` nur bei weiterem Ollama-Sprung.

## 2026-11-08 — Flint Realistic-Coding-Vergleich + Shell-Voter-Fix

- Flint + Thinking (64K, über Tool-Adapter `:11437`) gesamt **17/27** gelöst, Median ~1 min; `local-quality` **11/18**, Median 2–4 min. Ohne Thinking Flint **3/9**. Beleg `benchmarks/flint-realistic-20261108/SUMMARY.md`.
- Flint braucht den Tool-Adapter (`benchmarks/tool_adapter_proxy.py`): eigene Toolnamen/Parameter (`shell`, `path`, `workdir`).
- **Bug behoben:** `night_scoped_shell.is_shell_item` hat jeden Shell-Befehl als `non_shell` freigegeben (auch Oktober-Läufe). Jetzt streng, Selbsttest 17/17.
- Kein Produktiv-Cutover. `~/.qwen/settings.json` unverändert. Nächster Schritt: mehr Aufgaben, dann Entscheidung über `local-flint` als Supervisor.

## 2026-11-09 — 11-Aufgaben-Vergleich, Short-Video-Pipeline (nur Vorschlag)

- 11 Realistic-Aufgaben × 3: Flint + Thinking **21/33** in 36 min, `local-quality` **22/33** in 77 min. Keine `peeked`-Läufe. Vorschlag: Flint Standard, Quality Eskalation. Wartet auf Mikes Entscheidung.
- Neu `apps/short-video/make_short.py` (Storyboard → Piper → FLUX → Wan-Clips → ASS-Untertitel → 1080×1920). Kein Dienst, nur CLI.
- `ki-tts` (OpenAI-Route) und Hochformat im Arbeitsplatz nur im Repo, **nicht ausgerollt**. Offene Punkte: `docs/MORGEN_ENTSCHEIDUNGEN_2026-11-09.md`.

## 2026-11-19 — ComfyUI 0.46.0 produktiv

- Mike hat das Update freigegeben. Parallel installiert (`/srv/ai/apps/ComfyUI-0.46.0`, venv `comfyui-0.46`), 0.38.0 bleibt für Rollback (`scripts/rollback-comfyui-0.46.0.sh`).
- Regressionstest Bild/Edit/Video über den Arbeitsplatz: alles PASS, Zeiten und Bilder gleich. `--disable-comfy-compiler` bleibt.
- Neu nutzbar (Modelle nicht geladen): TRELLIS.2/Pixal3D, FLUX.3, PAN 2. Beleg `docs/COMFYUI_0_46_UPGRADE.md`.

## 2026-11-19 — VoxCPM2 getestet (nur Test, kein Dienst)

- Mike wollte die Stimmen prüfen. VoxCPM2 in eigener venv `/srv/ai/venvs/voxcpm`, Gewichte 4,7 GB im HF-Cache.
- RTF 0,31–0,56, ~6 GB VRAM, Whisper-WER 0 % auf DE/PL (Qwen3-TTS 2,4 %, Piper 4,8 %). Stimmdesign, NPC-Stimme und Klonen (auch DE→PL) funktionieren.
- Noch nicht eingebaut. Höreindruck durch Mike offen. Beleg `benchmarks/voxcpm2-20261119/SUMMARY.md`.

## 2026-11-29 — Aufräumen `/` (Mike: Gruppe A + B)

- Gelöscht: ComfyUI-0.38-Tree + venv (Rollback-Ziel, 0.46 seit 10 Tagen stabil; Backup unter `/mnt/ai-archive/backups/comfyui-0.46-20261119-102340/`), Podman-Image `open-webui:main`, pip- und npm-Cache, ungenutzte Android-Images `android-34` und `android-35 playstore`, Papierkorb.
- `/` von 59 auf 82 GB frei. Weniger als die Summe der Ordner, vermutlich hält der Btrfs-Snapshot `/.snapshots/2026-08-18-phase0-vor-ai` alte Daten fest.
- `scripts/rollback-comfyui-0.46.0.sh` geht nicht mehr. Ein Rückweg auf 0.38 hieße neu installieren.
- Offen, braucht sudo: Coredumps (3,5 GB) und die Entscheidung über den August-Snapshot.

## 2026-11-30 — Rolle `local-coder` (Inkling 2 Mini) als Zusatz, Testwoche

- Mike: „Ja, local-coder“ nach dem Nachtlauf (Inkling 32/33 Coding, 2/3 langer Task, 128K auf der GPU).
- `local-coder.service` = Tool-Adapter v4 auf :11438 mit Start bei Bedarf und 15 min Leerlauf-Stopp; `local-coder-server.service` = llama-server :8095 (128K, KV q8_0), ohne Autostart.
- KI-Arbeitsplatz (live und Repo): `local-coder` erlaubt, nur mit Basis-URL :11438; `unload_ollama()` stoppt auch local-coder; der GPU-Watcher gibt ComfyUI auch für local-coder frei.
- Andere Rollen unverändert. Provider-Eintrag in `~/.qwen/settings.json` über `scripts/add-local-coder-provider.py`. Doku `docs/LOCAL_CODER.md`.
- Nach der Testwoche entscheiden: behalten, Standard für Coding, oder zurückbauen.

## 2026-12-01 Qwen Code 0.29.1 Nachttest – Test, kein Cutover

- Test, kein Cutover: 0.29.1 nur im Test-Tree `/srv/ai/apps/qwen-code-0.29.1-test/` (Serve :4172, eigenes HOME). Live bleibt 0.24.7. Bericht `benchmarks/qwen-0.29.1-20261130/SUMMARY.md`.
- Sicherheitsbefund: KI-Arbeitsplatz-Proxy lässt neue 0.29.1-Pfade (`/remote-access/*` LAN-Listener, `/auth/subscription/*` Cloud-Abo) und schon heute `startupConfig.modelServiceId`, `approval-mode` (YOLO), `/workspace/settings` durch. Fix-Vorschlag `benchmarks/qwen-0.29.1-20261130/proxy-fix/`, nicht eingespielt.
- Patches übertragbar (`patches/qwen-code/0.29.1/`); Auto-Memory muss für local-coder aus. Empfehlung: nicht umschalten, erst Proxy-Fix. Entwürfe `scripts/upgrade-qwen-0.29.1.sh` / `rollback-qwen-0.29.1.sh` nicht ausgeführt.

## 2026-12-01 Kandinsky ImageSR 2.0 – Test fürs Märchenschloss

- Getestet, nicht eingebunden: ImageSR 2.0 GGUF Q8_0 in eigener venv `/srv/ai/apps/imagesr-test/` (Torch nur lesend aus der ComfyUI-venv). Live-ComfyUI unverändert. Empfehlung x2 Creativity 2, Alpha getrennt per Lanczos; ~1–6 s je Bild, ~8 GB VRAM, Stil bleibt. Bericht `benchmarks/imagesr-20261130/SUMMARY.md`.

## 2026-12-01 — Proxy-Fix live, local-coder mit 128K/q4_0 (Mike: „Ja, einspielen“)

- **Proxy-Fix aus dem 0.29.1-Nachttest ist live im KI-Arbeitsplatz und in der Repo-Kopie.** Gesperrt werden jetzt auch:
  - `/auth/*`, `/workspaces/<ws>/auth/*`, `/remote-access*`, Web-Shell-Pairing, `/daemon/update*`, `/live*`;
  - Settings-, Modell- und Trust-Änderungen, `/session/<id>/shell`;
  - `startupConfig.modelServiceId` außerhalb der Erlaubt-Liste;
  - jeder Freigabemodus außer `default`/`plan`, dazu `persist`.

  Provider-Abruf mit `Accept-Encoding: identity`. Belege: `check_proxy_fix.py` 0/33 falsch, `tests/test_ki_workplace.py` 39 passed, live: yolo, startupConfig, settings und remote-access → 403. Sicherung: `/srv/ai/backups/ki-workplace-server.py.bak-20261201-proxyfix`. Folge: Einstellungen (z. B. Sprache) lassen sich in der Web-Shell nicht mehr ändern.
- **local-coder:** KV q4_0 (12,7 GB statt 13,7 GB), weil der Dienst bei 2,7 GB Desktop-VRAM nicht startete. Adapter gibt Client-Abbrüche an llama-server weiter und begrenzt `max_tokens` bei `tool_choice: required` auf 4096.
- Qwen Code bleibt 0.24.7. Ein Umstieg auf 0.29.1 braucht noch: Auto-Memory aus und einen Compact-Lauf (siehe `benchmarks/qwen-0.29.1-20261130/SUMMARY.md`).

## 2026-12-01 — Qwen Code 0.29.1 live

- Mike: „sobald du kannst macht es auch bitte“. Live 0.24.7 → 0.29.1 per `scripts/upgrade-qwen-0.29.1.sh`, 0.24.7 bleibt als `lib/qwen-code.0.24.7` (Rollback-Skript vorhanden).
- Auto-Memory in `~/.qwen/settings.json` aus (blockiert local-coder; war auch in 0.24.7 an).
- Compact-State-Ledger für 0.29.1 korrigiert: gekürzte Tool-Ergebnisse („Tool output truncated…“) werden jetzt erkannt. Compact-Lauf danach ohne Doppelaufrufe.
- Bekannt: 0.29.1 schreibt den zuletzt gewählten Modell-Typ als Standard in die Settings.

## 2026-12-15 — ZAYA1.5-8B und Bienenelfe-Mini getestet, local-coder bleibt Inkling

- Mike: „suche starten und dann alles selber entscheiden und durchführen test etc“. Beide Modelle kamen als Kandidaten vom Scout. Getestet mit demselben Harness wie im Qwen4-Nachttest Lauf 2.
- **ZAYA1.5-8B-Diffusion Q8_0** auf llama.cpp b13146. Dort läuft es nur autoregressiv.
  - Ergebnis: Coding 23/33, langer Task 0/3, Apps 0/6, GDScript 3/6, 149 t/s.
  - Kein Ersatz. Erst neu prüfen, wenn llama.cpp das Diffusions-Decoding kann.
- **Bienenelfe-Mini Q6_K** auf llama.cpp **b13304** (neu in `/srv/ai/apps/llama.cpp-b13304`, nur für Tests). Der Build b13146 kennt `bienenelfe1` nicht.
  - Ergebnis: Coding 22/33 in 36 min, GDScript 0/6, 250 t/s.
  - Kein Coder. Bleibt Kandidat für `local-fast` oder deutsches RAG, das ist aber ungemessen.
- Modelle liegen unter `/mnt/ai-archive/models/gguf/` (Bienenelfe neu, Qwen4 per Symlink dorthin verschoben, `/` wieder 87 GB frei). ZAYA liegt weiter in `/srv/ai/models/gguf/zaya1.5-8b` (9,5 GB) und kann gelöscht werden.
- Live-Dienste unverändert.

## 2026-12-15 — ComfyUI 0.49.0 produktiv

- Mike: „mach comfy ui“. Installiert wie beim letzten Update parallel: Tree `/srv/ai/apps/ComfyUI-0.49.0`, venv `comfyui-0.49` (Kopie von 0.46 plus requirements, Torch unverändert). 0.46.0 bleibt für den Rollback (`scripts/rollback-comfyui-0.49.0.sh`).
- Regressionstest über den Arbeitsplatz:
  - Bild PASS (83 s statt 77 s);
  - Edit PASS und **66 s statt 98 s**;
  - Video PASS (188 s).

  Bilder: gleiche Komposition, Details leicht anders. Beleg `docs/COMFYUI_0_49_UPGRADE.md`.
- Neu nutzbar: Seamless Tiling (Texturen für Godot), ACE Music V1 Flash (Modell nicht geladen), Sparse Attention, Chat-Nodes, Direct3D-V3, BiRefNet-v2.

## 2026-12-15 — ACE Music V1 Flash geladen

- Mike: „und was mit dem ace ??“, danach „Gut, committen“ (Probestücke angehört).
- Checkpoint `ace_music_v1_flash_int8_convrot.safetensors` (6,9 GB, SHA geprüft) in `/srv/ai/models/comfyui/checkpoints/`.
- Lizenz: Community License, kommerziell bis 500 000 USD Jahresumsatz erlaubt.
- Test mit Instrumental-Loop und deutschem Kinderlied, je 44 s. Warm 39 s Rechenzeit. Beleg `benchmarks/ace-music-20261215/`.
- Noch nicht im KI-Arbeitsplatz als eigener Endpunkt, nur über ComfyUI (Vorlage „ACE Music Flash“).

## 2026-12-15 — local-coder auf llama.cpp b13304, KV bleibt q4_0

- Mike: „1 2 und 4“, also b13304 testen, Wan mit Sparse Attention testen und KV q8_0 prüfen.
- b13304 mit q4_0: Ausgabe +2–10 %, 300–500 MiB weniger VRAM, Coding 32/33 (b13146: 33/33, Rauschen). Umgestellt sind Unit und `scripts/deploy-local-coder.sh`; die Sicherung liegt in `/srv/ai/backups/`.
- KV q8_0: Coding 33/33 und damit kein Gewinn, aber 15,2 GB VRAM und bei 28K langsamer. Nicht übernommen.
- Beleg `benchmarks/llamacpp-b13304-20261215/`.
- Wan 2.2 mit „Model Sparse Attention“: sol-attn (tau 1.3, `min_tokens` 0) braucht 58 s statt 84 s und liefert vergleichbare Qualität; spark-attn bringt nichts. Noch nicht im Arbeitsplatz-Workflow, Mike soll erst die Videos ansehen. Beleg `benchmarks/wan-sparse-20261215/`.

## 2026-12-17 — Spracherkennung: Cohere Transcribe 2 Nano wird Kandidat für DE/PL

- Mike: „check und wenn was interessantes gleich testen“. Beide Pakete kamen vom Scout am 16.12.: Cohere 2 Nano compact (douinc, 458 MB) und Qwen3-ASR row-wise (sakurasui, 870 MB), beide Apache-2.0. Abgelegt in `/srv/ai/models/stt/`.
- Emulator `kinder-a16`, ein frischer Prozess je Modell:
  - Cohere 2 Nano: WER de/pl Sätze 0,00, de-Wörter 0,40, Echtzeit-Faktor 1,18, PSS 0,63 GB.
  - Qwen3 row-wise: pl-Sätze 0,25 (Original 0,69), aber Echtzeit-Faktor 2,10 statt 0,65 auf x86.
- In der App sind beide Modelle eingetragen. Cohere erkennt jetzt `*.onnx` und `*.int8.onnx`.
- Noch nicht in `tools/modelle-laden.sh`. ARM-Messung und Test mit echter Stimme stehen aus.
