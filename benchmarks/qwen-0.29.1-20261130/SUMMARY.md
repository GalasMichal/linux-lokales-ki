# Nachttest Qwen Code 0.29.1 (30.11./1.12.2026)

Nur getestet, **nicht umgeschaltet**. Live bleibt Qwen Code 0.24.7 unter `/srv/ai/apps/qwen-code`. `qwen-code-web.service` und `~/.qwen/settings.json` sind unverändert (SHA vorher und nachher `0c4db0ec…05eb`).

- **Test-Tree:** `/srv/ai/apps/qwen-code-0.29.1-test/` (Wrapper `bin/qwen`, eigenes Test-HOME `qwen-home/`, Logs `logs/`), 331 MB
- **Tarball:** `/srv/ai/cache/qwen-code-0.29.1/qwen-code-linux-x64.tar.gz`, SHA256 `724ffe24194a77dfe92667d867d600c87cda3d57532a89358946cc96e879ab9c`. Stimmt mit `SHA256SUMS` aus dem Release und dem GitHub-Digest überein.
- **Stock-Chunks vor dem Patchen:** `/srv/ai/cache/qwen-code-0.29.1/stock-chunks/`

## 1. Sicherheitsbefunde (zuerst lesen)

Der KI-Arbeitsplatz-Proxy (`/srv/ai/apps/ki-workplace/server.py`, Port 8791) sperrt bisher nur `/workspace/auth/*` und prüft das Modell bei `POST /session` und `POST /session/<id>/model`. Alles andere reicht er ungeprüft an Qwen durch. Qwen selbst vertraut jedem Aufruf von 127.0.0.1 voll (`trusted loopback mode`). Der Proxy ruft Qwen von 127.0.0.1 auf. Damit kann alles, was den Proxy erreicht (also auch eine Seite im eingebetteten Web-Shell-Fenster), diese Wege benutzen.

Getestet habe ich mit dem echten Proxy-Code aus `server.py` (nur die Proxy-App, eigener Port 18791) vor dem 0.29.1-Test-Serve. Gefährliche Aufrufe habe ich **nicht** ausgelöst, nur harmlose (ungültige Werte, `disable` bei ausgeschalteter Funktion) oder lokale Testmodelle.

### Neu in 0.29.1, vom Proxy nicht gesperrt

| Endpunkt | Was er macht | Belegt |
|---|---|---|
| `POST /remote-access/enable` (auch `disable`, `reveal`, `reset-token`, `origins`) | Öffnet einen **zweiten Listener im LAN** (z. B. `192.168.178.26`) mit Token. `GET /remote-access` meldet über den Proxy `canManage: true`. | `POST /remote-access/disable` ging durch den Proxy und wurde von Qwen ausgeführt |
| `POST /auth/subscription/flows`, `/auth/subscription/model`, `/revoke`, `/userinfo`, `POST /workspaces/<ws>/auth/subscription` | **Qwen-Abo-Login (Cloud)** und Umschalten auf das Cloud-Abo-Modell, schreibt Settings | Route vorhanden, Code gelesen; `GET /auth/subscription` liefert über den Proxy `enabled: true` |
| `POST /auth/weixin/flows`, `/auth/weixin/revoke` | WeChat-Login für Kanäle | Route vorhanden |
| `POST /web-shell/pairing`, `/web-shell/pairing/exchange`, `DELETE /web-shell/devices/<id>` | Geräte-Kopplung für die Web-Shell | Route vorhanden |
| `POST /workspaces/<ws>/trust/grant`, `/workspace/trust/grant` | Ordner als vertrauenswürdig markieren | Route vorhanden |
| `POST /workspaces/<ws>/models/reload`, `/workspaces/<ws>/settings/vision-bridge` | Modell-Provider neu laden, Vision-Modell in Settings schreiben | Route vorhanden |
| `POST /live/setup/install`, `/live/start` u. a. | „Live Conversations“; lädt einen Host von `qwen-code-assets` (OSS) nach (macOS-Pfad, auf Linux vermutlich wirkungslos) | Code gelesen |

Insgesamt hat 0.29.1 **72 neue HTTP-Pfade** (Liste: `routes-0.24.7-vs-0.29.1.tsv`, ermittelt per `OPTIONS` gegen 0.24.7 und 0.29.1).

### Schon in 0.24.7 offen (betrifft das **heutige Live-System**)

| Lücke | Beleg |
|---|---|
| `POST /session` mit `startupConfig.modelServiceId` umgeht die Modellsperre. Der Proxy prüft nur das alte Feld `modelServiceId`. | Mit `bench-qwen38-27b-16k(openai)` (lokal, harmlos) gegen 0.24.7 **und** 0.29.1: `modelApplied: true`. Mit einem Cloud-Modell ginge es genauso. |
| `POST /session/<id>/approval-mode` (`mode: "yolo"`, `persist: true`) und `approvalMode` bei `POST /session` gehen durch. | Mit ungültigem Wert getestet: Antwort kommt von Qwen (400), nicht vom Proxy. Gültig wäre `yolo`. |
| `POST /workspace/settings`, `POST /workspaces/<ws>/settings`, `PATCH/DELETE /workspace/models`, `POST /daemon/update/prepare` + `/restart`, `POST /session/<id>/shell` (bei uns per Flag aus) gehen durch. | Routen in beiden Versionen vorhanden |
| `GET /workspaces/<ws>/providers` liefert die Provider-Liste **ungefiltert** (inkl. `qwen-oauth`). | Route in beiden Versionen |

**Folge:** Die Zusage „nur local-fast/quality/coder, kein Cloud-Login, kein YOLO“ hält der Proxy schon heute nicht vollständig. Mit 0.29.1 käme die LAN-Freigabe und der Abo-Login dazu.

### Weitere Beobachtungen

- 0.29.1 **speichert einen Modellwechsel dauerhaft** in `settings.json` (`model.name` im Test-HOME stand danach auf `local-coder`). Im Live-Betrieb würde ein Wechsel im Arbeitsplatz also `~/.qwen/settings.json` ändern. Bei 0.24.7 nicht gegengeprüft.
- **Auto-Memory** ist in 0.29.1 standardmäßig an (`memory.enableManagedAutoMemory`, `enableManagedAutoDream`). Nach jeder Runde laufen bis zu 4 zusätzliche Modellaufrufe (Extractor, Dreamer), vor jeder Runde eine Speicher-Auswahl. Alles lokal, schreibt aber Dateien unter `<QWEN_HOME>/memories` und `projects/*/memory`. Wichtig für local-coder, siehe Abschnitt 4.
- 0.29.1 komprimiert Antworten mit gzip. Daran scheitert der Proxy heute (siehe Abschnitt 2).

## 2. Proxy kompatibel? **Nein, nicht ohne Änderung.**

| Prüfung | 0.29.1 |
|---|---|
| `GET /workspace/providers`: Format `providers[].models[].modelId/baseUrl`, `current.modelId/baseUrl/authType` | gleich (neu: `configurationKey`, `isRuntime`, `kind`, `status`) |
| `filter_local_qwen_providers()` auf die echte Antwort | **ok:** übrig bleiben genau `local-quality`, `local-fast`, `local-coder` (openai), `qwen-oauth` fliegt raus |
| Proxy liefert `GET /workspace/providers` | **kaputt: HTTP 500.** 0.29.1 antwortet gzip-komprimiert, weil aiohttp selbst `Accept-Encoding: gzip, deflate` setzt (das `headers.pop("Accept-Encoding")` reicht nicht). `json.loads` scheitert. Folge: Modellauswahl im Arbeitsplatz leer. |
| `POST /session/<id>/model` (Feld `modelId`) | unverändert, Sperre greift (Cloud/Bench → 403, `local-coder(openai)` → 200) |
| `POST /session` (Feld `modelServiceId`) | unverändert, Sperre greift; **aber** `startupConfig.modelServiceId` umgeht sie (alt) |
| `/workspace/auth/*` | weiter gesperrt (403) bzw. von uns beantwortet |
| `tests/test_ki_workplace.py` | 39 passed |

**Nötige Änderungen** (Vorschlag, nicht eingespielt): `proxy-fix/proxy-fix.diff` gegen den Live-`server.py`, fertige Datei `proxy-fix/server.proposed.py`.

1. Provider-Abruf mit `Accept-Encoding: identity` (behebt HTTP 500); dasselbe Filtern auch für `/workspaces/<ws>/providers` und `/workspaces/<ws>/auth/providers`.
2. Sperrliste für Änderungen: `/auth/*`, `/workspaces/<ws>/auth/*`, `/remote-access*`, `/web-shell/pairing|devices`, `/daemon/update*`, `/live*`, `/workspace(s)/…/settings*`, `/workspace/models`, `/workspaces/<ws>/models/reload`, `…/trust/grant|request`, `/session/<id>/shell`. Achtung: `request.path` ist dekodiert, `%2F` im Workspace wird zu `/`, deshalb `.+` statt `[^/]+`.
3. `startupConfig.modelServiceId` gegen die Modell-Liste prüfen.
4. Freigabemodus nur `default` oder `plan`, ohne `persist` (`/session/<id>/approval-mode` und `approvalMode` bei `POST /session`).

`proxy-fix/check_proxy_fix.py` prüft 33 Fälle: Live-Code falsch bei **20 von 33**, Vorschlag bei **0**. Die Punkte 2–4 schließen auch Lücken, die **heute schon** mit 0.24.7 bestehen. Ich würde den Fix unabhängig vom Update einspielen. Danach im Arbeitsplatz prüfen, ob die Web-Shell noch alles kann, was du brauchst (z. B. Sprache umstellen geht dann nicht mehr, weil `/workspaces/<ws>/settings` gesperrt ist).

Langfristig besser: eine **Erlaubt-Liste** statt Sperrliste, weil jedes Qwen-Update neue Pfade bringt (diesmal 72).

## 3. Patch-Status

Die Chunk-Dateien heißen in 0.29.1 anders, die Stellen gibt es noch. Neue Patcher: `patches/qwen-code/0.29.1/`. Nur im Test-Tree eingespielt, `node --check` ok.

| Patch | 0.29.1-Datei | Ergebnis | Begründung |
|---|---|---|---|
| ToolSearch MCP-Alias (`select:<kurzname>`) | `chunk-PJNFTNKZ.js` | **übertragbar** (angepasst) | Upstream löst immer noch nur Groß/Klein auf (`resolveRegisteredToolName`), keine MCP-Kurznamen. `collectCandidates` prüft jetzt zusätzlich `isToolDeclared`. Live getestet: `select:knowledge_search` und `select:memory_load` → `mcp__local-tools__…` |
| Registry-Kurzname beim Aufruf | `chunk-RRL3IGYS.js` | **übertragbar** (angepasst) | Variablen heißen `name2`; die Prüfung auf deklarierte Namen steckt jetzt in `toolCallRefusal()` |
| Git-Snapshot weglassen | `chunk-XWMXBHCH.js` | **übertragbar** (1:1) | Anker unverändert |
| Compact-State-Ledger | `chunk-RRL3IGYS.js` | **übertragbar** (angepasst), **Compact selbst nicht live getestet** | `postProcessSummary` hat einen 2. Parameter; `estimateContentTokens()` gibt es nicht mehr → Einsparung jetzt über JSON-Länge/4. Snippet-Unit-Test mit der 0.29.1-Node: grün. Upstream hat jetzt „microcompact“ (alte Tool-Ergebnisse leeren). Das überschneidet sich mit unserem Kürzen, ersetzt aber den Ledger (welche Tools schon liefen) nicht. |
| Compact-Continuity (Prompt-Patch) | – | **nicht nötig** | War nie live (nur 0.24.2, abgelöst durch den Ledger) |

SHA der Chunks (Stock → gepatcht) stehen im Skriptentwurf `scripts/upgrade-qwen-0.29.1.sh`.

## 4. Funktions- und Benchmarkergebnis

Test-Serve wie der Dienst (`serve --web --http-bridge --telemetry=false`, 1 Session, Workspace `/srv/ai/workspaces`) auf 127.0.0.1:4172, Test-HOME mit Kopie der Settings. Shell aus, `approvalMode: default`, MCP `trust: false`. Rückfragen kamen wie erwartet und wurden einzeln bestätigt (`proceed_once`). Scratch-Workspace `/srv/ai/workspaces/qwen-0291-func/`. Belege: `func/`.

| Fall | local-quality | local-coder (Inkling) |
|---|---|---|
| Lesen (`info.txt`, Zahl nennen) | ok, 99 s (inkl. Laden) | ok, 12 s* |
| Schreiben (Datei anlegen / `calc.py` reparieren) | ok, 72 s | ok, 11 s* |
| Lazy Tools: `tool_search select:knowledge_search` → `knowledge_search` | ok, 66 s | ok, 11 s* |
| Lazy Tools: `select:memory_load` → `memory_load` | ok, 105 s | – |

\* Erst **nach Abschalten von Auto-Memory** (siehe unten), mit eigenem Inkling-Server.

### Zwei Probleme mit local-coder

1. **Auto-Memory blockiert Inkling (neu in 0.29.1, Blocker).** Vor jeder Runde fragt 0.29.1 das Sitzungsmodell, welche Memories passen (`purpose: auto-memory-recall`, `tool_choice: required`, `max_tokens: 32000`). Inkling bleibt darin hängen und erzeugt 32 000 Tokens (~6 min). Qwen bricht nach 30 s ab, aber der Tool-Adapter gibt den Abbruch nicht an llama-server weiter. Der einzige Slot ist blockiert, die eigentliche Anfrage wartet. Drei Läufe, dreimal reproduziert. Sobald Memories existieren, passiert das jede Runde (im echten `~/.qwen` gibt es welche). Mit `memory.enableManagedAutoMemory: false` und `memory.enableManagedAutoDream: false` kommt keine solche Anfrage mehr, auch mit Kopie deiner echten Memories. Alle drei Fälle laufen dann in ~11 s.
   - Gegenmittel für den Fall eines Updates: diese zwei Settings setzen. Zusätzlich sinnvoll: der Adapter sollte bei Client-Abbruch die llama-Anfrage abbrechen und `max_tokens` bei `tool_choice: required` deckeln.
2. **local-coder startet nicht, wenn der Desktop viel VRAM belegt (nicht 0.29.1).** Claude Desktop, Cursor, Brave usw. belegten 2,6 GB, frei waren nur ~13,6 GB. `local-coder.service` wartet auf 14 000 MiB und gibt nach 600 s pro Anfrage auf. Das trifft auch 0.24.7. Für den Test habe ich Inkling deshalb wie im Vergleichslauf mit **64K** selbst gestartet (`llama-server` :8096 + Adapter :11439, Provider `bench-llama` nur im Test-HOME). Mit 64K belegte das ~12,2 GB.

### Coding-Benchmark (11 Aufgaben × 1, Inkling 64K, Reasoning medium, strenger Voter)

Gleicher Harness wie `inkling-20261129` (isoliertes Serve, Shell nur `python3 -m pytest/unittest`), aber Qwen 0.29.1 mit unseren Patches und Auto-Memory aus. Die Shell-Voter-Proben (erlaubt/verboten) liefen gegen 0.29.1 korrekt.

| | 0.29.1 (heute, 11×1) | 0.24.7 (29.11., 11×3) |
|---|---:|---:|
| gelöst | **10/11** | 32/33 |
| Zeit | 6,5 min (Median 33 s je Aufgabe) | 18 min |
| `json_patch` (schwerste) | gelöst (76 s) | 3/3 |

- Fehlschlag `ledger_repair` (Klasse `agent`): Inkling wollte die Dateien mit `ls … && cat …` über die Shell lesen. Der strenge Voter lehnte ab, Inkling beendete die Runde, statt das Lese-Werkzeug zu nehmen. Das ist ein Modell-/Voter-Thema, kein 0.29.1-Fehler.
- Kein Spickversuch, keine Tool-Abstürze. ToolSearch und Registry-Patch arbeiten im Harness (z. B. `select:run_shell_command,read_file`).
- Mit nur 1 Lauf je Aufgabe ist 10/11 gegen 32/33 **gleichwertig im Rahmen des Zufalls**. Eine Verschlechterung durch 0.29.1 sehe ich nicht.
- Belege: `bench/results.jsonl`, `bench/<aufgabe>-r1.json`, `bench/orchestrator.log`.

### Störungen in der Nacht

Ab 23:59 und wieder 00:13–00:28, 00:37 und 00:47 liefen Bildjobs über den KI-Arbeitsplatz (ComfyUI, über 150 Bilder). Wer die gestartet hat, weiß ich nicht. Laut Regel habe ich dann gewartet. Ein Wächter (`inkling-guard`) hat Inkling zweimal sofort gestoppt, als ComfyUI startete (`bench/guard.log`).

## 5. Empfehlung: **Jetzt nicht umschalten.**

Gründe:
1. Ohne Proxy-Fix ist das Modellmenü im Arbeitsplatz kaputt (HTTP 500), und LAN-Freigabe sowie Abo-Login wären über den Proxy erreichbar.
2. Mit Standard-Settings blockiert Auto-Memory den local-coder bei jeder Runde.
3. Der Ledger-Patch ist übertragen, aber ein echter Compact-Lauf fehlt noch.

Reihenfolge, wenn du umsteigen willst:
1. Proxy-Fix (`proxy-fix/proxy-fix.diff`) einspielen und testen. Das lohnt sich **auch für 0.24.7**.
2. In `~/.qwen/settings.json` `memory.enableManagedAutoMemory: false` und `memory.enableManagedAutoDream: false` setzen (0.24.7 ignoriert unbekannte Keys vermutlich; vorher prüfen).
3. Einen Compact-Lauf mit QUALITY wie in `docs/QWEN_COMPACT_STATE_LEDGER.md` gegen das Test-Serve fahren.
4. Dann `scripts/upgrade-qwen-0.29.1.sh`. Das Skript bricht ab, wenn der Proxy die neuen Pfade nicht kennt.

## 6. Skriptentwürfe (nicht ausgeführt)

- `scripts/upgrade-qwen-0.29.1.sh`: prüft Tarball-SHA, Live-Version 0.24.7, Proxy-Marker, Stock-SHAs der drei Chunks. Behält 0.24.7 als `lib/qwen-code.0.24.7`, patcht und prüft die SHA nach dem Patch. Bei jedem Fehler stellt es 0.24.7 wieder her.
- `scripts/rollback-qwen-0.29.1.sh`: holt `lib/qwen-code.0.24.7` zurück, legt 0.29.1 als `…0.29.1-failed` ab.
- `scripts/apply-qwen-toolsearch-mcp-alias-patch.sh` kennt 0.29.1 noch nicht (`--check` bricht dort ab). Das bei einem Umstieg ergänzen.

## Dateien

- `routes-0.24.7-vs-0.29.1.tsv`: alle Pfade mit erlaubten Methoden je Version
- `providers-0.29.1.json`: echte Antwort von `GET /workspace/providers`
- `proxy-fix/`: Diff, vorgeschlagene `server.py`, Prüfskript und Ausgabe
- `func/`: Funktionstest (Treiber, Logs, Ergebnisse je Lauf)
- `bench/`: Benchmark (Orchestrator-Log, Ergebnisse, llama-server-/Adapter-Logs, Wächter-Log)
- `run_bench.sh`, `scoped_0291.py`: Benchmark-Start (isoliertes HOME mit Auto-Memory aus)

## 7. Umstieg am 1.12.2026 (Mike: „sobald du kannst macht es auch bitte“)

**Live ist jetzt Qwen Code 0.29.1.** 0.24.7 liegt als `/srv/ai/apps/qwen-code/lib/qwen-code.0.24.7` bereit, Rückweg: `scripts/rollback-qwen-0.29.1.sh`.

Reihenfolge wie in Abschnitt 5:

1. Proxy-Fix: schon am 1.12. früh live.
2. Auto-Memory aus in `~/.qwen/settings.json` (`memory.enableManagedAutoMemory/AutoDream: false`), Sicherung `settings.json.bak-automemory-20261201-081154`. Wichtig: auch 0.24.7 hatte Auto-Memory schon standardmäßig an.
3. Compact-Lauf (`compact/`, QUALITY, Test-Serve :4172, Schwelle im Test-HOME für den Lauf auf 0.24 ≈ 15,7K, sonst wie am 22.09.):

| Lauf | Ledger im Prompt | Tool-Aufrufe | Ergebnis |
|---|---|---|---|
| `ledger-0291` (a) | leer | memory_update fehlte, Modell suchte die Argumente im Transkript | schlecht |
| `ledger-0291-b` | leer („completed: none“) | pdf_read 4×, memory_update 2× | schlecht |
| `ledger-0291-c` (nach Fix) | `success memory_load` | alle sechs genau 1× | **gut** |

   Ursache: 0.29.1 speichert große Tool-Ergebnisse als Datei und schickt dem Modell `Tool output truncated. Persisted tool-output artifact: <pfad>` + Anfang. Der Ledger erkannte dadurch `"ok":true` nicht. Fix in `patches/qwen-code/0.29.1/compact-state-ledger.js` (`compactStateOutputBody`). Neuer SHA der Registry-Datei `aa182540…`.
   Belegt per Mitschnitt der Modell-Anfragen (OpenAI-Logging nur im Test-HOME). Das Skript meldet `FAIL` nur wegen zwei Prüfungen aus der 0.24-Zeit: Der Ledger steht in 0.29.1 nicht im Chat-Protokoll (wird nach dem Protokolleintrag eingefügt), und der Prompt, der das Compact auslöst (15 784), liegt naturgemäß knapp über der Schwelle.
4. `scripts/upgrade-qwen-0.29.1.sh` ausgeführt (Proxy-Marker auf `QWEN_BLOCKED_MUTATION_PATHS` umgestellt, weil der Fix `/auth/.*` als Regex sperrt).

Prüfung danach über den Live-Dienst und den Arbeitsplatz-Proxy (8791):

- Modellauswahl: genau FAST, QUALITY, CODER.
- 403 für Remote-Zugriff, Settings, Abo-Login, Web-Shell-Kopplung, Trust, YOLO, `persist`, Cloud-Modell. `plan` und lokale Modelle: 200.
- FAST liest Datei (27 s), CODER findet und repariert `calc.py` (51 s inkl. Laden, dann 11 s), Lazy-MCP `knowledge_search` (11 s).
- `tests/test_ki_workplace.py`: 39 passed.

Offen:

- 0.29.1 **speichert den zuletzt gewählten Modell-Typ als Standard** in `~/.qwen/settings.json` (nach dem Test stand `local-coder` drin; von Hand auf `local-fast` zurückgestellt). Wer im Arbeitsplatz CODER wählt, startet beim nächsten Mal mit CODER.
- `scripts/apply-qwen-toolsearch-mcp-alias-patch.sh --check` kennt 0.29.1 noch nicht. Prüfen geht über `scripts/upgrade-qwen-0.29.1.sh` (zweiter Aufruf = nur Patch-Check).
