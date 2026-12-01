# ComfyUI 0.46.0 Upgrade

Stand: 2026-11-19. Offizielle Stable `v0.46.0` vom 18.11.2026 (von 0.38.0).

## Cutover

- Tree: `/srv/ai/apps/ComfyUI-0.46.0` (Tag `v0.46.0`, shallow clone). `extra_model_paths.yaml` und `user/` aus 0.38.0 kopiert.
- Venv: `/srv/ai/venvs/comfyui-0.46` (Python 3.13.16, Torch 2.13.0+cu130 wie bisher; comfy-aimdo 0.6.0, comfy-kitchen 0.2.41, Frontend 1.59.6, Templates 0.11.111, transformers 5.23.0). 6,3 GB.
- Unit: `~/.config/systemd/user/comfyui.service` → WorkingDirectory 0.46.0, Port `8188`, weiter mit `--disable-comfy-compiler`.
- Workplace: `COMFY_INPUT = /srv/ai/apps/ComfyUI-0.46.0/input` (live und Repo). Output bleibt `/srv/ai/apps/ComfyUI/output`. Modelle/Workflows unverändert.
- Skripte: `scripts/apply-comfyui-0.46.0.sh`, `scripts/rollback-comfyui-0.46.0.sh` (zurück auf 0.38.0; seit 29.11. unbrauchbar, Tree + venv von 0.38 gelöscht).
- Backup: `/mnt/ai-archive/backups/comfyui-0.46-20261119-102340/` (Unit, Workplace-`server.py`, `user/`, `pip freeze` 0.38).

## Tests (Workplace-API, gleiche Seeds, `benchmarks/comfyui-0.46-20261119/`)

| Test | 0.38.0 | 0.46.0 |
|---|---:|---:|
| FLUX.2 klein 1024² (inkl. Kaltstart) | PASS 110 s | PASS 111 s |
| Qwen-Image 2.1 Edit 1024² | PASS 133 s | PASS 136 s |
| Wan 2.2 TI2V 49 Frames 704×1280 | PASS 233 s | PASS 230 s |

Bild: max. Pixelabweichung 6/255 (optisch identisch). Edit: optisch identisch. Alle 22 Workflow-Nodes vorhanden.

## Neu verfügbar (noch nicht genutzt)

Native Nodes für TRELLIS.2 / Pixal3D (Bild → 3D), FLUX.3 (Bild + Video), PAN 2, `VideoDeflicker`; CLIP-Typen u. a. `flux3`, `pan2`, `yue2`, `ace`. Modelle dafür sind nicht heruntergeladen.
