# Test 15.12.2026: Bienenelfe-Mini (Aleph Alpha)

RTX 5080 16 GB. Das Harness ist dasselbe wie bei `../zaya15-20261215/` und beim Qwen4-Nachttest Lauf 2. Getestet wurden nur zwei Teile:
- Coding 11×3 mit 64K Kontext;
- GDScript-Check.

Langer Task und Apps sind bei dieser Modellgröße nicht sinnvoll und wurden ausgelassen.

- **Modell:** [Aleph-Alpha/Bienenelfe-Mini-GGUF](https://huggingface.co/Aleph-Alpha/Bienenelfe-Mini-GGUF) Q6_K (10,8 GB, Apache-2.0, laut Modellkarte „für Forschung“). Es ist ein MoE mit 11,9B Parametern, davon 0,65B aktiv. Die Datei liegt unter `/mnt/ai-archive/models/gguf/bienenelfe-mini/`.
- **llama.cpp:** b13304 (`/srv/ai/apps/llama.cpp-b13304`). Die Architektur `bienenelfe1` kennt erst ein Build mit PR #34301. Der local-coder-Build b13146 lädt das Modell nicht.
- **Sampling:** wie auf der Modellkarte (temp 1.0, top_p 0.99, top_k 128), Reasoning `medium`.
- **Speicher:** 12,4 GB VRAM bei 128K Kontext mit KV `q4_0`.

## Ergebnis

| Modell | Coding | GDScript | Ausgabe kurz / bei 28K | Prompt bei 28K |
|---|---:|---:|---:|---:|
| **Bienenelfe-Mini Q6_K** | 22/33 (**36 min**) | **0/6** | **250 / 216 t/s** | 10 537 t/s |
| ZAYA1.5-8B Q8_0 | 23/33 (96 min) | 3/6 | 180 / 149 t/s | 10 766 t/s |
| Inkling GSQ-RCO (live) | **32/33** (27 min) | 3/6 | 94 t/s | 2 203 t/s |

Coding nach Aufgabe:
- **3/3:** config_merge, csv_import, ledger_repair, lru_ttl_cache, rate_limiter, room_booking.
- **2/3:** inventory_reserve, invoice_split.
- **0/3:** business_days, json_patch, order_service.

## Was auffällt

- **Tempo:** Es ist das schnellste Modell, das hier bisher lief. Die Ausgabe ist 2,5× so schnell wie bei Inkling.
- **Coding:** Einfache Aufgaben löst es zuverlässig. Bei Aufgaben mit mehreren Bedingungen verliert es Muss-Kriterien (order_service 3× must_loss).
- **GDScript:** komplett unbrauchbar. Jedes Skript hat Parse-Fehler (`signal` mitten im Code, `Tween()` statt `create_tween()`, `export var`, kaputte `for`-Schleifen). Godot 4 kennt es praktisch nicht.
- **Panne beim ersten Lauf:** Die CUDA-Laufzeit lag in einem Unterordner, deshalb lief alles auf der CPU mit 14 t/s. Dieser Lauf ist ungültig. Er liegt nur lokal in `ungueltig-cpu/` und ist nicht im Repo.

## Entscheidung

- **Kein Coder.** Inkling bleibt local-coder.
- **Als `local-fast` oder für deutsches RAG** wäre es wegen Tempo und Deutsch-Training ein Kandidat. Die deutsche Textqualität ist aber noch **nicht gemessen**. Nächster Schritt dafür: dieselben deutschen Fragen und Zusammenfassungen gegen `local-fast` (Qwen3.5 9B) laufen lassen. Ollama 0.40.21 kann es noch nicht laden; das geht erst, wenn Ollama auf llama.cpp ≥ b13259 aufsetzt.

Rohdaten: `bienenelfe-q6k/` (`coding/`, `gdscript.jsonl`, `speed.json`), `orchestrator.log`.
