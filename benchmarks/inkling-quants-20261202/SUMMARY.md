# Nachttest 2./3.12.2026: drei Inkling-2-Mini-Quants

RTX 5080 16 GB. Gleiche Bedingungen für alle drei Quants:
- **Einstellungen wie local-coder:** llama.cpp b12847, 128K, KV q4_0, `--fit on -fitt 768`.
- **Agent:** Qwen Code 0.29.1 (Live-Binary) in einem isolierten Test-HOME, Auto-Memory aus, Reasoning `medium`.
- **Nicht geändert:** local-coder.service, Live-Qwen und `~/.qwen/settings.json`. Die Prüfung `check-user` war nach jeder Phase OK.

Geprüfte Dateien (sha256 gegen Hugging Face geprüft):

| Name | Datei | Größe | Besonderheit |
|---|---|---:|---|
| GSQ-RCO (live) | `Inkling-2-Mini-GSQ-RCO-IQ3_S.gguf` | 11,43 GB | bisheriger local-coder |
| Mungert | `Inkling-2-Mini-iq3_s.gguf` | 11,09 GB | imatrix, wichtige Tensoren höher quantisiert |
| jakemannix | `Inkling-2-Mini-FF1024-ZS-imatrix-Q3_K.gguf` | 10,52 GB | 11 % der Experten-Neuronen entfernt (FF 1152 → 1024) |

## Ergebnis

| | GSQ-RCO (live) | Mungert IQ3_S | jakemannix FF1024 |
|---|---:|---:|---:|
| Coding 11×3 (64K) | **32/33** | 31/33 | 30/33 |
| Langer Task `colony_sim` ×3 (128K) | **3/3** | **3/3** | 2/3 |
| App-Aufgaben ×6 (lockerer Prüfer) | **5/6** | 3/6 | 3/6 |
| – Kanban-App | **3/3** | 2/3 | 1/3 |
| – Präsentation | 2/3 | 1/3 | 2/3 |
| Tempo nachts (GPU fast leer), 28K-Prompt | 2 571 / 102 Tok/s | 2 506 / 96 Tok/s | 2 684 / 102 Tok/s |
| Tempo tagsüber (Desktop belegt ~2,7 GB), 28K | 1 489 / 42 Tok/s (1.12.) | – | 1 865 / 67 Tok/s (Kurztest 2.12.) |

**Meine Meinung:** **GSQ-RCO bleibt der local-coder.** Es ist in allen drei Bereichen gleich gut oder besser.
- **Mungert:** genauso schnell, aber nicht besser. Für einen Wechsel gibt es keinen Grund.
- **jakemannix:**
  - Es ist knapp 1 GB kleiner. Tagsüber, wenn Claude, Cursor und Brave Grafikspeicher belegen, muss GSQ-RCO Teile in den RAM auslagern und kommt nur auf 42 Tokens/s. jakemannix schafft dann 67 Tokens/s.
  - Dafür verliert es messbar Qualität: Coding 30 statt 32 von 33, langer Task 2 statt 3 von 3, Kanban-App 1 statt 3 von 3.
  - Als eigener „schneller Coder“ wäre es eine Option. Als Ersatz taugt es nicht.
- **Stichprobe klein:** Je Quant gab es 3 bis 6 App-Läufe. Ein Unterschied von 1 oder 2 Läufen kann Zufall sein. Die Richtung ist aber in allen drei Bereichen dieselbe.

## Die neuen App-Aufgaben

Beide Aufgaben liegen unter `/srv/ai/bench-hidden/app_tasks/` und sind mit einer Referenzlösung und absichtlich eingebauten Fehlern geprüft. Jeder eingebaute Fehler wird erkannt.

- **`kanban_app`:** Das Modell baut eine App von Grund auf:
  - einen Python-Server (nur Standardbibliothek) mit JSON-API und Speicherung in einer Datei (atomar);
  - ein Frontend in HTML/JS mit drei Spalten, Zählern, Knöpfen zum Verschieben, Drag-and-drop, Filter, WIP-Limit (höchstens 3 in „doing“) und Fehleranzeige.
  - Geprüft wird mit 12 versteckten Tests. Die Hälfte davon klickt in einem echten Headless-Chromium (CDP).
- **`slide_deck`:** Ein Generator macht aus `content.json` eine eigenständige HTML-Präsentation. Geprüft werden 9 versteckte Tests:
  - Titel- und Agenda-Folie;
  - Aufteilen langer Listen nach 6 Punkten;
  - Tabellen, Bilder als data-URI und versteckte Sprechernotizen;
  - Escaping von `<script>`;
  - Pfeiltasten, Home/End, Zähler und `#3` in der Adresse;
  - Folie füllt das Fenster, Schrift mindestens 20px, kein Text läuft über den Rand.
  - Zusätzlich wird ein zweiter, unbekannter Inhalt gebaut, damit nichts auf das Beispiel zugeschnitten ist.

**Typische Fehler der Modelle:**
- Kanban: Die Fehlermeldung beim WIP-Limit wird sofort wieder gelöscht. Positionen bekommen nach dem Verschieben Lücken.
- Präsentation: Text läuft über den Folienrand (`test_layout`). Notizen erscheinen auch auf den Fortsetzungsfolien.

Alle Läufe haben die sichtbaren Tests bestanden, eine lauffähige App gab es also jedes Mal. Bildschirmfotos einer Lösung von GSQ-RCO liegen in `screenshots/`. Optisch ist das schlicht und sauber, aber kein Design.

## Wichtiger Befund: Inkling gibt nach einem abgelehnten Befehl auf

Im ersten Durchlauf (strenger Prüfer: nur `pytest` erlaubt) schafften die App-Aufgaben nur 0 bis 1 von 4. Fast jeder Fehlschlag sah gleich aus:
1. Inkling will mit `ls … && file …`, `mkdir` oder `cat > datei <<EOF` arbeiten.
2. Der Prüfer lehnt ab.
3. Inkling **beendet die Runde**, statt das Datei-Werkzeug zu nehmen.

Das betrifft auch 5 der insgesamt 6 Coding-Fehlschläge (alle von Mungert und jakemannix; der eine Fehlschlag von GSQ-RCO ist ein echter Must-Fehler). Für den zweiten Durchlauf gibt es deshalb den Modus `BENCH_VOTER=lenient` in `night_scoped_shell.py`:
- erlaubt normale Arbeitsbefehle;
- sperrt `sudo`, `curl`, `wget`, `pip`, `npm`, `rm`, `systemctl`, `kill` usw. sowie Pfade unter `/home`, `/etc` und `/srv` außerhalb von `/srv/ai/workspaces`;
- der Standard bleibt der strenge Modus.

Mit dem lockeren Prüfer kam keine solche Ablehnung mehr vor, außer einer einzigen. Die Ergebnisse oben stammen aus diesem zweiten Durchlauf.

Für den echten Einsatz heißt das: Lehnst du im KI-Arbeitsplatz einen Befehl ab, hört Inkling eher auf, als einen anderen Weg zu suchen. Dann hilft ein kurzer Satz wie „nimm write_file statt der Shell“.

## Änderungen am Harness

- `realistic_80k_coding.py`:
  - versteckte Tests mit `R80_PYTEST_TIMEOUT` (Standard 60 s);
  - eine Zeitüberschreitung zählt als Fehlschlag, statt den Lauf abzubrechen.
- `night_scoped_shell.py`: optionaler Modus `BENCH_VOTER=lenient`, siehe oben.
- `run.sh`:
  - wartet auf laufende Bildjobs;
  - beendet ein **untätiges** ComfyUI (3 min ohne neue Aufträge), so wie der Moduswechsel im KI-Arbeitsplatz. Am 2.12. lief es seit 21:19 ohne Aufträge und belegte 12 GB;
  - Phasen über `PHASES`, `APP_DIR` und `APP_RUNS` wählbar, Probelauf mit `SMOKE=1`.

## Dateien

- `run.sh`, `start_server.sh`, `speed.py`: Ablauf, Server-Start mit ComfyUI-Wächter, Tempo-Test.
- `<quant>/coding|long|app|app-lenient/`: Ergebnisse (`results.jsonl`, `<aufgabe>-r<n>-a1.json`, Qwen-Sitzungen in `qwen-home/`).
- `<quant>/speed.json`, `<quant>/llama-server.log`: Tempo und Server-Log. Der zweite Durchlauf hat `speed.json` mit fast gleichen Werten überschrieben.
- `orchestrator.log` (erster Durchlauf), `orchestrator-app-lenient.log` (zweiter Durchlauf), `orchestrator-smoke*.log` (Probeläufe).
- Die fertigen Apps und Präsentationen liegen unter `/srv/ai/workspaces/inkling-quants-20261202/<quant>/<phase>/`.
