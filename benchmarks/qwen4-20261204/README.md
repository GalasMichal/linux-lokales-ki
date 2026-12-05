# Nachttest Qwen4-35B-A3B gegen Inkling (4.12.2026)

Vergleich **Qwen4-35B-A3B Q4_K_M** (llama.cpp b12974, Reasoning `high`) mit **Inkling 2 Mini GSQ-RCO IQ3_S** (Live-Build b12957, Reasoning `medium`). Qwen4 läuft zuerst.

Phasen: Tempo (`speed.py`), Coding 64K, langer Task 128K, App-Aufgaben 128K ×3, GDScript gegen llama-server `:8096` (ohne Qwen-Serve). Die App-Phase nutzt den lockeren Prüfer (`lenient`), weil Inkling nach einem abgelehnten Befehl abbricht. Coding und der lange Task bleiben streng, solange `BENCH_VOTER` nicht gesetzt ist.

## Start

```bash
bash benchmarks/qwen4-20261204/run.sh
```

Probelauf (nur Qwen4, Aufgaben `business_days` und `kanban_app`, ohne GDScript):

```bash
SMOKE=1 bash benchmarks/qwen4-20261204/run.sh
```

Log: `orchestrator.log` in diesem Ordner. Ergebnisse je Modell darunter, Workspaces unter `/srv/ai/workspaces/qwen4-20261204/`.

`PHASES`, `APP_DIR`, `APP_RUNS` und `LOG` wie beim Inkling-Quant-Nachttest. GDScript setzt `reasoning_effort` fest auf `medium` (`benchmarks/gdscript_check.py` hat dafür kein Argument).
