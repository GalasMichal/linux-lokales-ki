# Test 15.12.2026: ZAYA1.5-8B-Diffusion gegen local-coder

RTX 5080 16 GB. Gleiches Harness wie im Qwen4-Nachttest (`../qwen4-20261204/`, Lauf 2): Qwen Code 0.29.4 isoliert, `tools.eager`, 128K Kontext, KV `q4_0`, `--fit on -fitt 768`.

- **Modell:** [Zyphra ZAYA1.5-8B-Diffusion](https://huggingface.co/Zyphra) Q8_0 (9,5 GB, Apache-2.0).
- **Laufzeit:** offizielles llama.cpp b13146 (Architektur `zaya1`). Es läuft nur **autoregressiv**. Das Diffusions-Decoding, mit dem Zyphra wirbt, gibt es in llama.cpp nicht.
- **Einstellungen:** Reasoning `medium`, temp 0.6, top_p 0.95.
- **Dauer:** 08:11 bis 11:44 Uhr.

## Ergebnis

| Modell | Coding | Langer Task | Apps | GDScript | Ausgabe / Prompt bei 28K |
|---|---:|---:|---:|---:|---:|
| **ZAYA1.5-8B Q8_0** | 23/33 (96 min) | 0/3 | 0/6 | 3/6 | **149 / 10 766 t/s** |
| Inkling GSQ-RCO (Lauf 1, live) | **32/33** (27 min) | **3/3** | 3/6 | 3/6 | 94 / 2 203 t/s |
| Qwen4 Q4_K_M (Lauf 2) | 28/33 (85 min) | 2/3 | 4/6 | 3/6 | 28 / 1 262 t/s |

Coding nach Aufgabe:
- **3/3:** config_merge, invoice_split, ledger_repair, lru_ttl_cache, rate_limiter.
- **2/3:** csv_import, inventory_reserve, order_service, room_booking.
- **0/3:** business_days, json_patch.

## Was auffällt

- **Tempo:** Für die Größe ist das Modell sehr schnell. Es liegt komplett im VRAM (12,3 GB bei 128K). Die Ausgabe ist 1,5× so schnell wie bei Inkling, der Prompt wird 5× so schnell verarbeitet.
- **Kleine Aufgaben:** Einzelne Coding-Aufgaben löst es ordentlich.
- **Lange und mehrstufige Aufgaben:** Hier scheitert es. Beim langen Task (colony_sim) und bei den App-Aufgaben steht 0. Es verbringt viel Zeit mit `pytest`-Schleifen und gibt dann auf oder verletzt Muss-Kriterien.
- **Shell-Ablehnungen:** 160 Shell-Aufrufe wurden abgelehnt, meist zusätzliche Befehle neben `pytest`. Das kostet Zeit, ändert aber am Gesamtbild wenig.
- **GDScript:** Es mischt Godot-3-Syntax ein (`export var`, `move_and_slide(arg)`) und erzeugt Parse-Fehler wie `import` oder `void`. Das ist nicht besser als bei den anderen Modellen.

## Entscheidung

ZAYA1.5-8B ersetzt den local-coder **nicht**. Inkling bleibt.

Interessant könnte es als schnelles Hilfsmodell für kurze Einzelaufgaben werden, zum Beispiel kleine Funktionen oder Zusammenfassungen. Das wäre ein Kandidat für `local-fast`, aber ungetestet. Neu bewerten, sobald llama.cpp das Diffusions-Decoding unterstützt (Beobachtungsliste des Scouts).

Rohdaten: `zaya15-q8/` (`coding/`, `long/`, `app/`, `gdscript.jsonl`, `speed.json`), `orchestrator.log`.
