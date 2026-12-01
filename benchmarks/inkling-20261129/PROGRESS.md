# Nachtlauf 29./30.11. – Fortschritt

Wird während der Nacht laufend aktualisiert. Der Endbericht folgt in `SUMMARY.md`.

## Plan
1. llama.cpp b12847 (CUDA, offizielles Release) unter `/srv/ai/apps/llama.cpp-b12847` – **fertig**, erkennt die RTX 5080
2. Downloads auf SSD (`/srv/ai/models/gguf/`, die HDD ist gerade nicht eingehängt):
   Inkling 2 Mini IQ3_S (11,4 GB) + Ternary Bonsai 2.5 27B Q2_0 (7,7 GB) – läuft
3. Smoke-Test: Werkzeugaufrufe über Qwen Code (unser echter Workflow)
4. Coding-Benchmark 11 Aufgaben × 3 Läufe, 64K, gleiche Bedingungen wie Flint (21/33, 36 min) und Quality (22/33, 77 min)
5. Kontext-Test: maximaler Kontext im Grafikspeicher + Nadel-Test (3 Fakten in 16K–256K Text) für alle Modelle
6. Langer Task mit großem Kontext
7. Bericht

## Recherche (erledigt)
- **Qwen4:** Bisher nur **Qwen4-Max als Cloud-API** (16.11.), keine offenen Gewichte. Ein offenes 27B ist angekündigt, aber ohne Datum. Die „Qwen4-27B-GGUF“-Repos, die im Netz kursieren, sind nicht offiziell. Finger weg.
- Zusätzlich getestet wird **Ternary Bonsai 2.5 27B**: Das ist dein Qwen3.8-27B in 7,7 GB (statt 17 GB), passt mit großem Kontext komplett auf die GPU und hat laut Hersteller 75,6 % SWE-bench Verified.
- Beobachten, für 16 GB aber noch nicht praktikabel: KRAFTON Raon-1-mini (28,8B/4,3B aktiv, 256K, noch kein GGUF), Aleph Alpha Kolibri 1.1 (75B, Deutsch-Fokus, zu groß), GigaChat4-37B-A4B (Q4 23 GB, NC-Lizenz).

## Log
- 21:50 Start, llama.cpp installiert, Downloads gestartet
- 22:00 Bonsai geladen (7,7 GB). Kontext-Test Flint: **3/3 Fakten gefunden bei 22K, 45K und 90K Tokens** (Prompt-Tempo ~900 Tok/s, ~14,9 GB VRAM). Quality läuft.
- 22:10 Quality: 3/3 bei 21K, 41K, 82K Tokens. Ab 64K liegt aber fast die Hälfte im RAM: 82K brauchen 164 s Prompt.
- 22:15 Inkling Smoke: Werkzeugaufrufe sauber (richtige Namen, ohne Adapter-Tricks), ~97 Tok/s Ausgabe.
- 22:25 Inkling Kontext: 3/3 bei 44K (19 s), 89K (51 s, KV q8_0) und **133K Tokens (95 s, KV q4_0), alles im Grafikspeicher**. 256K passt nicht mehr. Mit F16-KV ist bei 64K Schluss.
- 22:30 Start Coding-Benchmark Inkling (11×3, 64K, reasoning medium)
- 22:24 Inkling-Benchmark: **9/9 gelöst** (business_days, config_merge, csv_import), je 24–49 s pro Aufgabe. Zum Vergleich: Flint lag hier bei 6/9.
- 22:47 Inkling-Benchmark: **24/24 gelöst** (Rest läuft). Ich habe nachgeprüft, dass es nicht schummelt: keine Zugriffe auf versteckte Tests, sauberes Lesen → Schreiben → pytest.
- Neuer **langer Task `colony_sim`** (Überlebens-Kolonie: Lager mit Obergrenzen, Gebäude, Arbeiter, Ausbau, Produktion pro Runde, Hunger/Moral, Speichern/Laden über 3 Dateien). 4 sichtbare + 2 Basis- + 18 versteckte Tests. Die Referenzlösung besteht alle, der Ausgangscode fällt durch. Die versteckten Tests liegen jetzt außerhalb von /home unter `/srv/ai/bench-hidden/` (Entscheidung A5 umgesetzt).
- Warteschlange (`run_night_queue_20261129.sh`): Bonsai 11×3 → langer Task mit Inkling 128K, Bonsai 128K, Flint 64K, Quality 64K (je 3 Läufe, bis 40 min pro Lauf).
- Kleine Verbesserungen am Harness: Tool-Adapter kann jetzt auch vor llama-server sitzen, Warmup lässt sich abschalten (spart 45 s pro Lauf), Aufgaben-Ordner und Runden-Timeout lassen sich per Variable einstellen.
- 22:55 Erster Fehlschlag bei Inkling (room_booking Lauf 1). Ursache ist **unser Workflow, keine Coding-Schwäche**: Qwen Code lädt Werkzeuge über die Brücke `tool_call(name, arguments)`. Inkling packte den Aufruf zweimal falsch (`args.arguments` bzw. ohne `name`). Danach wollte es eine Datei per `cat > datei <<EOF` schreiben, was der strenge Shell-Voter korrekt blockiert. Daraufhin hat Qwen die Runde abgebrochen.
  → **Tool-Adapter v4** repariert solche Brücken-Aufrufe jetzt automatisch: `args`/`parameters` → `arguments`, Entschachteln, und `name` nur dann ergänzen, wenn er eindeutig ist (command → Shell, file_path+content → write_file …). Unit-Test mit den echten Fehlfällen ist grün. Ab Bonsai ist v4 aktiv.
- 22:57 **Inkling fertig: 32/33 gelöst (97 %) in 17,6 min, Median 31 s pro Aufgabe.** Jede Aufgabe außer room_booking 3/3, auch json_patch (Flint 0/3, Quality 1/3). Der eine Fehlschlag war das Brücken-Problem (siehe oben). 0 Spickversuche.
  Zum Vergleich (gleicher Harness, 8.11.): Flint 21/33 in 36 min, Quality 22/33 in 77 min.
- 22:57 Bonsai 11×3 gestartet (Adapter v4, Warmup aus)
- 23:35 **Bonsai fertig: 25/33 (76 %) in 34,8 min**, Median 52 s. Damit besser als Flint (21) und Quality (22), aber klar hinter Inkling (32).
  Bei 6 der 8 Fehlschläge ist die Ursache dieselbe: Bonsai liest Dateien gern per `ls … && cat …` oder `find … | head`. Der strenge Voter blockt das, und Bonsai gibt danach auf, statt das Lese-Werkzeug zu nehmen. Echte Coding-Fehler: nur 2 (1× MUST verletzt, 1× Tool-Fehler). Mit freigegebenen Lese-Befehlen (Entscheidung B3) wäre Bonsai deutlich besser.
- 23:35 Langer Task gestartet: Inkling 128K (KV q8_0)
- PC-Wachhaltung aktiv (systemd-inhibit bis Testende + Claude-App)
- 23:45 **Panne beim langen Task (meine, nicht die der Modelle):** Bei 128K belegt llama-server ~15,1 GB. Mein Runner hat die Sicherheitsprobe gestartet, *nachdem* der Server lief. Die Probe lädt `local-fast` in Ollama, und beim ersten Inkling-Aufruf gab es CUDA out of memory. Alle 3 Inkling-Läufe sind deshalb ungültig (Inkling kam gar nicht zum Arbeiten). Bonsai konnte bei 128K gar nicht erst starten.
  → **Runner v3:** erst Probe, dann Ollama entladen, warten bis die GPU frei ist (< 2,5 GB), dann llama-server. Die Wiederholung für Inkling und Bonsai (128K, KV q8_0) läuft nach Flint und Quality. Danach folgen GDScript und Bonsai-Kontext. Die 64K-Läufe von vorhin sind nicht betroffen (dort genug Luft).
- 23:44 Langer Task Flint läuft (Ollama, nicht betroffen)
- 23:56 Langer Task **Flint: 0/3**. Bester Lauf: sichtbare Tests grün, 15/18 versteckte, nach 8 min. Die anderen zwei brachen nach 1–2 min ab.
- 00:47 Langer Task **Quality: Lauf 2 gelöst (18/18), aber nach 40 min**, ganz knapp vor dem Zeitlimit. Lauf 1 brach nach 36 s mit Tool-Fehler ab. Lauf 3 läuft.
- Auswertungsskript `summarize.py` erstellt alle Tabellen für den Bericht.
- 00:48 Langer Task Quality endgültig: **1/3** (gelöst nach 40 min, 2× Abbruch).
- 00:53 Langer Task **Inkling 128K (Runner v3): 2/3 gelöst, je 18/18 versteckte Tests, in 89 s und 76 s** (Quality brauchte 40 min, Flint 0/3). Fix bestätigt: GPU vor Start 1,4 GB, mit 128K geladen 15,1 GB, kein OOM.
  Lauf 3: Inkling rief `write_file` dreimal **ohne `content`** auf. Das Argument kam beim Adapter schon gar nicht an, deshalb bricht Qwen ab. Ob Inkling den Inhalt weglässt oder der llama.cpp-Parser ihn bei großen Dateien verschluckt, lässt sich aus den Logs nicht sagen. Nächster Schritt dafür: ein Lauf mit Debug-Log des Servers.
- 00:53 Langer Task Bonsai 128K läuft
- 01:00 Langer Task Bonsai 128K: 0/3 (2× 17/18 in ~2,5 min, 1× Policy-Abbruch).
- 01:20 GDScript (korrigierter Check): Quality 5/6, Flint 4/6, Inkling 3/6, Bonsai 1/6.
- 01:25 Bonsai Kontext: 3/3 bei 82K (KV q8_0) und 124K (KV q4_0), komplett GPU.
- 01:30 **Fertig. Endbericht: `SUMMARY.md`.**
