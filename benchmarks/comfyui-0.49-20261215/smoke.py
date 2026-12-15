"""Workplace smoke for a ComfyUI version: image -> edit -> video via :8790, timings + outputs."""
import json
import sys
import time
import urllib.request
from pathlib import Path

API = "http://127.0.0.1:8790"
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)


def post(path, payload, timeout=1200):
    req = urllib.request.Request(API + path, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = json.loads(e.read() or b"{}")
    return body, round(time.monotonic() - t0, 1)


def first_file(result, exts):
    manifest = result.get("manifest")
    if manifest:
        m = json.loads(Path(manifest).read_text())
        for key in ("outputs", "files", "images", "videos"):
            for item in m.get(key, []) or []:
                p = item if isinstance(item, str) else item.get("path") or item.get("archive_path")
                if p and p.lower().endswith(exts):
                    return p
    d = Path(result.get("archive_directory", "/nonexistent"))
    hits = sorted(x for x in d.rglob("*") if x.suffix.lower() in exts)
    return str(hits[0]) if hits else None


report = {}
img, t = post("/api/images/generate", {"prompt": "a cozy pixel-art game shop interior, warm light, cinematic", "width": 1024, "height": 1024, "seed": 7})
report["image_1024"] = {"ok": img.get("ok"), "wall_s": t, "runtime_s": img.get("runtime_seconds"), "error": img.get("error")}
src = first_file(img, (".png", ".webp", ".jpg")) if img.get("ok") else None
report["image_1024"]["file"] = src

if src:
    ed, t = post("/api/images/edit", {"instruction": "make it a snowy winter night outside the window", "input_path": src, "width": 1024, "height": 1024, "seed": 7})
    report["edit_1024"] = {"ok": ed.get("ok"), "wall_s": t, "runtime_s": ed.get("runtime_seconds"), "error": ed.get("error"), "file": first_file(ed, (".png", ".webp", ".jpg")) if ed.get("ok") else None}
    vid, t = post("/api/videos/generate", {"prompt": "slow camera push-in, warm flickering light", "input_path": src, "width": 704, "height": 1280, "seed": 7, "length": 49})
    report["video_49f"] = {"ok": vid.get("ok"), "wall_s": t, "runtime_s": vid.get("runtime_seconds"), "error": vid.get("error"), "file": first_file(vid, (".mp4", ".webm")) if vid.get("ok") else None}

post("/api/gpu/cleanup", {}, timeout=120)
(OUT / "smoke.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
print(json.dumps(report, indent=2, ensure_ascii=False))
