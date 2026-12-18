# Wan 2.2 TI2V 5B mit „Model Sparse Attention“ (ComfyUI 0.49, 15.12.2026)

Aufbau:
- Workflow wie im Arbeitsplatz (`wan22-ti2v-5b-api-v1.json`): 704×1280, 49 Frames, 20 Schritte, cfg 5, Seed 7.
- Startbild: das Laden-Bild aus dem ComfyUI-Regressionstest.
- Davor lief ein Aufwärmlauf mit anderem Seed, damit Laden und Cache nicht mitgemessen werden.
- Der Node `BlockSparseAttention` sitzt zwischen ModelSamplingSD3 und KSampler, mit `min_tokens=0`. 49 Frames ergeben nur rund 11 400 Tokens; mit dem Standardwert 12 288 würde der Node gar nicht greifen.

| Variante | Rechenzeit | Datei |
|---|---:|---|
| dicht (wie live) | 84 s | `dicht.mp4` |
| spark-attn, keep 20 % | 86 s | `spark20.mp4` |
| **sol-attn, tau 1.3** | **58 s (−31 %)** | `sol13.mp4` |

Der Vergleich des letzten Bilds steht in `vergleich-letztes-bild.jpg` (links dicht, Mitte spark, rechts sol). Komposition und Schärfe sind vergleichbar. Die Figur, die in allen drei Videos auftaucht, kommt vom Prompt und hat mit Sparse Attention nichts zu tun.

## Einordnung

- **spark-attn** bringt bei dieser kurzen Sequenz nichts. Laut Node-Beschreibung lohnt es sich erst bei langen Sequenzen.
- **sol-attn** spart rund ein Drittel der Zeit, ohne dass ein Qualitätsverlust zu sehen ist. Geprüft ist das aber nur an einem Seed und einem Motiv.
- **Nicht in den Arbeitsplatz übernommen.** Erst muss Mike die Videos ansehen. Danach könnte der Node in `wan22-ti2v-5b-api-v1.json` als Option eingebaut werden (`sol-attn`, tau 1.3, `min_tokens` 0). Bei längeren Videos (97 Frames und mehr) dürfte der Gewinn größer ausfallen.
