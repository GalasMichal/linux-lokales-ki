# llama.cpp b12957 (live) gegen b13146, 10.12.2026

Anlass: Der Grok-Bericht vom 10.12. meldet, dass Issue #32910 geschlossen ist (Inkling: 7–8 GB CUDA-Compute-Buffer, unabhängig von `-ngl`/`--fit`). Der Fix ist PR #33256, „separate host weight copy per split“, gemergt am 9.12.

Grok nannte b13151, ein solches Release gibt es nicht. Das neueste Release mit dem Fix ist **b13146**: offizielles CUDA-13.5-Paket, sha256 geprüft.

Messaufbau:
- Flags wie local-coder: 128K, KV `q4_0`, `--fit on -fitt 768`.
- Modell Inkling GSQ-RCO IQ3_S.
- Beide Builds abwechselnd, je 2 Runden (`compare.sh`).

| Build | Runde | Ausgabe kurz | Ausgabe 28K | Prompt 28K | VRAM gesamt |
|---|---|---:|---:|---:|---:|
| b12957 | 1 | 121,5 t/s | 112,0 t/s | 2 583 t/s | 14 512 MiB |
| b12957 | 2 | 122,8 t/s | 113,0 t/s | 2 629 t/s | 14 561 MiB |
| b13146 | 1 | 135,5 t/s | 117,3 t/s | 2 631 t/s | 14 573 MiB |
| b13146 | 2 | 134,3 t/s | 119,3 t/s | 2 658 t/s | 14 558 MiB |

- **Ausgabe:** etwa **+10 %** bei kurzem Prompt und **+5 %** bei 28K.
- **Prompt:** praktisch gleich.
- **VRAM:** unverändert. Bei uns greift `--fit` schon richtig, der Compute-Buffer-Fix bringt deshalb keinen zusätzlichen Platz. Er betraf vor allem Teil-Offload auf kleinen Karten.

Die Kurz-Prompt-Werte des ersten Prompt-Laufs schwanken stark (1 620–2 650 t/s, Aufwärmeffekt). Aussagekräftig sind die 28K-Werte.
