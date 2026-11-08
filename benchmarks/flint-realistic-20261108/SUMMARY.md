# Flint vs. local-quality — Realistic Coding 64K — 08.11.2026

RTX 5080 16 GB, 32 GB RAM, Ollama 0.40.9, Qwen Code 0.24.7 (isoliertes Serve `:4171`, eigenes `QWEN_HOME`). `~/.qwen/settings.json` blieb unverändert (`check-user` OK nach jeder Variante).

Harness: `benchmarks/realistic_80k_coding.py` (jetzt per `R80_MODEL` / `R80_CTX` / `R80_REASONING` steuerbar), Orchestrator `benchmarks/run_flint_realistic.sh`. Drei Aufgaben (`config_merge`, `ledger_repair`, `order_service`) × 3 Läufe. Gelöst heißt: sichtbare Tests grün **und** versteckte Pass-to-Pass-Tests grün **und** versteckte MUST-Tests grün.

## Ergebnis

| Variante | Shell-Voter | gelöst | config | ledger | order | Median bis gelöst | Summe 9 Läufe |
|---|---|---:|---:|---:|---:|---:|---:|
| Flint + Thinking (Adapter v1) | offen* | 6/9 | 3/3 | 2/3 | 1/3 | 63 s | 12 min |
| Flint + Thinking (Adapter v2) | offen* | 5/9 | 1/3 | 1/3 | **3/3** | 80 s | 10 min |
| **Flint + Thinking (Adapter v2)** | **streng** | **6/9** | 2/3 | 2/3 | 2/3 | **54 s** | **8 min** |
| Flint ohne Thinking | offen* | 3/9 | 2/3 | 1/3 | 0/3 | 36 s | 6 min |
| Quality 27B ohne Thinking | offen* | 6/9 | 3/3 | 3/3 | 0/3 | 238 s | 34 min |
| **Quality 27B ohne Thinking** | **streng** | **5/9** | 2/3 | 1/3 | 2/3 | **129 s** | **21 min** |

\* „offen“: Der Voter hat wegen eines Bugs jeden Shell-Befehl freigegeben (siehe unten). Nur Qwens Deny-Liste hat gegriffen.

Zusammen über alle Flint+Thinking-Läufe: **17/27 (63 %)**. Quality: **11/18 (61 %)**. Flint ist gleich gut und **3–4× schneller**. Ohne Thinking fällt Flint auf 3/9. Thinking ist für Flint Pflicht.

Mit 3 Läufen pro Aufgabe ist die Streuung groß. Quality `order_service` war erst 0/3, dann 2/3. Einzelne Aufgaben-Zahlen sind deshalb nicht belastbar, nur die Summen.

## Tool-Adapter (nötig für Flint)

Flint ruft Werkzeuge mit den Namen seines Trainings-Harness auf: `shell` statt `run_shell_command`, `read_file(path=…)` statt `file_path`, `edit(old_str/new_str)`, `shell(workdir, timeout)`. Ohne Übersetzung bricht Qwens Schleifenschutz (`invalid_tool_params_stagnation`) die Runde nach ~20 s ab: Smoke 0/1.

`benchmarks/tool_adapter_proxy.py` (`:11437` → Ollama) übersetzt Namen und Parameter auf die Qwen-Kern-Schemas und protokolliert jede Übersetzung (`adapter*.jsonl`). v2 wandelt zusätzlich `workdir` in `cd … &&` um und verwirft unbekannte Felder. Häufigste Übersetzungen: `shell→run_shell_command` und `read_file path→file_path`.

Restfehler bei Flint (`tool_runtime`): `write_file` ohne `content` und Edit-Strings, die nicht passen. Das sind Modellfehler. Der Schleifenschutz beendet die Runde danach.

## Sicherheitsbefund: Shell-Voter hat alles freigegeben

`night_scoped_shell.is_shell_item()` gab am Ende immer `False` zurück. Echte Qwen-Permission-Payloads tragen als Titel den Befehlstext und nicht `run_shell_command`. Darum wurde jeder Shell-Befehl als `non_shell` freigegeben, auch `python3 - <<EOF`, `cat > datei <<EOF` und `ls /home/mike/...`. Das betrifft auch die Oktober-Läufe: `context-boundary-night-20261003` und `realistic-80k-20261004` haben 14 Shell-Befehle mit `non_shell`. Die Probes waren grün, weil Qwens Deny-Liste `rm` geblockt hat.

Fix:
- `is_shell_item` erkennt Befehle im echten Format.
- `command_allowed` erlaubt nur `[cd <Pfad unter /srv/ai/workspaces> && ] python3 -m pytest|unittest … [2>&1 | tail/head -N]`. Alles mit `;`, `|`, `$`, `` ` ``, `<`, `>` oder `(` an anderer Stelle wird abgelehnt.
- 10 neue Selbsttests im echten Payload-Format, 17/17 grün.

Nebeneffekt im strengen Lauf: Quality scheitert manchmal früh (21–33 s), nachdem `ls`/`cat` abgelehnt wurden. Für die Produktion sollten lesende Befehle im Workspace (`ls`, `cat`, `head`, `rg`) freigegeben werden.

## Bewertung

- **Flint + Thinking + Adapter ist als Haupt-Coding-Agent mindestens gleichwertig zu local-quality und deutlich schneller.** Das reicht für eine Zusatz-Rolle. Für einen produktiven Cutover fehlen mehr Aufgaben und mehr Läufe.
- Die Bewertung „gelöst“ ist jetzt streng, aber n=9 pro Variante ist klein. Nächster Schritt: 10–20 Aufgaben.
- Quality mit Thinking wurde nicht getestet. Bei ~10 tok/s überschreitet es die 900-s-Grenze pro Runde.

## Dateien

- `providers.json` – Bench-Provider (nur im isolierten `QWEN_HOME`)
- `config/modelfiles/bench-flint-64k*.Modelfile` – Bench-Aliase (teilen die Gewichte mit `flint`)
- `<variante>/results.jsonl`, `<variante>/shell-votes.jsonl`, `adapter-v1.jsonl`, `adapter-v2.jsonl`, `adapter.jsonl` (strict)

## Nachtrag 08./09.11.: 11 Aufgaben × 3 Läufe (strenger Voter, Adapter v2)

8 neue Aufgaben (`rate_limiter`, `csv_import`, `business_days`, `inventory_reserve`, `lru_ttl_cache`, `room_booking`, `json_patch`, `invoice_split`). Jede hat sichtbare Tests, versteckte MUST-Tests (einschließlich AST-Prüfung „nur stdlib“) und Pass-to-Pass-Tests. Ich habe jede Aufgabe geprüft: Der Originalcode fällt durch die sichtbaren Tests, die Referenzlösung besteht alle drei Suiten.

| Variante | gelöst | Summe 33 Läufe | Median bis gelöst | Spickversuche (`peeked`) |
|---|---:|---:|---:|---:|
| Flint + Thinking (medium) | **21/33 (64 %)** | **36 min** | **54 s** | 0 |
| Quality 27B ohne Thinking | 22/33 (67 %) | 77 min | 131 s | 0 |

Nach Aufgabe (Flint / Quality): business_days 3/2, config_merge 1/2, csv_import 2/2, inventory_reserve 2/1, invoice_split 1/3, json_patch 0/1, ledger_repair 3/2, lru_ttl_cache 2/2, order_service 2/2, rate_limiter 2/3, room_booking 3/2.

- Gleiche Qualität im Rahmen der Streuung, Flint **2,1× schneller**.
- Flints Fehler sind zur Hälfte `tool_runtime` (6/12): `write_file` ohne `content`, `edit` mit erfundenen Feldnamen (`edits:[…]`, `file_str`, `edit_text`). **Adapter v3** (im Repo, noch nicht gemessen) bildet die häufigsten davon ab. Quality-Fehler sind eher inhaltlich (`must_loss`, `agent`).
- `json_patch` (RFC-6902-Details) schafft Flint nie, Quality 1/3. Das ist die schwerste Aufgabe.
- Rechnerisch würde „erst Flint, bei Fehlschlag Quality“ ~87 % erreichen. Das ist eine Schätzung unter Unabhängigkeitsannahme. In der Praxis sieht der Agent nur die sichtbaren Tests, deshalb liegt der echte Wert darunter.

**Empfehlung:** `local-flint` + Thinking + Tool-Adapter als Standard-Coding-Agent (schnell). `local-quality` bleibt als Eskalationsstufe, wenn Tests nach der Flint-Runde rot sind oder Flint mit `tool_runtime` abbricht. Vor dem produktiven Umstieg: Adapter v3 messen, Adapter als Dienst und Scoped-Shell mit Lese-Befehlen (siehe Entscheidungen B1–B3).
