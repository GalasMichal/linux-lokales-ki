# local-coder: llama.cpp b13146 gegen b13304, KV q4_0 gegen q8_0 (15.12.2026)

Anlass: Der Scout-Bericht vom 15.12. nennt für b13304 zwei mögliche Verbesserungen:
- q4_0/q8_0-KV im CUDA-Tile-Kernel (#31234);
- RMS_NORM schreibt q8_1 direkt, laut PR etwa +3 % Decode auf Blackwell (#34122).

Dazu kam die offene Frage, ob KV q8_0 statt q4_0 genauer arbeitet.

Aufbau:
- Modell Inkling 2 Mini GSQ-RCO IQ3_S mit 128K Kontext und `--fit on -fitt 768`, wie live.
- b13304 ist das offizielle CUDA-13.5-Release.

## Tempo (`compare.sh`, abwechselnd, je 2 Runden)

| Variante | Ausgabe kurz | Ausgabe 28K | Prompt 28K | VRAM |
|---|---:|---:|---:|---:|
| b13146 q4_0 (bisher live) | 118 / 123 t/s | 108 / 108 t/s | 2 438 / 2 468 t/s | 14 761 / 14 728 MiB |
| **b13304 q4_0** | 121 / 132 t/s | 110 / 120 t/s | 2 427 / 2 568 t/s | **14 251 / 14 474 MiB** |
| b13304 q8_0 | 110 / 124 t/s | 97 / 90 t/s | 2 259 / 2 378 t/s | 15 143 / 15 139 MiB |
| b13146 q8_0 | 63 / 74 t/s | 62 / 73 t/s | 2 092 / 2 205 t/s | 15 235 / 15 267 MiB |

## Coding 11×3 (64K, `tools.eager` leer wie live, `run.sh`)

| Variante | Coding | Zeit |
|---|---:|---:|
| b13146 q4_0 | 33/33 | 17 min |
| b13304 q4_0 | 32/33 (lru_ttl_cache 2/3) | 16 min |
| b13304 q8_0 | 33/33 | 17 min |

## Entscheidung

- **local-coder läuft jetzt auf b13304 mit KV q4_0.** Die Ausgabe ist 2–10 % schneller, der VRAM-Bedarf liegt 300–500 MiB niedriger. Die Qualität bleibt gleich: Der eine Fehlschlag bei 32/33 liegt im Rauschen, Inkling schaffte zuvor 32–33/33. Die Unit `local-coder-server.service` und `scripts/deploy-local-coder.sh` zeigen auf `/srv/ai/apps/llama.cpp-b13304`. Sicherung der alten Unit: `/srv/ai/backups/local-coder-server.service.bak-20261215-b13146`.
- **KV q8_0 bleibt aus.** Im Coding-Test bringt es keinen messbaren Gewinn, braucht aber 15,1–15,3 GB VRAM. Das ist zu knapp, wenn der Desktop Grafikspeicher belegt. Auf b13146 war es durch Auslagern nur halb so schnell; auf b13304 ist es nahe dran, bei 28K aber 10–25 % langsamer.
