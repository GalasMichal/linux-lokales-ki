# Spracherkennung auf dem Android-Gerät

Kleine Test-App. Sie erkennt Sprache **nur auf dem Gerät** mit [Sherpa-ONNX](https://github.com/k2-fsa/sherpa-onnx) **2.0.4** (Apache-2.0). Damit lassen sich Modelle für Deutsch und Polnisch vergleichen, bevor Spracherkennung in die Kinderspiele kommt.

Die App hat **keine Internet-Berechtigung** und kein Analyse-SDK. Einzige Berechtigung: Mikrofon (`RECORD_AUDIO`). Der WAV-Test braucht das Mikrofon nicht.

## Bauen

Voraussetzung auf diesem Rechner:

- Android-SDK unter `~/Android/Sdk` (compileSdk 36 ist installiert)
- JDK 21 mit `javac`. Das System hat nur eine Java-25-Laufzeit ohne Compiler. JDK 21 liegt deshalb lokal, nicht als Systempaket:

```bash
./tools/jdk-holen.sh
```

Das legt Temurin 21 nach `~/.local/jdks/jdk-21`. `gradle.properties` zeigt genau dorthin.

Einmalig im Projektordner:

```bash
echo "sdk.dir=$HOME/Android/Sdk" > local.properties
```

Debug-APK:

```bash
./gradlew assembleDebug
```

Beim ersten Lauf lädt Gradle das offizielle AAR, falls es fehlt, und prüft die Prüfsumme.

APK danach:

`app/build/outputs/apk/debug/app-debug.apk`

## Sherpa-ONNX

| | |
|---|---|
| Version | 2.0.4 |
| Datei | [sherpa-onnx-2.0.4.aar](https://github.com/k2-fsa/sherpa-onnx/releases/download/v2.0.4/sherpa-onnx-2.0.4.aar) |
| sha256 | `1a0408dd0b315e20c2f7a340476c56e5581e923f44e0dc38e9f7750640905efc` |
| Lizenz | Apache-2.0 |
| Inhalt | Kotlin-API `com.k2fsa.sherpa.onnx` und JNI für arm64-v8a, armeabi-v7a, x86, x86_64, inklusive `libonnxruntime.so` |

Nicht verwendet: das RKNN-AAR und das AAR mit statisch eingebundenem ONNX Runtime. Die App rechnet auf der CPU (`provider=cpu`, 2 Threads).

## Modelle

`./tools/modelle-laden.sh` lädt die Archive nach `/srv/ai/models/stt/<id>/` und prüft sha256 oder, wo GitHub keinen Digest veröffentlicht, die Dateigröße.

Modelle liegen **nicht** im Git. Was entpackt größer als 150 MB ist, kommt nicht in die APK. Die App sucht in dieser Reihenfolge:

1. Intent-Extra `modell_pfad` (absoluter Ordner)
2. App-Speicher `Android/data/de.galas.spracherkennung/files/models/<id>`
3. interner App-Speicher `files/models/<id>`
4. Assets `models/<id>` (nur wenn das Skript einen kleinen Ordner dorthin verlinkt hat)

| id in der App | Archiv | Prüfung | Sprachen | Lizenz |
|---|---|---|---|---|
| `qwen3-asr-0.6b-int8` | [sherpa-onnx-qwen3-asr-0.6B-int8-2026-03-25.tar.bz2](https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-qwen3-asr-0.6B-int8-2026-03-25.tar.bz2) (878 702 423 Bytes, entpackt 1 000 089 910 Bytes) | sha256 `393f8a14e2f5fb96746aaab342997a40641001fbd5bf9592a080a8329178ee96` | viele, darunter Deutsch und Polnisch; die API hat **kein** Sprachfeld, die App bietet nur „Automatisch“ | Apache-2.0 (Qwen3-ASR-0.6B, Export für Sherpa-ONNX) |
| `qwen3-asr-0.6b-int8-rowwise` | Hugging Face [sakurasui/Qwen3-ASR-0.6B-sherpa-onnx-int8](https://huggingface.co/sakurasui/Qwen3-ASR-0.6B-sherpa-onnx-int8) (870 MB) | – | wie `qwen3-asr-0.6b-int8`; Decoder row-wise int8, `lm_head` 4 Bit | Apache-2.0, Community-Export |
| `cohere-transcribe-14lang-int8` | [sherpa-onnx-cohere-transcribe-14-lang-int8-2026-04-01.tar.bz2](https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-cohere-transcribe-14-lang-int8-2026-04-01.tar.bz2) (1 699 791 751 Bytes, entpackt 2 889 366 934 Bytes) | sha256 `bd582588d50685a795dcd2807ab77e11361b8312d96c53884682def45ab4206d` | 14 Sprachen, darunter `de` und `pl`. Sprache **muss** gesetzt sein. `encoder.int8.onnx.data` ist 2 731 503 072 Bytes | Apache-2.0, Quelle [CohereLabs/cohere-transcribe-03-2026](https://huggingface.co/CohereLabs/cohere-transcribe-03-2026) |
| `cohere-transcribe-2-nano-compact` | Hugging Face [douinc/cohere-transcribe-2.0-nano-sherpa-onnx-compact](https://huggingface.co/douinc/cohere-transcribe-2.0-nano-sherpa-onnx-compact) (5 Dateien, zusammen 458 MB; `SHA256SUMS` liegt bei) | per `sha256sum -c SHA256SUMS` | 14 Sprachen, darunter `de` und `pl`. Sprache **muss** gesetzt sein. Dateien heißen `encoder.onnx`/`decoder.onnx` (ohne `.int8`) | Apache-2.0, Community-Export von [CohereLabs/cohere-transcribe-2.0-nano](https://huggingface.co/CohereLabs/cohere-transcribe-2.0-nano) |
| `whisper-tiny` | [sherpa-onnx-whisper-tiny.tar.bz2](https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-whisper-tiny.tar.bz2) (116 204 861 Bytes, entpackt 256 587 653 Bytes) | veröffentlichte Größe; GitHub-Digest leer. sha256 des Archivs selbst berechnet: `c46116994e539aa165266d96b325252728429c12535eb9d8b6a2b10f129e66b1` | mehrsprachig, `de`, `pl` oder leer = automatisch. INT8: Encoder 13 MB, Decoder 86 MB | MIT (OpenAI Whisper), Sherpa-Export von k2-fsa |
| `whisper-base` | [sherpa-onnx-whisper-base.tar.bz2](https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-whisper-base.tar.bz2) (207 557 382 Bytes, entpackt 453 070 311 Bytes) | veröffentlichte Größe; GitHub-Digest leer. sha256 selbst berechnet: `911b2083efd7c0dca2ac3b358b75222660dc09fb716d64fbfc417ba6c99ff3de` | wie tiny. INT8: Encoder 28 MB, Decoder 125 MB | MIT, wie tiny |

Die App nimmt bei Whisper die INT8-Dateien, wenn sie im Archiv liegen, sonst die normalen ONNX-Dateien.

### Nicht verfügbar

**Cohere Transcribe 2.0-nano** gibt es seit 15.12.2026 als Sherpa-ONNX-Export der Community (`cohere-transcribe-2-nano-compact`, siehe oben), nicht im offiziellen Release `asr-models`. Im Emulator-Test vom 17.12. ist es genauer als die 14-lang-Fassung und braucht ein Fünftel des RAMs ([Ergebnis](emulator-ergebnisse/2026-12-17/ERGEBNIS.md)).

## Test-WAV

16 Dateien in `app/src/main/assets/testaudio/`: je 3 Sätze und 5 Wörter (Farben und Tiere) auf Deutsch und Polnisch. Der erwartete Text steht in `erwartet.tsv`.

Erzeugt mit Piper auf der CPU, Stimmen `de_DE-thorsten-medium` und `pl_PL-gosia-medium` (dieselben wie der Dienst auf Port 8792). 16 kHz, mono, PCM 16 bit. Neu erzeugen:

```bash
./tools/testaudio-erzeugen.sh
```

## Auf dem Emulator

APK installieren (Emulator muss schon laufen; diese App startet ihn nicht):

```bash
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

Modell auf das Gerät bringen. Das Skript streamt die Dateien per `run-as` in den internen App-Speicher (nur Debug-APK, keine Zwischenkopie):

```bash
tools/modell-aufs-geraet.sh whisper-tiny
tools/modell-aufs-geraet.sh --entfernen whisper-tiny
```

Dasselbe mit `whisper-base`, `qwen3-asr-0.6b-int8` oder `cohere-transcribe-14lang-int8`. `adb push` nach `/sdcard/Android/data/…` klappt unter Android 16 nicht zuverlässig: Legt die Shell den Ordner an, bevor die App es tut, sieht die App ihn nicht („nicht vorhanden“). Cohere passt auf dem Emulator auch nicht doppelt (Zwischenkopie) in den Speicher.

WAV-Test ohne Mikrofon, alle deutschen und polnischen Dateien, Sprache automatisch:

```bash
adb shell am force-stop de.galas.spracherkennung
adb shell am start -n de.galas.spracherkennung/.MainActivity --ez wavtest true --es modell whisper-tiny --es sprache auto
```

Nur Deutsch, festes `de`:

```bash
adb shell am force-stop de.galas.spracherkennung
adb shell am start -n de.galas.spracherkennung/.MainActivity --ez wavtest true --es modell whisper-tiny --es sprache de
```

Cohere versteht kein „Automatisch“. Mit `--es sprache auto` nimmt der WAV-Test die Sprache aus der jeweiligen Datei (`de` oder `pl`). Am Mikrofon muss man Deutsch oder Polnisch wählen.

Fertigmeldung im Log: `WAVTEST_FERTIG`. Ergebnisdatei:

```bash
adb exec-out run-as de.galas.spracherkennung cat files/wavtest-letzter-lauf.txt
```

Liegt der Ordner auf der SD-Karte, geht auch:

```bash
adb shell cat /sdcard/Android/data/de.galas.spracherkennung/files/wavtest-letzter-lauf.txt
```

Die erste Zeile ist `STATUS ok` oder `STATUS fehler`.

## Was die App misst

Nach jedem Lauf hängt sie eine Zeile an `messungen.csv` im selben Ordner:

Ladezeit (nur die erste WAV eines Laufs, danach 0), Audiolänge, Erkennungszeit, Echtzeitfaktor (Erkennungszeit geteilt durch Audiolänge), Speicher PSS in KB, APK-Größe, Modellordner-Größe, Wortfehlerrate, erwarteter und erkannter Text.

Die Wortfehlerrate ist die Levenshtein-Distanz der Wörter, geteilt durch die Anzahl der erwarteten Wörter. Großschreibung und Satzzeichen zählen nicht. Beim Mikrofon gibt es keinen erwarteten Text und keine Rate.

Bedienung: Modell und Sprache wählen. „Aufnahme starten“ und noch einmal tippen zum Stoppen, oder „Halten und sprechen“. „WAV-Dateien testen“ spielt die eingebauten Dateien ab.
