#!/usr/bin/env python3
"""Fester Tempo-Test gegen llama-server :8096: ~28K-Token-Prompt aus Repo-Doku, 256 Tokens Ausgabe, ohne Prompt-Cache.
Schreibt eine JSON-Zeile nach argv[1]."""
import json
import sys
import time
import urllib.request
from pathlib import Path

REPO = Path("/home/mike/Projects/Linux Lokales KI")
SERVER = "http://127.0.0.1:8096"


def post(path: str, body: dict, timeout: int = 600) -> dict:
    req = urllib.request.Request(SERVER + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read())


def build_prompt(target_tokens: int) -> str:
    text = ""
    for path in sorted((REPO / "docs").glob("*.md")):
        text += f"\n\n# {path.name}\n" + path.read_text(errors="replace")
    # ~3,5 Zeichen pro Token, danach mit /tokenize genau zuschneiden
    text = text[: target_tokens * 5]
    tokens = post("/tokenize", {"content": text})["tokens"][:target_tokens]
    return post("/detokenize", {"tokens": tokens})["content"]


def run(prompt: str, n_predict: int) -> dict:
    t0 = time.time()
    out = post("/completion", {"prompt": prompt + "\n\nFasse die Dokumente oben in Stichpunkten zusammen.\n",
                               "n_predict": n_predict, "temperature": 0, "cache_prompt": False, "ignore_eos": True})
    t = out["timings"]
    return {"prompt_tokens": t["prompt_n"], "prompt_tps": round(t["prompt_per_second"], 1),
            "gen_tokens": t["predicted_n"], "gen_tps": round(t["predicted_per_second"], 1),
            "wall_s": round(time.time() - t0, 1)}


def main() -> int:
    run("Hallo", 16)  # Aufwärmen
    result = {"short": run(build_prompt(512), 256), "long_28k": run(build_prompt(28000), 256)}
    print(json.dumps(result))
    Path(sys.argv[1]).write_text(json.dumps(result, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
