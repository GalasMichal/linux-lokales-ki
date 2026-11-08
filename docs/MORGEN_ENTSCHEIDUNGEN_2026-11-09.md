# Entscheidungen für Mike — 09.11.2026

Ergebnis der Nacht vom 08./09.11. Nichts davon ist produktiv ausgerollt. Alles, was Dienste, Produktiv-Config oder Downloads betrifft, wartet auf dein OK. Messwerte stehen in `docs/DEEP_ANALYSE_2026-11-08.md`, `benchmarks/flint-realistic-20261108/SUMMARY.md` und `benchmarks/media-20261108/REPORT.md`.

## A. Schnell entscheidbar (ohne Download, im Repo vorbereitet)

| # | Entscheidung | Was ich vorbereitet habe | Empfehlung |
|---|---|---|---|
| A1 | `ki-tts` als systemd-User-Dienst installieren (Port 8792) | `apps/ki-tts/server.py` hat jetzt eine OpenAI-kompatible Route `/v1/audio/speech`, Texte bis 5000 Zeichen (in Stücken), Tempo 0,5–2,0. Tests 10/10 grün. Die README behauptet, dass der Dienst installiert ist, er ist es aber nicht. | Ja |
| A2 | Open WebUI: TTS-Engine auf `openai`, Base-URL `http://host.containers.internal:8792/v1`, Stimme `de` | Setzt A1 voraus. Danach liest OWUI Antworten mit Piper (Thorsten) vor, statt die Browser-Stimme zu nutzen. | Ja |
| A3 | Open WebUI: Task-Modell auf `local-fast` | Bisher erzeugt das Chat-Modell (eventuell 27B oder Flint) Titel und Tags. Das kostet GPU-Zeit und blockiert. | Ja |
| A4 | Arbeitsplatz: Hochformat 768×1344 / 1344×768 für Bilder freischalten | Code und Test im Repo (`ALLOWED_IMAGE_PAIRS`). Dienst neu starten. | Ja (nötig für 9:16-Shorts) |
| A5 | Versteckte Benchmark-Tests aus dem lesbaren Repo-Pfad verschieben | Qwen darf `/home/mike/**` lesen. Das `peeked`-Flag hat in dieser Nacht 0 Fälle gemeldet, sicher ist es trotzdem nicht. | Ja, z. B. nach `/srv/ai/bench-hidden/` (nur Harness liest) |
| A6 | Open WebUI für Kunden-Setups: `WEBUI_AUTH=True` | Lokal bei dir ist `False` okay (nur 127.0.0.1). In einem Kunden-Setup auf keinen Fall. | In die Kunden-Vorlage, nicht bei dir |
| A7 | Open WebUI: Code-Ausführung | Ist an. Für dich okay, für Kunden nur mit Sandbox. | In die Kunden-Vorlage aus |

## B. Coding-Agent

| # | Entscheidung | Stand | Empfehlung |
|---|---|---|---|
| B1 | `local-flint` (+ Thinking, + Tool-Adapter) als Supervisor/Haupt-Coding-Agent | siehe Abschnitt „Ergebnis 11 Aufgaben“ unten | siehe unten |
| B2 | Tool-Adapter (`benchmarks/tool_adapter_proxy.py`) als Dienst vor Ollama für Flint | Läuft bisher nur im Benchmark. Ohne ihn bricht Flint ab. | Ja, wenn B1 ja |
| B3 | Produktive Scoped-Shell: lesende Befehle (`ls`, `cat`, `head`, `rg`, `git diff/status`) + Tests im Workspace erlauben, alles andere fragen | Strenger Voter ist gefixt (vorher gab er alles frei!). Nur pytest/unittest ist zu streng: Quality scheitert dann früh. | Ja, plus Git-Checkpoint vor jeder Runde |
| B4 | Ollama 0.40.9 → 0.40.14, Qwen Code 0.24.7 → 0.26.7 | Nicht gemacht (Produktiv-Update). Qwen-Code-Patches (Lazy Tools, Ledger) müssen danach neu angewendet und getestet werden. | Ja, aber an einem Tag, an dem du dabei bist |

## C. Bild / Stimme / Video (brauchen Downloads → nur mit deinem Go)

| # | Option | Größe / Lizenz | Nutzen | Empfehlung |
|---|---|---|---|---|
| C1 | **Qwen3-TTS 1.7B VoiceDesign** als Sprecher für Videos | liegt schon im HF-Cache, kein Download | Stimme per Beschreibung („energisch, junger Mann“). Nachttest siehe `benchmarks/media-20261108/REPORT.md` | siehe Report |
| C2 | Mehrsprachiges Embedding + Reranker für OWUI-RAG (z. B. `bge-m3` + `bge-reranker-v2-m3`) | ~2,3 GB + ~2,3 GB, MIT/Apache | Jetzt: `all-MiniLM-L6-v2` (nur Englisch), top_k 3, kein Reranker. Für deutsche Dokumente von Kunden klar schlechter. | Ja, wichtig fürs Angebot |
| C3 | LTX-2.3 (Video mit Ton, längere Clips) | FP8 ~16 GB; empfohlen 64 GB RAM, du hast 32 | Längere/bessere Clips als Wan 2.2 5B (max ~3,4 s). Auf 16 GB VRAM knapp, eventuell nur GGUF/Distilled. | Erst testen, wenn du RAM aufrüstest oder es probieren willst |
| C4 | Chatterbox (MIT) oder CosyVoice2 (Apache) als Alternative/Voice-Cloning | 1–2 GB | Nur falls Qwen3-TTS nicht reicht | Später |
| C5 | Whisper-small (liegt im Cache) für automatische Untertitel aus fertigem Ton | kein Download | Wort-genaue Untertitel statt geschätzt | Ja, nächster Ausbau von `make_short.py` |

## D. Was meinst du mit „interaktiv“?

`apps/short-video/make_short.py` baut heute: Hook in Szene 1 → Szenen → Call-to-Action am Ende („Schreib in die Kommentare…“), große Untertitel, 9:16, 60 s. Echte Interaktivität gibt es auf TikTok/YT nur über Plattform-Funktionen. Möglich sind:

1. **Kommentar-Frage / Umfrage im Video** (eingebaut als CTA; Umfrage-Sticker setzt du beim Upload).
2. **„Wähle A oder B“-Serien**: Teil 1 endet mit Frage, Teil 2a/2b je nach Kommentaren. Das Skript kann Storyboards mit `--storyboard` fortsetzen.
3. **Quiz-Format**: Frage, 3 s Countdown, Auflösung. Ließe sich als Stil-Vorlage einbauen.
4. **YouTube**: Endscreens/Karten verlinken auf Folgeteile (choose-your-path).

→ Sag mir, welche 1–2 Formate du willst, dann baue ich Vorlagen.

## Ergebnis 11 Aufgaben (Coding)

| | gelöst | Zeit für 33 Läufe | Median bis gelöst |
|---|---:|---:|---:|
| Flint + Thinking + Adapter | 21/33 (64 %) | 36 min | 54 s |
| Quality 27B | 22/33 (67 %) | 77 min | 131 s |

**B1-Empfehlung:** Flint als Standard-Coding-Agent und Quality als Eskalation, wenn Flint mit roten Tests oder `tool_runtime` endet. Die Hälfte von Flints Fehlern sind falsche Werkzeug-Parameter. Der Adapter v3 im Repo fängt die häufigsten ab, ist aber noch nicht gemessen. Details: `benchmarks/flint-realistic-20261108/SUMMARY.md`.
