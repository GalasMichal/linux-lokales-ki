# Rolle local-coder (Inkling 2 Mini)

Stand: 30.11.2026. Zusatzrolle neben `local-fast`, `local-flint` und `local-quality`. Diese Rollen bleiben unverändert. Testwoche ab 30.11. Beleg: [`benchmarks/inkling-20261129/SUMMARY.md`](../benchmarks/inkling-20261129/SUMMARY.md).

**Wofür:** Python und agentisches Coding mit langem Kontext (128K). Bei GDScript lieber `local-quality`, oder Inkling zusammen mit godot-ai verwenden.

## Aufbau

```text
Qwen Code ──> 127.0.0.1:11438  local-coder.service         (Tool-Adapter v4, Autostart, nur CPU)
                   │ startet bei Bedarf
                   └──> 127.0.0.1:8095  local-coder-server.service  (llama.cpp b12957, Inkling IQ3_S,
                                                                     128K, KV q4_0, ~12,7 GB VRAM)
```

- **Start bei Bedarf:** Die erste Anfrage entlädt die Ollama-Modelle und wartet, bis 13 GB VRAM frei sind. Dann startet sie llama-server. Ein Kaltstart dauert etwa 25–30 s. Während des Starts liegt `/run/user/1000/local-coder.want`. Daran sieht der Arbeitsplatz, dass er ein warmes ComfyUI freigeben soll.
- **Leerlauf:** Nach 15 min ohne Anfrage stoppt der Adapter llama-server (`ADAPTER_IDLE_S`).
- **Bildjobs und Fenster schließen:** `unload_ollama()` im KI-Arbeitsplatz stoppt auch `local-coder-server.service`. Für Bilder und `/api/gpu/cleanup` gilt deshalb dieselbe Reihenfolge wie bei Ollama.
- **Proxy-Freigabe:** Der Arbeitsplatz erlaubt `local-coder` nur mit der Basis-URL `http://127.0.0.1:11438/v1`.
- Alles läuft nur auf 127.0.0.1. Es gibt keinen Cloud-Fallback. Shell und YOLO bleiben aus, wie bei den anderen Rollen.

## Installation

```bash
scripts/deploy-local-coder.sh               # Units + Adapter nach /srv/ai/apps/local-coder
python3 scripts/add-local-coder-provider.py # Provider in ~/.qwen/settings.json (mit Sicherung)
```

Rückbau: `systemctl --user disable --now local-coder.service`, Provider-Eintrag aus der Sicherung zurückholen. Der Arbeitsplatz-Patch kann bleiben, ohne Dienst ist er wirkungslos.

## Prüfungen am 30.11.

- `/v1/models` ohne geladenes Modell: Antwort kommt sofort, die GPU bleibt frei.
- Erste Anfrage: llama-server startet, Antwort nach 30 s, 15,0 GB VRAM.
- Leerlauf-Stopp: ok (mit 5 s Testwert).
- `POST /api/gpu/cleanup` → `unloaded_models: ["local-coder"]`, danach 1,2 GB VRAM.

## Bekannt offen

- Im langen Task hat Inkling einmal `write_file` ohne `content` aufgerufen. Wenn das wieder auftritt, `--verbose` an llama-server hängen und den Roh-Output ansehen.
- Provider eingetragen (Mike: „Du darfst es“, 30.11.). Der Arbeitsplatz-Proxy listet `local-coder(openai)` mit :11438.
- Qwen-Code-Lauf mit `--model local-coder`: Datei gelesen (Werkzeugaufruf), Marker und Fehler richtig erkannt.

## Änderungen 1.12.2026 (nach dem Qwen-0.29.1-Nachttest)

- **KV-Cache q4_0 statt q8_0.** Wenn Claude, Cursor und Brave 2,6–2,7 GB VRAM belegen, passt 128K mit q8_0 (13,7 GB) nicht mehr, und local-coder startete gar nicht. Gemessen bei 2,7 GB Desktop-Belegung:
  - 96K mit q8_0: 13,0 GB, passt;
  - 112K und 128K mit q8_0: Speicherfehler;
  - 128K mit q4_0: 12,7 GB, passt.

  Der Adapter wartet jetzt auf 13 000 MiB freien Speicher. Achtung: Der lange Kolonie-Test (2/3) lief noch mit q8_0. Der Nadel-Test mit q4_0 fand bei 192K alle 3 Stellen.
- **Abbruch wird weitergegeben.** Bricht Qwen eine Anfrage ab, trennt der Adapter auch die Verbindung zu llama-server. Der einzige Slot hängt dann nicht mehr minutenlang fest. Getestet mit einem Schein-Server: Verbindung nach 1,75 s getrennt.
- **`max_tokens` bei `tool_choice: required` auf 4096 begrenzt** (`ADAPTER_MAX_TOKENS_REQUIRED`). Das ist Schutz für Qwen 0.29.1 mit Auto-Memory.
- Prüfung: Qwen-Code-Lauf mit `local-coder` hat `calc.py` repariert (1 min inkl. Kaltstart). VRAM gesamt 15,4 GB.

## Änderung 1.12.2026 (mittags): `--fit` statt fester GPU-Belegung

Im Arbeitsplatz hing CODER 10 Minuten und gab dann auf: Desktop-Programme (Claude, Cursor, WhatsApp-Brave, Arbeitsplatz-Fenster …) belegten 4,2 GB, frei waren 11,7 GB, der Adapter wartete aber auf 13 000 MiB.

- `local-coder-server.service`: `-ngl 99` ersetzt durch `--fit on -fitt 768`. Inkling ist ein MoE-Modell (128 Experten, 8 aktiv); passt nicht alles auf die GPU, legt llama.cpp einen Teil der Experten in den RAM.
- `local-coder.service`: `ADAPTER_NEED_MIB` 13000 → 8000.
- Gemessen bei 11,7 GB frei (128K, KV q4_0): Start 34 s, 28K-Prompt in 20 s (1 489 Tokens/s), Ausgabe 42 Tokens/s, GPU danach 15,3 GB.

## Änderung 3.12.2026: llama.cpp b12847 → b12957

- **Neue Version:** b12957 ist das erste Release mit den Inkling-Fixes aus PR #33504 (Decode-Regression) und PR #33507 (depth_mix).
- **Installation:** Paket `ubuntu-cuda-13.5-x64` mit cudart, sha256 geprüft, liegt in `/srv/ai/apps/llama.cpp-b12957/llama-b12957`. Es läuft mit Treiber 615.78.08 (CUDA 13.4).
- **Tempo** (gleiche Flags, beide Versionen abwechselnd gemessen):
  - Ausgabe +13 % bei kurzem Prompt (101 → 115 Tokens/s);
  - Ausgabe +11 % bei 28K (90 → 100 Tokens/s);
  - Prompt-Verarbeitung gleich.
  - Details in `benchmarks/llamacpp-b12953-20261203/SUMMARY.md`.
- **Zurück auf b12847:** In `local-coder-server.service` und `scripts/deploy-local-coder.sh` den Pfad zurücksetzen. b12847 bleibt in `/srv/ai/apps/llama.cpp-b12847/`.

## Änderung 10.12.2026: llama.cpp b12957 → b13146

Offizielles CUDA-13.5-Release b13146 (sha256 geprüft, cudart im selben Ordner) unter `/srv/ai/apps/llama.cpp-b13146/llama-b13146`. Es enthält #33256 (Compute-Buffer-Fix, Issue #32910). Messung: [benchmarks/llamacpp-b13146-20261210/SUMMARY.md](../benchmarks/llamacpp-b13146-20261210/SUMMARY.md).

- Ausgabe: ~122 → ~135 t/s bei kurzem Prompt, ~112 → ~118 t/s bei 28K.
- Prompt-Tempo: gleich.
- VRAM: gleich, 14,5 GB.

Zurück: in `apps/local-coder/systemd/local-coder-server.service` und `scripts/deploy-local-coder.sh` wieder `b12957` eintragen, die Unit nach `~/.config/systemd/user/` kopieren, dann `systemctl --user daemon-reload` und `systemctl --user restart local-coder-server.service`.

## Änderung 15.12.2026: llama.cpp b13146 → b13304

Offizielles CUDA-13.5-Release b13304 unter `/srv/ai/apps/llama.cpp-b13304/llama-b13304`, cudart liegt im selben Ordner. Gegenüber b13146:
- Ausgabe +2–10 %;
- 300–500 MiB weniger VRAM;
- Coding 11×3 unverändert (32–33/33).

KV q8_0 wurde ebenfalls geprüft. Es brachte keinen Gewinn und braucht 15,2 GB VRAM, deshalb bleibt KV q4_0.

Messung: [benchmarks/llamacpp-b13304-20261215/SUMMARY.md](../benchmarks/llamacpp-b13304-20261215/SUMMARY.md). Sicherung der alten Unit: `/srv/ai/backups/local-coder-server.service.bak-20261215-b13146`.
