# Test 15.12.2026: ACE Music V1 Flash in ComfyUI 0.49

- **Modell:** [Comfy-Org/ACE-Music-V1-Flash](https://huggingface.co/Comfy-Org/ACE-Music-V1-Flash), Datei `ace_music_v1_flash_int8_convrot.safetensors` (6,9 GB, SHA256 `488199cc…fa71f`), ein Checkpoint mit Modell, Text-Encoder und VAE. Abgelegt in `/srv/ai/models/comfyui/checkpoints/`.
- **Lizenz:** ACE-Music-V1-Flash Community License.
  - Kommerzielle Nutzung ist erlaubt, solange der Jahresumsatz unter 500 000 USD liegt. Darüber braucht es eine eigene Lizenz.
  - Einzelne Audio-Ausgaben müssen nicht gekennzeichnet werden.
  - Verboten ist, mit den Ausgaben andere Modelle zu trainieren.
- **Graph:** wie die Vorlage `audio_ace_music_flash`. Erst schreibt ein Sprachmodell eine ABC-Partitur samt Plan, dann folgt der Encoder, danach KSampler `ab3` mit 15 Schritten, am Ende das Audio-VAE. Skript: `ace_test.py`, Aufruf über die API auf `:8188`.

## Ergebnis

| Stück | Länge | Rechenzeit | Datei |
|---|---:|---:|---|
| Spielmusik-Loop (instrumental, Marimba/Flöte/Pizzicato, 120 BPM) | 44 s | 72 s (inkl. Kaltstart) | `spiel-loop.mp3` |
| Deutsches Kinderlied mit Gesang („Lauf, lauf, kleiner Fuchs“) | 44 s | **39 s** | `kinderlied-de.mp3` |

- Beide Läufe ohne Fehler, Ausgabe in 48 kHz Stereo (MP3 V0). Warm ist die Erzeugung schneller als Echtzeit.
- Lautstärke im Mittel −18 dB beim Instrumental, −14 dB beim Lied. Stille oder Aussetzer gibt es nicht.
- **Offen:** Mike muss anhören, ob die Stücke musikalisch taugen, ob der deutsche Gesang verständlich ist und ob der Loop sauber schließt.

## Möglich ab hier

Musik und Lieder mit bis zu 600 s Länge, in 30 Sprachen oder rein instrumental. Lyrics werden mit `[Verse]`/`[Chorus]` markiert; leere Lyrics ergeben ein Instrumental.

Nicht möglich: Referenz-Audio, Stimmklon, einzelne Spuren (Stems) und das Nachbearbeiten einzelner Abschnitte.
