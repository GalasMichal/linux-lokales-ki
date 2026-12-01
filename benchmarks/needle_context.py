#!/usr/bin/env python3
"""Kontext-Test: drei Fakten (Nadeln) in einem langen Heuhaufen wiederfinden.

Gleicher Text für Ollama-Modelle (/api/chat mit num_ctx) und llama-server
(/v1/chat/completions). Misst Treffer, Prompt-Tempo, Antwortzeit und VRAM.

  python3 needle_context.py ollama local-quality 32768 out.jsonl
  python3 needle_context.py llama inkling 131072 out.jsonl [http://127.0.0.1:8095]
"""
from __future__ import annotations

import json
import random
import subprocess
import sys
import time
import urllib.request

NEEDLES = [
    ("Lagerhaus", "Der Code für das Lagerhaus in Riesa lautet KOBALT-7731."),
    ("Fährmann", "Der Fährmann vom Muldental heißt Bruno Wendelin Achterberg."),
    ("Funkfrequenz", "Die Funkfrequenz der Nordwache ist 147,325 MHz."),
]
ANSWERS = ["KOBALT-7731", "Achterberg", "147,325"]
WORDS = (
    "Stadt Fluss Brücke Markt Rathaus Kirche Straße Bahnhof Garten Turm Mauer Hafen "
    "Wagen Händler Bäcker Schmied Feld Wiese Wald Hügel Brunnen Laterne Glocke Tor "
    "Winter Sommer Regen Nebel Abend Morgen Licht Schatten Weg Pfad Dach Fenster"
).split()


def filler_sentence(rng: random.Random) -> str:
    w = rng.sample(WORDS, 7)
    return f"Am {w[0]} neben dem {w[1]} lag ein {w[2]}, und der {w[3]} sah zum {w[4]} beim {w[5]} und {w[6]}."


def build_prompt(target_tokens: int) -> str:
    # ~1 Token pro 3,2 Zeichen bei deutschem Fließtext; bewusst etwas darunter bleiben
    rng = random.Random(42)
    budget_chars = int(target_tokens * 0.82 * 3.2)
    parts: list[str] = []
    size = 0
    while size < budget_chars:
        s = filler_sentence(rng)
        parts.append(s)
        size += len(s) + 1
    for frac, (_, text) in zip((0.1, 0.5, 0.9), NEEDLES):
        parts.insert(int(len(parts) * frac), text)
    hay = " ".join(parts)
    return (
        "Lies den folgenden Text. Danach beantworte die Fragen.\n\n<text>\n" + hay + "\n</text>\n\n"
        "Fragen: 1) Wie lautet der Code für das Lagerhaus in Riesa? "
        "2) Wie heißt der Fährmann vom Muldental mit Nachnamen? "
        "3) Welche Funkfrequenz hat die Nordwache? Antworte knapp, eine Zeile pro Frage."
    )


def vram_used_mib() -> int:
    out = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], text=True
    )
    return int(out.strip().splitlines()[0])


def post(url: str, body: dict, timeout: int = 3600) -> dict:
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(), method="POST", headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read())


def run_ollama(model: str, ctx: int, prompt: str) -> dict:
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "think": False,
        "keep_alive": "2m",
        "options": {"num_ctx": ctx, "temperature": 0, "num_predict": 400},
    }
    r = post("http://127.0.0.1:11434/api/chat", body)
    ps = subprocess.run(["ollama", "ps"], capture_output=True, text=True).stdout.strip().splitlines()
    return {
        "answer": r["message"]["content"],
        "prompt_tokens": r.get("prompt_eval_count"),
        "prompt_s": round((r.get("prompt_eval_duration") or 0) / 1e9, 1),
        "gen_tokens": r.get("eval_count"),
        "gen_s": round((r.get("eval_duration") or 0) / 1e9, 1),
        "ollama_ps": ps[1:2],
    }


def run_llama(base: str, prompt: str) -> dict:
    body = {
        "model": "inkling",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": 1200,
        "reasoning_effort": "low",
        "chat_template_kwargs": {"reasoning_effort": "low"},
    }
    r = post(f"{base}/v1/chat/completions", body)
    t = r.get("timings") or {}
    msg = r["choices"][0]["message"]
    return {
        "answer": msg.get("content") or "",
        "reasoning_chars": len(msg.get("reasoning_content") or ""),
        "prompt_tokens": t.get("prompt_n") or (r.get("usage") or {}).get("prompt_tokens"),
        "prompt_s": round((t.get("prompt_ms") or 0) / 1000, 1),
        "gen_tokens": t.get("predicted_n"),
        "gen_s": round((t.get("predicted_ms") or 0) / 1000, 1),
    }


def main() -> int:
    backend, model, ctx, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    base = sys.argv[5] if len(sys.argv) > 5 else "http://127.0.0.1:8095"
    prompt = build_prompt(ctx)
    t0 = time.perf_counter()
    rec: dict = {"backend": backend, "model": model, "ctx": ctx, "chars": len(prompt)}
    try:
        res = run_ollama(model, ctx, prompt) if backend == "ollama" else run_llama(base, prompt)
        rec.update(res)
        rec["vram_mib"] = vram_used_mib()
        rec["hits"] = sum(a.replace(" ", "") in res["answer"].replace(" ", "") for a in ANSWERS)
    except Exception as exc:  # noqa: BLE001 — Fehler gehört ins Ergebnis
        rec["error"] = str(exc)[:500]
    rec["wall_s"] = round(time.perf_counter() - t0, 1)
    with open(out, "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(json.dumps({k: v for k, v in rec.items() if k != "answer"}, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
