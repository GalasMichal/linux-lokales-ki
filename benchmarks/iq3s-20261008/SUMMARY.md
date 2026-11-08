# IQ3_S gegen Q4 bei 64k — 2026-10-08

RTX 5080 16 GB, 32 GB RAM, Ollama 0.35.1. Kontext bei beiden **65536**, nicht gesenkt. Renderer `qwen3.8`, Parser `qwen3.5`, Thinking aus. `local-quality` wurde nicht umgestellt.

Getestet: ISTA-DASLab `Qwen3.8-27B-GSQ-RCO-GGUF:IQ3_S` (Alias `bench-qwen38-27b-iq3s`, mit Vision-Projektor) gegen `local-quality` (Q4_K_M). Kurze Python-Funktion `merge_sorted`, danach Tool-Call `multiply(17, 23)`.

| | IQ3_S | Q4 `local-quality` |
| --- | --- | --- |
| Schreiben | 6,3 dann 9,5 Token/s | 12,6 dann 11,8 Token/s |
| CPU / GPU | 23 % / 77 % | 50 % / 50 % |
| VRAM | 14816 / 16303 MiB | 14350 / 16303 MiB |
| Tool | getroffen | getroffen |

Ergebnis: IQ3_S liegt mehr auf der GPU und schreibt trotzdem langsamer. Bei 64k lohnt der Wechsel nicht. Gewichte nach dem Test gelöscht.
