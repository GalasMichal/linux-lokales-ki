"""Wan 2.2 TI2V 5B (Arbeitsplatz-Workflow, 704x1280, 49 Frames, 20 Schritte) mit und ohne Model Sparse Attention.
Direkt gegen ComfyUI :8188. min_tokens=0, weil 49 Frames nur ~11 400 Tokens haben (Standard 12 288 -> dicht)."""
import copy
import json
import shutil
import sys
import time
import urllib.request
from pathlib import Path

API = "http://127.0.0.1:8188"
WF = Path("/home/mike/Projects/Linux Lokales KI/apps/ki-workplace/workflows/wan22-ti2v-5b-api-v1.json")
INPUT = Path("/srv/ai/apps/ComfyUI-0.49.0/input")
OUT = Path(sys.argv[1]).resolve()
SRC = Path(sys.argv[2])  # Startbild (Laden-Bild aus dem ComfyUI-Regressionstest)

VARIANTEN = [
    ("dicht", None),
    ("spark20", {"selection": "spark-attn", "selection.keep_percent": 20.0}),
    ("sol13", {"selection": "sol-attn", "selection.tau": 1.3}),
]


def graph(sparse, name, seed=7):
    g = copy.deepcopy(json.loads(WF.read_text()))
    g["6"]["inputs"]["text"] = "slow camera push-in, warm flickering light"
    g["56"]["inputs"]["image"] = "wan_sparse_start.png"
    g["3"]["inputs"].update({"seed": seed, "steps": 20, "cfg": 5.0})
    g["58"]["inputs"]["filename_prefix"] = f"video/wan_sparse_{name}"
    if sparse:
        g["90"] = {"class_type": "BlockSparseAttention",
                   "inputs": {"model": ["48", 0], **sparse, "start_percent": 0.0, "end_percent": 1.0, "min_tokens": 0,
                              "dense_blocks": "", "extra_tokens": 256, "sink_conditioning": "exact_kv_and_rows", "verbose": False}}
        g["3"]["inputs"]["model"] = ["90", 0]
    return g


def run(sparse, name, seed=7):
    req = urllib.request.Request(API + "/prompt", data=json.dumps({"prompt": graph(sparse, name, seed)}).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        pid = json.loads(urllib.request.urlopen(req).read())["prompt_id"]
    except urllib.error.HTTPError as e:
        return {"ok": False, "error": e.read().decode()[:1500]}
    t0 = time.monotonic()
    while True:
        h = json.loads(urllib.request.urlopen(f"{API}/history/{pid}").read())
        if pid in h and h[pid].get("status", {}).get("completed") is not None:
            break
        if time.monotonic() - t0 > 1800:
            return {"ok": False, "error": "timeout"}
        time.sleep(2)
    st = h[pid]["status"]
    files = [f for o in h[pid].get("outputs", {}).values() for k in ("images", "videos", "gifs") for f in o.get(k, [])]
    return {"ok": st.get("status_str") == "success", "wall_s": round(time.monotonic() - t0, 1), "files": files,
            "error": None if st.get("status_str") == "success" else st.get("messages", [])[-2:]}


OUT.mkdir(parents=True, exist_ok=True)
shutil.copy2(SRC, INPUT / "wan_sparse_start.png")
# Aufwärmen (Modelle laden), damit "dicht" nicht den Kaltstart trägt
report = {"warmup": run(None, "warmup", seed=8)}  # anderer Seed, sonst liefert "dicht" den Cache
for name, sparse in VARIANTEN:
    report[name] = run(sparse, name)
    print(name, report[name], flush=True)
(OUT / "ergebnis.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
