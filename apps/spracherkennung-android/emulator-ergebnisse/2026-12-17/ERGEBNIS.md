# Emulator-Test 17.12.2026: zwei neue Sherpa-Pakete

Beide Pakete hat der Scout-Bericht vom 16.12. gefunden. Testbedingungen wie am 15.12.:
- Gerät `kinder-a16` mit `-gpu swiftshader_indirect`; die Erkennung läuft ohnehin auf der CPU (2 Threads).
- Sherpa-ONNX 2.0.4.
- Dieselben 16 Piper-WAVs: je 3 Sätze und 5 Einzelwörter auf Deutsch und Polnisch.
- **Jedes Modell lief in einem frischen App-Prozess** (`tools/wavtest-emulator.sh`). In einem gemeinsamen Prozess hätte der Speicherwert (PSS) das zuvor geladene Modell mitgezählt.

| Modell | de Sätze | de Wörter | pl Sätze | pl Wörter | Echtzeit-Faktor | Laden | PSS | Größe |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen3-ASR 0.6B INT8 (bisher, heute neu gemessen) | **0,00** | 1,00 | 0,69 | 0,60 | **0,65** | 5,0 s | 1,19 GB | 954 MB |
| Qwen3-ASR 0.6B INT8 row-wise ([sakurasui](https://huggingface.co/sakurasui/Qwen3-ASR-0.6B-sherpa-onnx-int8)) | **0,00** | 1,00 | 0,25 | 0,60 | 2,10 | 1,4 s | 0,97 GB | 870 MB |
| **Cohere Transcribe 2 Nano compact** ([douinc](https://huggingface.co/douinc/cohere-transcribe-2.0-nano-sherpa-onnx-compact)) | **0,00** | **0,40** | **0,00** | 0,80 | 1,18 | 2,0 s | **0,63 GB** | 458 MB |
| *zum Vergleich 15.12.: Cohere 14-lang INT8* | 0,00 | 0,60 | 0,08 | 0,60 | 1,45 | 3,5 s | 2,9 GB | 2,7 GB |

Wortfehlerrate (WER): 0 heißt fehlerfrei. Ein Echtzeit-Faktor unter 1 heißt, die Erkennung ist schneller als das Audio lang ist.

## Was auffällt

- **Cohere 2 Nano** ist das genaueste Modell und gleichzeitig das kleinste:
  - Deutsche und polnische Sätze erkennt es fehlerfrei.
  - Von den deutschen Einzelwörtern erkennt es 3 von 5 (rot, Hund, Katze).
  - Es braucht ein Fünftel des RAMs des alten Cohere.
  - Es ist etwas langsamer als Echtzeit (1,0–1,2, beim ersten Satz 2,1 wegen des Aufwärmens).
- **Polnische Einzelwörter** scheitern weiter. Cohere liefert zum Teil deutsche Wörter („pies“ → „Jetzt“, „kot“ → „Gott“), obwohl die Sprache auf `pl` steht. Für Wortspiele bleibt deshalb der Abgleich gegen eine Wortliste nötig.
- **Qwen3 row-wise** spart rund 220 MB RAM und lädt schneller. Polnische Sätze erkennt es besser als das Original (0,25 statt 0,69). Auf dem x86-Emulator ist es aber 3,2× langsamer (Echtzeit-Faktor 2,1); wahrscheinlich ist der 4-Bit-`lm_head` auf x86 nicht optimiert. Auf ARM könnte das anders aussehen, gemessen ist es nicht.

## Empfehlung

1. **Cohere Transcribe 2 Nano compact wird der neue Kandidat für Deutsch und Polnisch.** Es ersetzt das alte Cohere ganz, weil es genauer ist und ein Fünftel des RAMs braucht. Die Sprache muss fest eingestellt sein; eine automatische Erkennung gibt es nicht.
2. **Qwen3 original bleibt die schnelle Variante für deutsche Sätze.** Row-wise lohnt sich nur, wenn es auf einem echten ARM-Gerät nicht langsamer ist.
3. **Offen:**
   - auf einem echten ARM-Gerät messen, wo der Echtzeit-Faktor entscheidet;
   - Test mit echter Stimme;
   - Wortlisten-Modus für Einzelwörter.

Rohdaten: `<modell>.txt`, `<modell>.logcat`, `messungen.csv`.
