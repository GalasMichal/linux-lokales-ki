#!/usr/bin/env python3
"""GDScript-Check: Kann ein Modell gültiges Godot-4-GDScript schreiben?

Jede Aufgabe wird an das Modell geschickt, der Codeblock in ein leeres Godot-Projekt
gelegt und mit `godot --headless --check-only` geparst. Zusätzlich werden typische
Godot-3-Muster gezählt.

  python3 gdscript_check.py ollama local-flint out.jsonl
  python3 gdscript_check.py llama inkling out.jsonl [http://127.0.0.1:8095]
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

# Reasoning für llama-Backend, z. B. high für Qwen4 (off/low/high/xhigh)
EFFORT = os.environ.get("GDS_REASONING", "medium")

GODOT = str(Path.home() / ".local/share/godot-4.7.1/Godot_v4.7.1-stable_linux.x86_64")

TASKS = {
    "touch_player": "Schreibe ein Godot-4-GDScript für einen CharacterBody2D-Spieler in einem Android-Spiel: "
    "Bewegung per virtuellem Joystick (Richtung kommt über eine Funktion set_move_dir(dir: Vector2)), "
    "einstellbare Geschwindigkeit im Inspector, Lauf-Animation über einen AnimatedSprite2D-Kindknoten, "
    "Sprite spiegeln je nach Richtung.",
    "spawner_signals": "Schreibe ein Godot-4-GDScript (extends Node2D) für einen Zombie-Spawner: Eine Timer-Kind-Node "
    "löst alle N Sekunden aus, eine exportierte PackedScene wird instanziiert und an einem zufälligen Marker2D aus "
    "einem typisierten Array platziert. Eigenes Signal zombie_spawned(zombie: Node2D). Maximal 20 lebende Zombies; "
    "wenn ein Zombie den Baum verlässt, wird gezählt.",
    "resource_save": "Schreibe ein Godot-4-GDScript mit class_name ColonySave extends Resource: exportierte Felder "
    "für Holz, Stein, Nahrung (int), Gebäudeliste (Array[Dictionary]) und Spielzeit (float). Dazu statische "
    "Funktionen save_to(path: String) und load_from(path: String) -> ColonySave mit ResourceSaver/ResourceLoader "
    "und Fehlerbehandlung.",
    "build_menu_ui": "Schreibe ein Godot-4-GDScript (extends Control) für ein Bau-Menü auf dem Handy: Es baut zur "
    "Laufzeit für jeden Eintrag eines Dictionarys {gebäude_id: {name, kosten}} einen Button in einen "
    "VBoxContainer-Kindknoten, deaktiviert Buttons, die man sich nicht leisten kann, und sendet ein Signal "
    "build_requested(id: String) beim Antippen.",
    "save_json": "Schreibe ein Godot-4-GDScript als Autoload (extends Node) für Spielstände: save_game(data: "
    "Dictionary) schreibt JSON nach user://save.json, load_game() -> Dictionary liest es (leeres Dictionary, wenn "
    "die Datei fehlt oder kaputt ist). Benutze FileAccess und JSON.",
    "tween_feedback": "Schreibe ein Godot-4-GDScript (extends Node2D) mit einer Funktion pop_damage(amount: int, "
    "at: Vector2), die ein Label erzeugt, es mit einem Tween nach oben schweben und ausblenden lässt und danach "
    "freigibt. Zusätzlich ein kurzer Bildschirm-Shake über eine exportierte Camera2D.",
}

GODOT3_PATTERNS = {
    "export var": r"^\s*export\b",
    "onready var": r"^\s*onready\b",
    "yield(": r"\byield\s*\(",
    "KinematicBody": r"\bKinematicBody(2D)?\b",
    "move_and_slide(arg)": r"move_and_slide\s*\(\s*[^)\s]",
    "connect(\"sig\", self": r"connect\s*\(\s*\"[^\"]+\"\s*,\s*self",
    ".instance()": r"\.instance\s*\(",
    "File.new()": r"\bFile\.new\s*\(",
    "setget": r"\bsetget\b",
    "tool keyword": r"^\s*tool\s*$",
}

SYSTEM = "Du bist ein erfahrener Godot-4-Entwickler. Antworte mit genau einem ```gdscript Codeblock und sonst nichts."


def post(url: str, body: dict) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=1800) as resp:
        return json.loads(resp.read())


def ask(backend: str, model: str, base: str, prompt: str) -> str:
    msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]
    if backend == "ollama":
        r = post("http://127.0.0.1:11434/api/chat", {"model": model, "messages": msgs, "stream": False,
                                                     "keep_alive": "5m", "options": {"num_ctx": 16384}})
        return r["message"]["content"]
    r = post(f"{base}/v1/chat/completions", {"model": model, "messages": msgs, "max_tokens": 12000,
                                             "reasoning_effort": EFFORT,
                                             "chat_template_kwargs": {"reasoning_effort": EFFORT}})
    return r["choices"][0]["message"].get("content") or ""


def extract(answer: str) -> str:
    m = re.findall(r"```(?:gdscript|gd)?\s*\n(.*?)```", answer, re.S)
    return max(m, key=len) if m else answer


def check(code: str) -> tuple[bool, str]:
    proj = Path(tempfile.mkdtemp(prefix="gdcheck-"))
    try:
        (proj / "project.godot").write_text("config_version=5\n")
        (proj / "check.gd").write_text(code)
        # Erst importieren, sonst kennt Godot eigene class_name-Klassen nicht (falscher Fehler)
        subprocess.run([GODOT, "--headless", "--path", str(proj), "--import"], capture_output=True, timeout=120)
        p = subprocess.run([GODOT, "--headless", "--path", str(proj), "--check-only", "--script", "check.gd"],
                           capture_output=True, text=True, timeout=120)
        out = p.stdout + p.stderr
        ok = p.returncode == 0 and "SCRIPT ERROR" not in out
        errs = [l for l in out.splitlines() if "ERROR" in l][:4]
        return ok, "\n".join(errs)
    finally:
        shutil.rmtree(proj, ignore_errors=True)


def main() -> int:
    backend, model, out = sys.argv[1], sys.argv[2], sys.argv[3]
    base = sys.argv[4] if len(sys.argv) > 4 else "http://127.0.0.1:8095"
    for name, prompt in TASKS.items():
        t0 = time.perf_counter()
        rec: dict = {"backend": backend, "model": model, "task": name}
        try:
            code = extract(ask(backend, model, base, prompt))
            ok, errs = check(code)
            g3 = [k for k, pat in GODOT3_PATTERNS.items() if re.search(pat, code, re.M)]
            rec.update({"parse_ok": ok, "errors": errs, "godot3": g3, "lines": code.count("\n") + 1, "code": code})
        except Exception as exc:  # noqa: BLE001
            rec["error"] = str(exc)[:300]
        rec["s"] = round(time.perf_counter() - t0, 1)
        with open(out, "a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(json.dumps({k: v for k, v in rec.items() if k != "code"}, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
