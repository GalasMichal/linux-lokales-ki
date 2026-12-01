#!/usr/bin/env python3
"""Kandinsky ImageSR 2.0 (GGUF Q8_0) gegen Lanczos auf Märchenschloss-Assets.

Läuft in /srv/ai/apps/imagesr-test/venv (Torch aus der ComfyUI-venv nur gelesen, per .pth).
Alpha: Farben in den transparenten Bereich ausbluten lassen, RGB mit ImageSR, Alpha mit Lanczos, wieder zusammensetzen.
"""
from __future__ import annotations

import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageFilter

MODEL_DIR = Path("/srv/ai/apps/imagesr-test/models/Kandinsky-ImageSR-2.0-GGUF")
WEIGHTS = MODEL_DIR / "Kandinsky-ImageSR-2.0-x1-Q8_0.gguf"
OUT = Path(sys.argv[1])
SRC = Path(sys.argv[2])  # Ordner mit den Original-PNGs (Kopien)
PLAN = json.loads(Path(sys.argv[3]).read_text())  # {"name.png": [[factor, creativity], ...]}


class VramPeak:
    """nvidia-smi alle 0,2 s abfragen (ganze GPU, inkl. Desktop)."""

    def __init__(self) -> None:
        self.peak = 0
        self._stop = threading.Event()
        self._t = threading.Thread(target=self._run, daemon=True)

    def _run(self) -> None:
        while not self._stop.is_set():
            out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                                 capture_output=True, text=True).stdout.strip().splitlines()
            if out:
                self.peak = max(self.peak, int(out[0]))
            time.sleep(0.2)

    def __enter__(self):
        self._t.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        self._t.join()


def bleed(rgba: Image.Image, steps: int = 24) -> Image.Image:
    """Transparente Pixel mit der Farbe der nächsten deckenden Nachbarn füllen (gegen dunkle/helle Säume)."""
    arr = np.asarray(rgba).astype(np.float32)
    rgb, a = arr[..., :3], arr[..., 3:] / 255.0
    known = (a[..., 0] > 0.5).astype(np.float32)
    acc = rgb * known[..., None]
    w = known.copy()
    img = Image.fromarray(np.uint8(np.clip(acc, 0, 255)))
    for _ in range(steps):
        if w.min() > 0:
            break
        blur_rgb = np.asarray(Image.fromarray(np.uint8(np.clip(acc, 0, 255))).filter(ImageFilter.BoxBlur(2))).astype(np.float32)
        blur_w = np.asarray(Image.fromarray(np.uint8(w * 255)).filter(ImageFilter.BoxBlur(2))).astype(np.float32) / 255.0
        fill = (w == 0) & (blur_w > 0.01)
        acc[fill] = blur_rgb[fill] / blur_w[fill][..., None] * 1.0
        w[fill] = 1.0
    rest = w == 0
    if rest.any():
        acc[rest] = rgb[known > 0].mean(axis=0) if known.any() else 128
    img = Image.fromarray(np.uint8(np.clip(acc, 0, 255)))
    return img


def lanczos(im: Image.Image, f: int) -> Image.Image:
    return im.resize((im.width * f, im.height * f), Image.LANCZOS)


def main() -> int:
    from kandinsky_image_sr.quantization import load_quantized_pipeline

    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    t0 = time.perf_counter()
    with VramPeak() as vp_load:
        pipe = load_quantized_pipeline(str(MODEL_DIR), WEIGHTS, "cuda")
    load_s = round(time.perf_counter() - t0, 1)
    print(f"[load] {load_s}s peak {vp_load.peak} MiB", flush=True)
    rows.append({"kind": "load", "seconds": load_s, "vram_peak_mib": vp_load.peak})
    for name, variants in PLAN.items():
        src = Image.open(SRC / name)
        stem = Path(name).stem
        has_alpha = src.mode in ("RGBA", "LA") or "transparency" in src.info
        src_rgba = src.convert("RGBA")
        src.convert("RGBA" if has_alpha else "RGB").save(OUT / f"{stem}__orig.png")
        rgb_in = bleed(src_rgba) if has_alpha else src.convert("RGB")
        for factor in sorted({f for f, _ in variants if f > 1}):
            lz = lanczos(src_rgba if has_alpha else src.convert("RGB"), factor)
            p = OUT / f"{stem}__lanczos_x{factor}.png"
            lz.save(p)
            rows.append({"image": name, "method": "lanczos", "factor": factor, "size": list(lz.size),
                         "bytes": p.stat().st_size})
        for factor, creativity in variants:
            torch.cuda.reset_peak_memory_stats()
            torch.cuda.synchronize()
            t = time.perf_counter()
            with VramPeak() as vp:
                res = pipe(rgb_in, upscale_factor=factor, creativity=creativity).images[0]
                torch.cuda.synchronize()
            secs = round(time.perf_counter() - t, 2)
            if has_alpha:
                alpha = src_rgba.getchannel("A").resize(res.size, Image.LANCZOS)
                res = res.convert("RGBA")
                res.putalpha(alpha)
            p = OUT / f"{stem}__sr_x{factor}_c{creativity}.png"
            res.save(p)
            row = {"image": name, "method": "imagesr", "factor": factor, "creativity": creativity,
                   "in_size": list(src.size), "size": list(res.size), "seconds": secs,
                   "torch_peak_mib": round(torch.cuda.max_memory_allocated() / 2**20),
                   "gpu_peak_mib": vp.peak, "bytes": p.stat().st_size, "alpha": has_alpha}
            rows.append(row)
            print(json.dumps(row), flush=True)
            (OUT / "measurements.json").write_text(json.dumps(rows, indent=2) + "\n")
    (OUT / "measurements.json").write_text(json.dumps(rows, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
