# Nachtlauf 29./30.11.2026: Inkling 2 Mini und Ternary Bonsai gegen Flint und Quality

RTX 5080 16 GB, 32 GB RAM.

- **Neue Modelle:** über llama.cpp b12847 (CUDA, offizielles Release) unter `/srv/ai/apps/llama.cpp-b12847`.
- **Flint und Quality:** über Ollama 0.40.9.
- **Coding-Tests:** im echten Workflow, also Qwen Code 0.24.7 mit unseren Patches, isoliertes Serve und strengem Shell-Voter.
- **Nicht geändert:** Ollama, Open WebUI, `~/.qwen/settings.json`. Die Prüfung `check-user` war nach jeder Variante OK.

Laufprotokoll: `PROGRESS.md`. Alle Rohdaten liegen hier im Ordner. Die Tabellen erzeugt `summarize.py` (`tables.md`).

## Kurzfassung

| | Inkling 2 Mini (IQ3_S, 11,4 GB) | Bonsai 2.5 27B (Q2_0, 7,7 GB) | Flint | Quality 27B |
|---|---|---|---|---|
| Coding 11×3 | **32/33 in 18 min** | 25/33 in 35 min | 21/33 in 36 min | 22/33 in 77 min |
| Langer Task (3 Dateien, 18 versteckte Tests) | **2/3, je ~1,5 min** | 0/3 (2× 17/18) | 0/3 (best 15/18) | 1/3 (nach 40 min) |
| Kontext komplett auf der GPU | **bis ~130K Tokens** (KV q4) | bis ~125K (KV q4) | 128K, aber langsam | 128K nur mit 55 % im RAM |
| GDScript (Godot 4 parst) | 3/6 | 1/6 | 4/6 | **5/6** |
| Tempo | ~97 Tok/s, Prompt ~2.300 Tok/s | Prompt ~2.100 Tok/s | Prompt ~900 Tok/s | Prompt ~500 Tok/s |

**Meine Meinung:** Inkling ist der klare Sieger für Python- und Agenten-Coding. Es löst fast alles, ist am schnellsten und kann am meisten Kontext auf der GPU halten. Für **Godot/GDScript** ist es aber (noch) nicht besser als Quality: Es macht kleine, typische Fehler wie `? :` statt `x if c else y` und `:=` auf untypisierten Werten. In einem Agenten-Ablauf, in dem Godot die Fehler meldet (godot-ai-MCP), wären die schnell behoben. Im Einzelschuss zählen sie aber.

**Empfehlung:** Inkling als neue Rolle **`local-coder`** zusätzlich einrichten und eine Woche im echten Einsatz testen. Flint und Quality bleiben. Für Godot-Arbeit zuerst Inkling mit godot-ai probieren und Quality als Rückfall behalten. Bonsai lohnt sich als Ersatz für Quality noch nicht: Es ist schneller und kleiner, aber bei GDScript klar schlechter und gibt nach einem blockierten Befehl zu schnell auf.

## 1. Coding-Benchmark 11 Aufgaben × 3 Läufe (64K, strenger Voter)

| Modell | gelöst | Zeit 33 Läufe | Median bis gelöst | Fehler |
|---|---:|---:|---:|---|
| Inkling 2 Mini IQ3_S (Reasoning medium) | **32/33** (97 %) | 18 min | 31 s | tool_runtime 1 |
| Bonsai 2.5 27B Q2_0 (Reasoning medium) | **25/33** (76 %) | 35 min | 52 s | agent 6, must_loss 1, tool_runtime 1 |
| Flint + Thinking (8.11.) | **21/33** (64 %) | 36 min | 54 s | tool_runtime 6, must_loss 4, agent 2 |
| Quality 27B (8.11.) | **22/33** (67 %) | 77 min | 131 s | must_loss 4, agent 4, tool_runtime 3 |

| Aufgabe | Inkling | Bonsai | Flint | Quality |
|---|---:|---:|---:|---:|
| business_days | 3/3 | 3/3 | 3/3 | 2/3 |
| config_merge | 3/3 | 2/3 | 1/3 | 2/3 |
| csv_import | 3/3 | 3/3 | 2/3 | 2/3 |
| inventory_reserve | 3/3 | 2/3 | 2/3 | 1/3 |
| invoice_split | 3/3 | 2/3 | 1/3 | 3/3 |
| json_patch (schwerste) | **3/3** | 1/3 | 0/3 | 1/3 |
| ledger_repair | 3/3 | 1/3 | 3/3 | 2/3 |
| lru_ttl_cache | 3/3 | 3/3 | 2/3 | 2/3 |
| order_service | 3/3 | 3/3 | 2/3 | 2/3 |
| rate_limiter | 3/3 | 2/3 | 2/3 | 3/3 |
| room_booking | 2/3 | 3/3 | 3/3 | 2/3 |

- **Inkling:** 0 Spickversuche. Ich habe die Werkzeugspur stichprobenartig geprüft: Lesen → Schreiben → `pytest`, sauber.
  - Der eine Fehlschlag war ein Workflow-Problem, siehe Abschnitt 5 (Adapter v4).
- **Bonsai:** 6 der 8 Fehlschläge sind „Policy-Abbrüche“. Bonsai liest Dateien gern mit `ls … && cat …` oder `find … | head`. Der strenge Voter lehnt das ab, und Bonsai beendet dann die Runde, statt das Lese-Werkzeug zu nehmen. Mit freigegebenen Lese-Befehlen (Entscheidung B3) wäre es deutlich besser, das ist aber nicht gemessen.
- **Vergleichbarkeit:** Flint und Quality stammen vom 8.11., mit gleichem Harness, gleichen Aufgaben, gleichem strengen Voter und Adapter v2. Inkling lief mit Adapter v3, Bonsai mit v4. Für Inkling spielten die Adapter-Unterschiede praktisch keine Rolle: 4 Umbenennungen in 33 Läufen.

## 2. Langer Task `colony_sim` (neu)

Das ist eine Überlebens-Kolonie, passend zu deinem Spiel, verteilt auf drei Dateien:
- Lager mit Obergrenzen und atomarem Bezahlen
- Gebäude aus JSON, Baustellen parallel, Arbeiter, Ausbau auf Stufe 3
- feste Reihenfolge pro Runde (Bau → Produktion → Essen)
- Hunger und Moral
- Speichern und Laden, das exakt weiterläuft

Getestet wird mit 4 sichtbaren, 2 Basis- und **18 versteckten Tests**. Die Referenzlösung besteht alle, der Ausgangscode fällt durch. Die versteckten Tests liegen unter `/srv/ai/bench-hidden/long_tasks/` außerhalb von `/home`, damit kein Agent spicken kann (Entscheidung A5 umgesetzt).

| Modell | gelöst | beste MUST-Quote | Läufe (versteckte Tests bestanden) |
|---|---:|---:|---|
| Inkling 128K (KV q8_0) | **2/3** | 18/18 | 18/18 ✔ (89 s), 18/18 ✔ (76 s), Abbruch (write_file ohne Inhalt) |
| Bonsai 128K (KV q8_0) | 0/3 | 17/18 | Policy-Abbruch, 17/18 (2,5 min), 17/18 (2,7 min) |
| Flint 64K | 0/3 | 15/18 | 15/18 (8 min), 2× Abbruch |
| Quality 64K | 1/3 | 18/18 | Abbruch, 18/18 ✔ (**40 min**), Abbruch |

- **Bonsai:** Beide Läufe scheitern an derselben Regel. Arbeiter dürfen nicht auf Baustellen gesetzt werden, das muss einen `KeyError` geben (Punkt 9 der Spezifikation).
- **Flint:** Es verfehlt die Fehlerklasse (`ValueError`), die Ausbaukosten und die Stufen-Skalierung.
- **Offener Punkt bei Inkling:** Im dritten Lauf rief es `write_file` dreimal **ohne `content`** auf. Schon beim Adapter kam kein Inhalt an. Ob das Modell ihn weglässt oder der llama.cpp-Parser ihn bei großen Dateien verschluckt, ist unklar. Nächster Schritt: ein Lauf mit `--verbose` am Server.

## 3. Kontext: drei Fakten in langem Text wiederfinden

| Modell | größter getesteter Text | gefunden | Prompt-Zeit | wo |
|---|---:|---:|---:|---|
| Inkling (KV q4_0, 192K-Fenster) | 133K Tokens | 3/3 | 95 s | komplett GPU |
| Inkling (KV q8_0, 128K) | 89K | 3/3 | 51 s | komplett GPU |
| Bonsai (KV q4_0, 192K) | 124K | 3/3 | 80 s | komplett GPU |
| Bonsai (KV q8_0, 128K) | 82K | 3/3 | 46 s | komplett GPU |
| Flint (Ollama, 128K) | 90K | 3/3 | 99 s | 99 % GPU |
| Quality (Ollama, 128K) | 82K | 3/3 | 164 s | **55 % CPU** |

- **Grenzen:**
  - Inkling mit F16-KV schafft nur 64K, mit q8_0 128K, mit q4_0 192K, und 256K passt nicht.
  - Bonsai mit F16 schafft 64K, mit q8_0 128K, mit q4_0 192K.
- **Für lange Aufgaben heißt das:** Inkling mit 128K und KV q8_0 passt komplett auf die GPU (15,1 GB) und war im langen Task problemlos. Das ist doppelt so viel Kontext wie heute bei Flint und Quality (64K), bei gleichem oder höherem Tempo.
- **Grenzen des Tests:** Er ist einfach (wörtliche Fakten wiederfinden). Ob die Modelle bei 100K+ auch noch *denken* können, zeigt er nicht.

## 4. GDScript (Godot 4.7.1, `--check-only` nach Projekt-Import)

| Modell | Godot 4 parst fehlerfrei | Godot-3-Altlasten | Fehler |
|---|---:|---:|---|
| Quality | **5/6** | 0 | `:=` auf untypisiertem Wert |
| Flint | 4/6 | **1** (`export var`) | falsche Tween-API |
| Inkling | 3/6 | 0 | C-Ternary `? :`, 2× `:=` auf untypisiertem Wert |
| Bonsai | 1/6 | 0 | erfundene Funktionen (`randi(n)`, `push_debug`, `Font.Weight`) |

Sechs Aufgaben aus deinem Bereich: Touch-Spieler, Zombie-Spawner mit Signalen, Resource-Spielstand, Bau-Menü, JSON-Speichern, Tween-Schadenszahlen. Jedes Modell bekam jede Aufgabe einmal, also sind die Zahlen klein und schwankend. Gemessen wird nur, ob Godot das Skript annimmt, nicht ob es im Spiel richtig funktioniert.

Korrektur in der Nacht: Mein erster Check meldete bei `class_name`-Skripten fälschlich „Identifier not found“, weil das Projekt noch nicht importiert war. Alle Ergebnisse sind mit dem korrigierten Check neu bewertet (`gdscript-v2.jsonl`).

## 5. Was ich am Workflow verbessert habe (alles nur im Benchmark-Teil des Repos)

1. **Tool-Adapter v4** (`benchmarks/tool_adapter_proxy.py`):
   - Er repariert falsch verpackte Aufrufe der Qwen-Werkzeugbrücke `tool_call(name, arguments)`: `args`/`parameters` statt `arguments`, doppelte Verschachtelung, flache Argumente.
   - Einen fehlenden `name` ergänzt er nur, wenn er eindeutig ist.
   - Unit-Test mit den echten Fehlfällen aus der Nacht ist grün.
   - Neu: optionales Upstream-Ziel (nur 127.0.0.1), damit der Adapter auch vor llama-server sitzen kann.
2. **Harness:**
   - Aufgabenordner (`R80_TASKS_DIR`), Runden-Timeout (`CBD_TURN_TIMEOUT`) und Warmup-Aus (`R80_SKIP_WARMUP`) lassen sich einstellen.
   - Spick-Erkennung kennt jetzt auch `bench-hidden` und `/reference`.
3. **Runner v3** (`run_llamacpp_night3.sh`): erst Sicherheitsprobe, dann Ollama entladen und warten, bis die GPU frei ist, dann llama-server starten.
   - Der erste Anlauf des langen Tasks war daran gescheitert (CUDA OOM bei 128K). Diese 3 Inkling-Läufe sind ungültig und nicht gewertet. Die Wiederholung lief sauber.
4. **Neue Werkzeuge:**
   - `needle_context.py` (Kontext-Test)
   - `gdscript_check.py` und `gdscript_recheck.py` (Godot-Syntaxprüfung)
   - der lange Task `colony_sim`

## 6. Recherche

- **Qwen4:** Es gibt nur **Qwen4-Max als Cloud-API** (16.11.), keine offenen Gewichte. Ein offenes 27B ist angekündigt, aber ohne Datum. GGUF-Repos namens „Qwen4-27B“ sind nicht offiziell. Finger weg.
- **Weniger bekannte Kandidaten:**
  - Ternary Bonsai 2.5: getestet.
  - KRAFTON Raon-1-mini: 28,8B/4,3B aktiv, 256K, noch kein GGUF. Beobachten.
  - Aleph Alpha Kolibri 1.1: 75B, Deutsch-Fokus, zu groß für 16 GB.
  - GigaChat4-37B-A4B: Q4 23 GB, NC-Lizenz.
  - Inkling-2-Mini-3D-Coder: LoRA für Three.js, 17,5 GB Q4. Für Godot nicht relevant.

## 7. Was du entscheiden müsstest (nichts davon ist umgesetzt)

| # | Entscheidung | Empfehlung |
|---|---|---|
| E1 | Inkling als zusätzliche Rolle `local-coder`: llama-server als systemd-User-Dienst (128K, KV q8_0, 127.0.0.1) + Tool-Adapter v4 davor + Eintrag in Qwen Code | **Ja, als Testphase**. Flint/Quality bleiben |
| E2 | Lese-Befehle im Workspace erlauben (`ls`, `cat`, `head`, `find`, `rg`; alte Entscheidung B3) | Ja. Bonsai verliert sonst ein Fünftel seiner Läufe, und Flint/Quality profitieren auch |
| E3 | Inkling + godot-ai im echten Godot-Projekt auf einem Branch ausprobieren | Ja, damit Godot die kleinen GDScript-Fehler selbst zurückmeldet |
| E4 | Bonsai behalten (7,7 GB auf `/`) oder löschen | Löschen oder auf die HDD; als Quality-Ersatz noch nicht reif |
| E5 | Ollama auf ≥ 0.40.18 (hat Inkling im Katalog, aber 19 GB mit RAM-Auslagerung) | Nicht nötig für Inkling, wenn E1 über llama-server läuft |

Platz: `/srv/ai/models/gguf/` belegt jetzt 19,9 GB (Inkling 11,8 GB inkl. Draft-Modell, Bonsai 7,7 GB), llama.cpp 0,9 GB.
