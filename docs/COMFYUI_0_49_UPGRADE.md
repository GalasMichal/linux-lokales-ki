# ComfyUI 0.49.0 Upgrade (15.12.2026)

Mike: „mach comfy ui“. Den Anstoß gab der Scout-Bericht vom 15.12.

## Umschalten

- **Tree:** `/srv/ai/apps/ComfyUI-0.49.0` (Tag `v0.49.0`, shallow clone). `extra_model_paths.yaml` und `user/` sind aus 0.46.0 kopiert.
- **Venv:** `/srv/ai/venvs/comfyui-0.49`, eine Kopie von `comfyui-0.46`, danach `pip install -r requirements.txt`. Torch bleibt 2.13.0+cu130.
  - Geändert haben sich nur: Frontend 1.59.6 → 1.61.21, Templates 0.11.111 → 0.11.135, Embedded Docs 0.5.17 → 0.5.20, comfy-kitchen 0.2.41 → 0.2.44, comfy-aimdo 0.6.0 → 0.6.2.
- **Unit:** Die Flags bleiben gleich (`--disable-comfy-compiler --reserve-vram 3 --disable-pinned-memory`). `COMFY_INPUT` im KI-Arbeitsplatz zeigt jetzt auf `ComfyUI-0.49.0/input`.
- **Skripte:** `scripts/apply-comfyui-0.49.0.sh` und `scripts/rollback-comfyui-0.49.0.sh` (zurück auf 0.46.0, das noch komplett vorhanden ist).

## Tests (Workplace-API, gleiche Seeds, `benchmarks/comfyui-0.49-20261215/`)

| Test | 0.46.0 | 0.49.0 |
|---|---:|---:|
| FLUX.2 klein 1024² | PASS 77 s | PASS 83 s |
| Qwen-Image 2.1 Edit 1024² | PASS 98 s | **PASS 66 s** |
| Wan 2.2 TI2V 49 Frames 704×1280 | FAIL¹ | PASS 188 s |

¹ Das ist kein ComfyUI-Fehler. Die VRAM-Prüfung des Arbeitsplatzes hat abgebrochen, weil nach dem Entladen nur 1911 MiB frei waren (verlangt: 2000 MiB). Am 19.11. brauchte 0.46 230 s.

- **Bilder:** gleiche Komposition und Qualität, Details weichen leicht ab (mittlere Abweichung ~11/255). Gegenüberstellung in `benchmarks/comfyui-0.49-20261215/vergleich-0.46-0.49.jpg`, links 0.46, rechts 0.49.
- **Edit 32 % schneller:** wahrscheinlich durch die CUDA-Graphs für Qwen Image 2.1 (#17964) und weil Sampler-Tensoren früher freigegeben werden (#18354).

## Neu verfügbar (noch nicht genutzt)

- **Seamless Tiling:** Nodes „Seemless Tiling“ und „Seemless Tiling (VAE)“ für FLUX, Qwen Image und andere Modelle. Damit entstehen kachelbare Texturen für Godot.
- **ACE Music V1 Flash:** Musik und Songs. Das Modell `ace_music_v1_flash_int8_convrot.safetensors` (~6,9 GB) ist nicht geladen.
- **Model Sparse Attention:** Spark-Attention für Video und große Modelle.
- **Chat-Nodes:** Chat mit Qwen-LLM in ComfyUI, auch mit Bildern.
- **Direct3D-V3 / V3-1.1:** Bild → 3D.
- **BiRefNet-v2:** Hintergrundentfernung.
- **Masken:** ImageBlur und ImageSharpen funktionieren jetzt mit Masken.
- **Mehrere Workflows gleichzeitig:** Teil 1 ist enthalten.
