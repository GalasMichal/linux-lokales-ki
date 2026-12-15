# Emulator-Test 15.12.2026

Gerät: `kinder-a16` (Pixel Tablet, Android 16, x86_64). Grafik lief über `-gpu swiftshader_indirect`, weil der Emulator mit Host-GPU zweimal abgestürzt ist (gfxstream, SEGV in `TextureResize`). Die Erkennung läuft ohnehin nur auf der CPU (Sherpa-ONNX, 2 Threads). Getestet wurden 16 Piper-WAVs: je 3 Sätze und 5 Einzelwörter (Farben und Tiere) auf Deutsch und Polnisch. Die Sprache stand auf `auto`. Cohere hat keine Automatik und bekommt deshalb die Sprache aus dem Dateinamen.

## Wortfehlerrate (WER, 0 = fehlerfrei) und Kosten

| Modell | de Sätze | de Wörter | pl Sätze | pl Wörter | Echtzeit-Faktor | Laden | PSS | Größe |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Whisper tiny | 0,56 | 1,40 | 0,55 | 2,00 | 0,11 | 0,5 s | 229 MB | 245 MB |
| Whisper base | 0,50 | 0,80 | 0,15 | 1,00 | 0,16 | 0,6 s | 320 MB | 433 MB |
| Qwen3-ASR 0.6B INT8 | **0,00** | 1,00 | 0,69 | 0,60 | 0,64 | 3,4 s | 1,2 GB | 954 MB |
| Cohere Transcribe 14-lang INT8 | **0,00** | 0,60 | **0,08** | 0,60 | 1,45 | 3,5 s | 2,9 GB | 2,7 GB |

Echtzeit-Faktor unter 1 heißt: Die Erkennung ist schneller als das Audio lang ist. Die Werte stammen vom x86-Host-Emulator. Auf einem ARM-Handy sind sie andere, die Reihenfolge der Modelle sollte aber passen.

Whisper base mit fester Sprache: `de` ergibt eine mittlere WER von 0,56, `pl` ebenfalls 0,56. Bei den deutschen Wörtern hilft die feste Sprache etwas (blau und Hund richtig erkannt), bei den polnischen nicht. Rohdaten stehen in `whisper-base-de.txt` und `whisper-base-pl.txt`.

## Was auffällt

- **Ganze Sätze auf Deutsch:** Qwen3-ASR und Cohere erkennen sie fehlerfrei.
- **Ganze Sätze auf Polnisch:** Nur Cohere ist gut (0,08). Qwen3-ASR verhört sich bei 2 von 3 Sätzen.
- **Einzelwörter scheitern bei allen Modellen.** Die Clips sind nur 0,9–1,4 s lang. Mit `auto` raten die Modelle die Sprache falsch: Qwen3 liefert chinesische Zeichen („肉。“), Whisper englische Wörter („talk“). Für Wortspiele mit Kindern ist freie Erkennung so nicht brauchbar.
- **Whisper wiederholt Sätze** („Die Katze sitzt auf der Matte. Die Katze sitzt“). Das ist das bekannte Whisper-Halluzinieren am Ende des Audios. Vermutlich hilft es, Stille anzuhängen (`tailPaddings`). Das ist noch nicht geprüft.
- **Cohere** ist das genaueste Modell. Mit 2,9 GB RAM und langsamer als Echtzeit ist es aber zu schwer für Handys und Tablets von Kindern.

## Empfehlung

1. **Freie Sprache auf Deutsch** (z. B. Diktat, Sprachbefehle in ganzen Sätzen): Qwen3-ASR 0.6B INT8. Es ist fehlerfrei bei deutschen Sätzen und braucht rund 1,2 GB RAM. Damit passt es auf aktuelle Geräte (Android 13–16), aber nicht auf das Note 4.
2. **Wortspiele für Kinder** („Sag die Farbe!“): keine freie Erkennung verwenden, sondern gegen eine kleine Wortliste prüfen. Möglichkeiten:
   - Whisper base mit fester Sprache und unscharfem Abgleich gegen die erwarteten Wörter;
   - Sherpa-ONNX Keyword-Spotting, sofern es dafür ein deutsches oder polnisches Modell gibt (noch prüfen).
3. **Polnisch:** Nur Cohere ist zuverlässig, aber zu schwer. Nächster Schritt: mit echter Stimme statt Piper testen. Die TTS-Einzelwörter sind sehr kurz und klingen künstlich.

## Offen

- Mit echter Stimme am Mikrofon testen (Mike). Dafür ist Qwen3-ASR auf dem Emulator schon installiert.
- Whisper `tailPaddings` prüfen.
- Unscharfer Wortlisten-Abgleich als Modus in der App.
- Auf einem echten ARM-Gerät messen.

Rohdaten: `<modell>.txt`, `<modell>.logcat`, `messungen.csv`.
