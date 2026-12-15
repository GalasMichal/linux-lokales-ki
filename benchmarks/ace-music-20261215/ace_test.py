"""ACE Music V1 Flash in ComfyUI 0.49: zwei Stücke über die API (:8188), Laufzeit + Dateien.
Graph wie Vorlage audio_ace_music_flash (ABC-Partitur -> Encoder -> KSampler ab3, 15 Schritte)."""
import json
import sys
import time
import urllib.request
from pathlib import Path

API = "http://127.0.0.1:8188"
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else ".")

STUECKE = [
    {
        "name": "spiel-loop",
        "caption": "Cheerful instrumental video game background music for a children's adventure game, 120 BPM, 4/4, C major. "
                   "Playful marimba melody, pizzicato strings, soft flute, light hand percussion and a warm bass. "
                   "Loopable, no vocals, bright and friendly forest mood.",
        "lyrics": "",
        "dauer": 45.0,
    },
    {
        "name": "kinderlied-de",
        "caption": "Fröhliches deutsches Kinderlied, 100 BPM, 4/4, G-Dur, German-language vocals. "
                   "Klare, warme Frauenstimme, Ukulele, Glockenspiel, sanfte Trommel und Klatschen.",
        "lyrics": "[Verse]\nDer kleine Fuchs läuft durch den Wald,\nder Wind ist frisch, die Nacht ist kalt.\n\n"
                  "[Chorus]\nLauf, lauf, kleiner Fuchs,\nspring über Stock und Stein!\nLauf, lauf, kleiner Fuchs,\nbald bist du wieder daheim!",
        "dauer": 45.0,
    },
]


def graph(s, seed=42):
    return {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "ace_music_v1_flash_int8_convrot.safetensors"}},
        "6": {"class_type": "AceMusicFlashGenerateABC", "inputs": {
            "clip": ["1", 1], "caption": s["caption"], "lyrics": s["lyrics"], "duration": s["dauer"], "seed": seed,
            "max_abc_tokens": 8192, "plan_mode": "generate"}},
        "7": {"class_type": "TextEncodeAceMusicFlash", "inputs": {
            "clip": ["1", 1], "caption": s["caption"], "lyrics": s["lyrics"], "duration": s["dauer"], "seed": seed,
            "use_abc": False, "plan_mode": "use supplied plan", "plan_mode.plan": ["6", 1], "abc": ["6", 0]}},
        "8": {"class_type": "EmptyAceMusicFlashLatentAudio", "inputs": {"seconds": ["7", 1], "batch_size": 1}},
        "9": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["7", 0]}},
        "10": {"class_type": "KSampler", "inputs": {
            "model": ["1", 0], "positive": ["7", 0], "negative": ["9", 0], "latent_image": ["8", 0], "seed": seed,
            "steps": 15, "cfg": 1.0, "sampler_name": "ab3", "scheduler": "simple", "denoise": 1.0}},
        "11": {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["10", 0], "vae": ["1", 2]}},
        "13": {"class_type": "SaveAudioAdvanced", "inputs": {
            "audio": ["11", 0], "filename_prefix": f"audio/ace_test_{s['name']}", "format": "mp3", "format.quality": "V0"}},
    }


def run(s):
    req = urllib.request.Request(API + "/prompt", data=json.dumps({"prompt": graph(s)}).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        pid = json.loads(urllib.request.urlopen(req).read())["prompt_id"]
    except urllib.error.HTTPError as e:
        return {"ok": False, "error": e.read().decode()[:2000]}
    t0 = time.monotonic()
    while True:
        h = json.loads(urllib.request.urlopen(f"{API}/history/{pid}").read())
        if pid in h and h[pid].get("status", {}).get("completed") is not None:
            break
        if time.monotonic() - t0 > 1800:
            return {"ok": False, "error": "timeout"}
        time.sleep(2)
    st = h[pid]["status"]
    files = [a for o in h[pid].get("outputs", {}).values() for a in o.get("audio", [])]
    return {"ok": st.get("status_str") == "success", "wall_s": round(time.monotonic() - t0, 1),
            "files": files, "error": None if st.get("status_str") == "success" else st.get("messages", [])[-3:]}


report = {s["name"]: run(s) for s in STUECKE}
(OUT / "ergebnis.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
print(json.dumps(report, indent=2, ensure_ascii=False))
