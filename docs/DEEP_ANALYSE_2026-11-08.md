# Deep-Analyse lokaler KI-Stack — 08.11.2026

Ziel: Agentic Coding möglichst nah an Frontier-Modelle des letzten Jahres bringen, als Lern- und Testumgebung und als Vorlage für Kunden-Setups.

Live geprüft am 08.11.2026: Ollama **0.40.9**, Qwen Code **0.24.7**, RTX 5080 16 GB, 32 GB RAM. Nichts an der Produktion geändert.

## Kurzfazit

1. **Flint ist dein bestes Coding-Modell, aber Qwen Code nutzt es nicht.** `local-flint` existiert in Ollama, steht aber nicht in `~/.qwen/settings.json` → `modelProviders`. Flint ist 5–7× schneller als `local-quality`, passt mit 128K+ Kontext fast ganz in die GPU und löst den Test mit Thinking genauso gut.
2. **Thinking ist überall ausgeschaltet** (`think:false`, `reasoning_effort:none` in jedem Provider). Ohne Thinking fallen alle Modelle beim Hidden-Test durch, mit Thinking schaffen Flint und Quality 12/12. Das ist der günstigste Hebel.
3. **Die Shell ist in der Produktion komplett aus** (`run_shell_command` in `tools.disabled`). Deine eigenen Nachtläufe zeigen: Ohne Shell sucht der Agent 10–15 min nach pytest. Frontier-Agenten arbeiten mit Terminal. Besser ist eine kontrollierte Shell als gar keine.
4. **`local-quality` (27B dense) bei 64K läuft halb auf der CPU** (49 % / 51 %) und schreibt nur 10–15 Token/s. Als Hauptagent ist das zu langsam. Als Reviewer ist es weiter brauchbar.
5. Updates offen: Ollama 0.40.14, Qwen Code 0.26.7 (je nur eine Quelle, vor Upgrade auf GitHub prüfen).

## Messungen heute

### Geschwindigkeit (gleiche Aufgabe, `think:false`)

| Alias | Modell | GPU-Anteil | Schreiben | Prefill ~10,5K Token |
|---|---|---|---:|---:|
| `local-fast` | Qwen3.5 9B Q4, 32K | 100 % GPU | 87 tok/s | — |
| `local-flint` | Flint 39,8B MoE (2,5B aktiv) NVFP4, 32K | 92 % GPU | 70–72 tok/s | 611 tok/s |
| `local-quality` | Qwen3.8 27B Q4, 64K | **51 % GPU** | **10–15 tok/s** | 585 tok/s |

### Flint-Kontext auf 16 GB (`flint` mit `num_ctx`, KV-Cache q8_0)

| num_ctx | GPU-Anteil | Schreiben | VRAM |
|---:|---|---:|---:|
| 65 536 | 99 % | 56 tok/s | 14,9 GB |
| 131 072 | 90 % | 67 tok/s | 14,9 GB |
| 196 608 | 98 % | 75 tok/s | 14,8 GB |

Einschränkung: Gemessen mit kurzem Prompt. Bei voll gefülltem Kontext wird das Schreiben langsamer, und Ollama verteilt die Experten je nach Last anders auf CPU und GPU. Die Zahlen zeigen, dass 128K **ladbar** ist. Ob der Agent bei 128K gut arbeitet, muss der Realistic-Harness zeigen.

### Coding-Hidden-Test (12 Prüfungen, `parse_duration`)

Die Modelle bekommen nur die Spezifikation. Die Tests schreibe ich selbst, die Modelle sehen sie nicht.

| Alias | ohne Thinking | mit Thinking | Zeit mit Thinking |
|---|---:|---:|---:|
| `local-fast` | 10/12 | 0/12 (Token-Limit 6000 erreicht, keine Antwort) | 56 s |
| `local-flint` | 9/12 | **12/12** | **74 s** |
| `local-quality` | 9/12 | **12/12** | 350 s |

### Realistic-Coding-Vergleich (Nachtrag 08.11. abends)

Drei Multi-File-Aufgaben mit versteckten MUST-Tests, 64K, isoliertes Serve. Details: [`benchmarks/flint-realistic-20261108/SUMMARY.md`](../benchmarks/flint-realistic-20261108/SUMMARY.md).

| Variante | gelöst | Median bis gelöst |
|---|---:|---:|
| Flint + Thinking + Tool-Adapter (3 Durchgänge à 9 Läufe) | **17/27** | ~1 min |
| `local-quality` ohne Thinking (2 Durchgänge à 9 Läufe) | 11/18 | 2–4 min |
| Flint ohne Thinking | 3/9 | — |

- Flint ist mit Thinking gleich gut und 3–4× schneller. Es braucht aber den Tool-Adapter ([`benchmarks/tool_adapter_proxy.py`](../benchmarks/tool_adapter_proxy.py)), weil es Werkzeuge mit eigenen Namen aufruft (`shell`, `path`). Ohne Adapter bricht Qwen nach ~20 s ab.
- **Sicherheitsbug gefunden und behoben:** Der Shell-Voter der scoped Shell hat jeden Befehl als `non_shell` freigegeben, auch in den Oktober-Läufen. Die bisherige „scoped Shell“ war also faktisch offen. Geschützt hat nur Qwens Deny-Liste. Jetzt ist sie streng (Selbsttest 17/17).

## Waren die Coding-Tests richtig?

- **Mein erster Schnelltest heute war unbrauchbar.** Die Modelle sollten selbst Tests schreiben. Dann prüft das Modell sich selbst, und beim Herausziehen der Code-Blöcke ging Code kaputt. Den Test habe ich verworfen.
- **Der Hidden-Test oben ist fair, aber klein.** Er besteht aus einer Funktion und einem Lauf pro Modell. Er zeigt eine Richtung (Thinking hilft stark), ist aber kein Beweis.
- **Deine Nacht-Leiter mit der `calc`-Fixture ist zu leicht.** Das ist ungefähr das „1+1“-Problem: Sie misst vor allem, ob die Tool-Kette läuft, nicht, ob der Agent gut programmiert.
- **Der richtige Test existiert schon:** `benchmarks/realistic_80k_coding.py` mit `config_merge`, `ledger_repair` und `order_service`. Er hat Multi-File-Aufgaben, versteckte MUST-Tests und Bewertung nach SWE-bench-Art. Schwächen:
  - Das Modell ist hart verdrahtet (`MODEL = "bench-qwen38-27b-80k"`).
  - Es gibt nur 3 Aufgaben. Für belastbare Aussagen braucht es eher 10–20 Aufgaben, z. B. Bugfix, Feature, Refactor, Test schreiben, eine fremde Codebasis lesen, JS/TS und Python gemischt, CLI und Web.
  - Es wird keine Zeit pro gelöster Aufgabe ausgewertet. Für Kunden ist „löst es in 5 min“ wichtiger als „löst es irgendwann“.
  - Die Aufgaben sind selbst gebaut. Ergänzen lohnt sich mit einem kleinen Stück eines öffentlichen Sets, etwa 10 Aufgaben aus SWE-bench Verified oder Aider Polyglot. Dann sind die Zahlen mit veröffentlichten Werten vergleichbar.

## Terminal: kontrolliert statt aus

Frontier-Agenten arbeiten in der Schleife „Code ändern → Tests laufen lassen → Fehler lesen → nachbessern“. Ohne Shell fehlt der zweite Schritt. Deine Daten zeigen das: 80K mit scoped Shell 5/5, ohne Shell 4/5 und dabei 10–15 min Suche nach pytest.

Die scoped Shell ist schon gebaut (`benchmarks/night_scoped_shell.py`, Voter mit Allowlist), läuft aber nur im Bench auf `:4171`. Bis 08.11. hat ihr Voter wegen eines Bugs alles freigegeben (inzwischen behoben). Vorschlag für die Produktion in drei Stufen:

| Stufe | Was erlaubt | Wie |
|---|---|---|
| 1 Allow ohne Nachfrage | `pytest`, `python -m unittest`, `ruff`, `mypy`, `npm test`, `npm run lint/build`, `git status/diff/log/show`, `ls`, `cat`, `rg` | Qwen `permissions.allow` mit festen Mustern |
| 2 Nachfragen | alles andere (`pip install`, `npm install`, `git commit`, eigene Skripte) | `approvalMode: default` bleibt |
| 3 Immer verbieten | `sudo`, `rm -rf`, `curl`/`wget`, `ssh`, `git push`, Schreiben außerhalb des Workspace, `python -c` mit Netz | Deny-Liste + Voter |

Dazu zwei Schutzschichten, die nicht vom Modell abhängen:

- **Sandbox auf OS-Ebene:** Der Agent läuft in `bwrap` oder einem Podman-Container. Nur der Workspace ist beschreibbar, Netz ist aus (`--unshare-net`). Laut Bericht bringt Qwen Code 0.26.7 dafür ein Docker-Rezept mit. Deine Notiz sagt, dass `tools.executionSandbox` mit `qwen serve` nicht geht. Deshalb besser den ganzen Serve-Prozess in die Sandbox stecken statt nur die Tools.
- **Git-Checkpoint vor jeder Agent-Session** (`git stash create` oder Worktree), damit jeder Lauf mit einem Befehl zurückgedreht werden kann.

Für Kunden ist genau das ein Verkaufsargument: „Der Agent darf testen und bauen, kommt aber nicht aus seinem Ordner raus und nicht ins Internet.“

## Mehr Kontext: was realistisch ist

- `local-quality` bei 64K: Gewichte plus KV-Cache passen nicht in 16 GB, deshalb läuft das Modell zur Hälfte auf der CPU. Mehr Kontext macht es noch langsamer. Deine Messungen zeigen außerdem, dass mehr Kontext die MUST-Fehler nicht löst (`order_service` auch bei 80K 0/3).
- **Flint ist der Weg zu mehr Kontext.** Weil nur 2,5B Parameter aktiv sind und die Embeddings schmal sind (2048), ist der KV-Cache klein. 128K liegt laut Messung noch bei ~90 % GPU. Das Modell kann bis 262K.
- Mehr Kontext hilft nur zusammen mit dem, was du schon hast: Lazy Tools, Compact State Ledger und Knowledge-Search. Für Flint würde ich mit **64K** produktiv starten und 128K über den Realistic-Harness freigeben, so wie du es bei Quality gemacht hast.
- Wenn 32 GB RAM knapp werden: Mit 64 GB RAM könnte man größere MoE-Modelle (z. B. Qwen3.6-35B-A3B, ~73 % SWE-bench Verified laut Hersteller) mit Experten auf der CPU betreiben. Das ist die günstigste Hardware-Erweiterung, günstiger als eine zweite GPU.

## Empfohlene Rollen

| Rolle | Modell | Thinking | Kontext |
|---|---|---|---|
| Haupt-Agent / Supervisor | **`local-flint`** | an (medium) | 64K → 128K nach Bench |
| Reviewer / Architect | `local-quality` | an (low/medium) | 64K |
| Compact, kurze Sachen, Chat | `local-fast` | aus | 32K |
| Bilder / OCR | `local-vision` (MiniCPM-V 1b) | — | 16K |

`local-fast` mit Thinking hat sich in den 6000 Token festgedacht. Dort bleibt Thinking aus.

## Kombination mit Claude / Frontier-Modellen

Zwei sinnvolle Wege, beide **optional und abschaltbar**, damit die Regel „kein automatischer Cloud-Fallback“ bleibt:

1. **Frontier-Harness, lokales Modell:** Claude Code oder OpenCode gegen Ollama mit `local-flint` laufen lassen. Ollama bietet eine Anthropic-kompatible Schnittstelle; die genaue Version vorher in den Release Notes prüfen. So vergleichst du den Agenten-Rahmen getrennt vom Modell. Das ist gut zum Lernen: Ist Qwen Code schwächer oder das Modell?
2. **Hybrid-Stufe für Kunden:** Ein Cloud-Modell plant oder reviewt nur auf ausdrücklichen Knopfdruck, ausgeführt wird lokal. Code verlässt den Rechner dabei nur, wenn der Nutzer das bewusst freigibt. Das wäre ein eigenes Produkt-Tier, nicht der Default.

## Updates

| Komponente | Live | Gefunden | Hinweis |
|---|---|---|---|
| Ollama | 0.40.9 | 0.40.14 (03.11.) | Nur eine Sekundärquelle, GitHub-Release-Notes prüfen. Wie bisher mit Backup und Rollback-Skript. |
| Qwen Code | 0.24.7 | 0.26.7 (04.11.) | Zwei Minor-Sprünge. Deine 3 Patches müssen portiert werden. Neu laut Bericht: Folder-Trust Pflicht, Docker-Isolation. |
| ComfyUI / Open WebUI | 0.38.0 / 0.11.4 | nicht geprüft | für Coding nicht relevant |

## Aufräumen

- Platte `/` ist zu **86 %** voll (131 GB frei). Modelle plus ComfyUI wachsen schnell.
- In `~/.qwen/settings.json` stehen 17 `bench-*`-Provider. Sie machen die Modellauswahl unübersichtlich und können zu falschem Routing führen. Besser in ein Bench-`QWEN_HOME` verschieben.
- `flint` und `local-flint` teilen dieselben Gewichte. Das ist kein doppelter Platz, nur zwei Namen.
- Viele Skripte haben `/home/mike` und `/srv/ai` fest eingebaut. Für Kunden-Setups braucht es eine `config.env` mit Pfaden, Ports und Modellwahl je Hardware-Stufe (8 / 12 / 16 / 24 GB VRAM).

## Nächste Schritte (Reihenfolge nach Nutzen)

1. Den Realistic-Harness über eine Umgebungsvariable modellunabhängig machen (`CBD_MODEL`) und `local-flint` mit Thinking an, Thinking aus und Quality vergleichen, je 3 Läufe pro Aufgabe.
2. Wenn Flint gewinnt: `local-flint` in Qwen Code eintragen und als Supervisor setzen. `architect`/`reviewer` bleiben auf `local-quality`.
3. Scoped Shell in die Produktion: Allowlist + Deny + Sandbox + Git-Checkpoint.
4. Aufgaben-Set auf 10–20 erweitern, Zeit pro gelöster Aufgabe messen.
5. Danach Ollama und Qwen Code updaten, jeweils mit dem Harness als Regressionstest.

## Nachtrag 09.11.: 11 Aufgaben und Medien

- Coding mit 11 Aufgaben × 3 Läufen: Flint 21/33 in 36 min, Quality 22/33 in 77 min (`benchmarks/flint-realistic-20261108/SUMMARY.md`).
- Stimme/Bild/Video und 60-s-Short: `benchmarks/media-20261108/REPORT.md`.
- Offene Entscheidungen: `docs/MORGEN_ENTSCHEIDUNGEN_2026-11-09.md`.
