# Nachttest 4./5.12.2026: Qwen4-35B-A3B gegen Inkling 2 Mini

RTX 5080 16 GB. Einstellungen wie beim local-coder: 128K Kontext, KV `q4_0`, `--fit on -fitt 768`.

- **Qwen4:**
  - llama.cpp b12974.
  - Reasoning `high`.
  - Sampling: temp 1.0, top_p 0.95, top_k 20.
- **Inkling 2 Mini GSQ-RCO IQ3_S:**
  - llama.cpp b12957.
  - Reasoning `medium`.

Getestet wurde:
- Coding 11×3 mit 64K;
- langer Task ×3 mit 128K;
- App-Aufgaben (Kanban, Präsentation) ×3 mit lenientem Prüfer;
- GDScript-Check.

Im Coding-Test erlaubt der Prüfer nur `pytest`/`unittest` als Shell-Befehl. Die Regel gilt für beide Modelle gleich.

## Zwei Läufe, beide fair

| | Lauf 1 (4.12. nachts) | Lauf 2 (5.12. tagsüber) |
|---|---|---|
| Qwen Code | 0.29.1 | 0.29.4 (alle Patches portiert) |
| Werkzeuge | nur auf Abruf über `tool_search` (`tools.eager` leer) | 7 Kernwerkzeuge sofort, inkl. Shell (`tools.eager`) |
| Qwen4-Flags | Standard | `--load-mode none` |

**Ausgangsbefund Lauf 1:** Qwen4 hat in 36 von 42 Läufen ein noch nicht geladenes Werkzeug direkt aufgerufen. Qwen Code lehnt das ab („Deferred tool … has no verified schema review“), das passierte 88-mal. Beim langen Task hat Qwen4 danach nach 24 Sekunden aufgegeben. Inkling hatte 37 solcher Ablehnungen, kam damit aber zurecht. Lauf 2 schickt die Werkzeuge deshalb gleich zu Beginn mit (`EAGER_TOOLS` in `night_scoped_shell.py`).

## Ergebnisse

| Modell | Lauf | Coding | Langer Task | Apps | GDScript | Ausgabe / Prompt bei 28K |
|---|---|---:|---:|---:|---:|---:|
| Inkling GSQ-RCO | 1 | **32/33** (27 min) | **3/3** (8 min) | 3/6 | 3/6 | 57 / 2 087 t/s¹ |
| Qwen4 Q4_K_M | 1 | 27/33 (63 min) | 1/3 | **6/6** | 3/6 | 27 / 877 t/s |
| Inkling GSQ-RCO | 2 | 5/33 | 0/3 | 3/6 | 5/6 | 94 / 2 203 t/s |
| Qwen4 Q4_K_M | 2 | 28/33 (85 min) | 2/3 (39 min) | 4/6 | 3/6 | 28 / 1 262 t/s |
| Qwen4 UD-IQ3_XXS | 2 | 27/33 (65 min) | 1/3 | 2/6 | 5/6 | 21 / 1 785 t/s |

¹ Diese Tempomessung lag nachts unter den sonst gemessenen ~100 t/s. In Lauf 2 waren es wieder 94 t/s.

Die App- und GDScript-Werte schwanken bei nur 6 Läufen stark: Qwen4 Q4_K_M kam einmal auf 6/6 und einmal auf 4/6.

## Was die Werkzeugzählung zeigt

| | ToolCall abgelehnt | Shell abgelehnt | WriteFile | Edit |
|---|---:|---:|---:|---:|
| Qwen4 Q4_K_M, Lauf 1 | 88 | 25 | 76 | 66 |
| Qwen4 Q4_K_M, Lauf 2 | 4 | 59 | 79 | 86 |
| Inkling, Lauf 1 | 37 | 5 | 66 | 44 |
| Inkling, Lauf 2 | 0 | 52 | 25 | 0 |

- **Inkling mit sofort verfügbarer Shell** schreibt Dateien per Heredoc (`cat > datei.py <<EOF`). Der Prüfer lehnt das ab, und Inkling gibt auf, statt `write_file`/`edit` zu nehmen. Dasselbe Muster zeigte schon der Nachttest vom 2./3.12.
- **Qwen4** bekommt genauso viele Ablehnungen, steigt aber auf die Datei-Werkzeuge um.

## Tempo

Qwen4 Q4_K_M ist resident 21,9 GB groß und passt damit nicht in 16 GB VRAM. Ein Teil der Experten bleibt im RAM, deshalb nur ~28 t/s Ausgabe. Werte über 100 t/s, wie man sie im Netz liest, gelten für Karten mit 24–32 GB.

Tuning (`tune/`) für Qwen4 Q4_K_M, kurzer Prompt und 28K:

| Variante | Ausgabe kurz / 28K | Prompt kurz / 28K |
|---|---:|---:|
| Standard | 27,4 / 28,1 | 127 / 598 |
| `--load-mode none` | 30,0 / 27,2 | 539 / 1 223 |
| `--load-mode none --lazy-mode off` | 14,6 / 18,2 | 139 / 969 |
| MTP | 25,3 / 20,9 | 122 / 651 |
| `--load-mode none` + MTP | 26,6 / 22,4 | 669 / 1 201 |

- `--load-mode none` verdoppelt das Prompt-Tempo und ist für Qwen4 auf dieser Karte die richtige Wahl.
- MTP bringt nichts.
- Das kleinere Quant IQ3_XXS gibt sogar langsamer aus (21 t/s) und ist bei den Apps deutlich schlechter.

## Meine Meinung

- **Inkling bleibt local-coder.** Im Live-Setup ist die Shell für den local-coder ganz aus, das entspricht Lauf 1. Dort ist Inkling klar besser (32/33 und 3/3) und rund dreimal so schnell.
- **Qwen4 Q4_K_M ist robuster:** Es kommt mit abgelehnten Befehlen zurecht und war bei den Apps stark. Auf 16 GB ist es aber zu langsam für den Alltag. Wenn es eingesetzt wird, dann mit `--load-mode none`, und nur für Aufgaben, bei denen Zeit keine Rolle spielt.
- **Qwen4 UD-IQ3_XXS lohnt sich nicht.** Die 29 GB können auf die HDD.
- **Offen:**
  - Inkling-Lauf mit sofort verfügbaren Werkzeugen außer der Shell. Das müsste dann für beide Modelle gleich gelten.
  - KV-Cache `q8_0` für Qwen4.

## Dateien

- `run.sh`, `start_server.sh`, `tune.sh`, `night-chain*.sh`: Skripte.
- `<modell>/`: Rohdaten je Lauf. Lauf 1 ohne Endung, Lauf 2 mit `-r2`.
- `tune/`: Tempo-Varianten.
- `smoke-run/`: Probeläufe.
- `NEWS-vor-start.md`: Stand der llama.cpp-Neuigkeiten vor dem Start.
