# llama.cpp b12847 gegen b12957 (Inkling-Fixes #33504 und #33507), 3.12.2026

- **Release:** b12957 ist das erste Release mit beiden Fixes, b12953 selbst gab es nicht als Release. Datei `llama-b12957-bin-ubuntu-cuda-13.5-x64` plus cudart, sha256 gegen GitHub geprüft. Liegt in `/srv/ai/apps/llama.cpp-b12957/llama-b12957`.
- **Treiber:** 615.78.08 (CUDA 13.4), läuft mit der CUDA-13.5-Laufzeit.
- **Messung:** GSQ-RCO IQ3_S mit den Flags von local-coder (128K, KV q4_0, `--fit on -fitt 768`). Beide Builds liefen abwechselnd je 2 Runden, Desktop belegte vorher etwa 2,6 GB. Skript `compare.sh`, Tempo-Test `../inkling-quants-20261202/speed.py`.

| Build | 512 Prompt / Ausgabe | 28K Prompt / Ausgabe |
|---|---:|---:|
| b12847 Runde 1 | 1 466 / 100,8 | 2 295 / 88,9 |
| b12847 Runde 2 | 1 755 / 101,5 | 2 380 / 91,6 |
| b12957 Runde 1 | 1 929 / 114,4 | 2 291 / 102,2 |
| b12957 Runde 2 | 2 179 / 115,2 | 2 361 / 99,0 |

(Tokens/s)

**Ergebnis:**
- Die Ausgabe ist mit b12957 etwa **13 % schneller bei kurzem Prompt** und **11 % schneller bei 28K Kontext**.
- Die Prompt-Verarbeitung bei 28K ist gleich. Das passt zu den Angaben in den PRs.
