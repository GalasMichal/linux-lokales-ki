## Coding 11×3 (64K)

| Modell | gelöst | Zeit 33 Läufe | Median bis gelöst | Fehler |
|---|---:|---:|---:|---|
| Inkling 2 Mini IQ3_S | **32/33** (96 %) | 18 min | 31 s | tool_runtime 1 |
| Bonsai 2.5 27B Q2_0 | **25/33** (75 %) | 35 min | 52 s | agent 6, must_loss 1, tool_runtime 1 |
| Flint + Thinking (8.11.) | **21/33** (63 %) | 36 min | 54 s | tool_runtime 6, must_loss 4, agent 2 |
| Quality 27B (8.11.) | **22/33** (66 %) | 77 min | 131 s | must_loss 4, agent 4, tool_runtime 3 |

| Aufgabe | Inkling | Bonsai | Flint | Quality |
|---|---:|---:|---:|---:|
| business_days | 3/3 | 3/3 | 3/3 | 2/3 |
| config_merge | 3/3 | 2/3 | 1/3 | 2/3 |
| csv_import | 3/3 | 3/3 | 2/3 | 2/3 |
| inventory_reserve | 3/3 | 2/3 | 2/3 | 1/3 |
| invoice_split | 3/3 | 2/3 | 1/3 | 3/3 |
| json_patch | 3/3 | 1/3 | 0/3 | 1/3 |
| ledger_repair | 3/3 | 1/3 | 3/3 | 2/3 |
| lru_ttl_cache | 3/3 | 3/3 | 2/3 | 2/3 |
| order_service | 3/3 | 3/3 | 2/3 | 2/3 |
| rate_limiter | 3/3 | 2/3 | 2/3 | 3/3 |
| room_booking | 2/3 | 3/3 | 3/3 | 2/3 |

## Langer Task colony_sim

| Modell | gelöst | beste MUST-Quote | Läufe (MUST-Tests bestanden) |
|---|---:|---:|---|
| Inkling 128K | **2/3** | 18/18 | 18/18 ✔ (1 min, pass), 18/18 ✔ (1 min, pass), 0/18 (1 min, tool_runtime) |
| Bonsai 128K | **0/3** | 17/18 | 0/18 (0 min, agent), 17/18 (2 min, must_loss), 17/18 (3 min, must_loss) |
| Flint 64K | **0/3** | 15/18 | 15/18 (8 min, must_loss), 0/18 (1 min, tool_runtime), 0/18 (2 min, agent) |
| Quality 64K | **1/3** | 18/18 | 0/18 (1 min, tool_runtime), 18/18 ✔ (40 min, pass), 0/18 (8 min, agent) |

## Kontext (Nadel-Test)

| Modell | Kontext | Prompt-Tokens | gefunden | Prompt-Zeit | VRAM |
|---|---:|---:|---:|---:|---:|
| local-flint | 32K | 22430 | 3/3 | 34.9 s | 14.5 GB |
| local-flint | 64K | 44749 | 3/3 | 45.3 s | 14.3 GB |
| local-flint | 128K | 89576 | 3/3 | 99.3 s | 14.6 GB |
| local-quality | 32K | 20732 | 3/3 | 30.0 s | 14.1 GB |
| local-quality | 64K | 41224 | 3/3 | 67.7 s | 13.7 GB |
| local-quality | 128K | 82386 | 3/3 | 163.6 s | 14.1 GB |
| inkling-iq3s | 64K | 44431 | 3/3 | 18.8 s | 14.2 GB |
| inkling-iq3s | 128K | – | Fehler: <urlopen error [Errno 111] Connection re | – | – |
| inkling-iq3s | 256K | – | Fehler: <urlopen error [Errno 111] Connection re | – | – |
| inkling-iq3s-kvq8_0 | 128K | 88843 | 3/3 | 50.8 s | 14.9 GB |
| inkling-iq3s-kvq4_0 | 192K | 133142 | 3/3 | 94.9 s | 14.9 GB |
| inkling-iq3s-kvq4_0 | 256K | – | Fehler: <urlopen error [Errno 111] Connection re | – | – |
| bonsai-kvf16 | 64K | 41252 | 3/3 | 19.2 s | 12.9 GB |
| bonsai-kvf16 | 128K | – | Fehler: server start failed (VRAM?) | – | – |
| bonsai-kvq8_0 | 192K | – | Fehler: server start failed (VRAM?) | – | – |
| bonsai-kvq8_0 | 256K | – | Fehler: server start failed (VRAM?) | – | – |
| bonsai-kvq8_0 | 128K | 82414 | 3/3 | 46.3 s | 13.7 GB |
| bonsai-kvq4_0 | 192K | 123532 | 3/3 | 79.9 s | 13.1 GB |

## GDScript (Godot 4.7.1 --check-only)

| Modell | Godot 4 parst fehlerfrei | Godot-3-Altlasten | Zeit gesamt | Fehlgeschlagen |
|---|---:|---:|---:|---|
| inkling | **3/6** | 0 | 0.9 min | touch_player, spawner_signals, build_menu_ui |
| bonsai | **1/6** | 0 | 1.9 min | spawner_signals, resource_save, build_menu_ui, save_json, tween_feedback |
| local-flint | **4/6** | 1 | 8.0 min | resource_save, tween_feedback |
| local-quality | **5/6** | 0 | 7.4 min | save_json |
