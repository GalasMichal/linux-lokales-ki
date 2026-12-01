#!/usr/bin/env python3
"""Funktionstest Qwen 0.29.1 (Test-Serve :4172): Lesen/Schreiben mit local-quality und local-coder, Lazy Tools."""
import json, os, sys, time
from pathlib import Path
REPO = Path("/home/mike/Projects/Linux Lokales KI")
OUT = Path(__file__).resolve().parent
os.environ.setdefault("CBD_SCOPED_PORT", "4172")
os.environ.setdefault("CBD_OUT", str(OUT))
os.environ.setdefault("CBD_TURN_TIMEOUT", "900")
sys.path.insert(0, str(REPO / "benchmarks"))
import night_scoped_shell as nss  # noqa: E402

BASE = "http://127.0.0.1:4172"
W = "/srv/ai/workspaces/qwen-0291-func"
CODER = os.environ.get("FUNC_CODER_MODEL", "local-coder(openai)")
CASES = [
    ("quality-read", "local-quality(openai)", f"Lies die Datei {W}/info.txt mit dem Lese-Werkzeug und nenne nur die geheime Zahl."),
    ("quality-write", "local-quality(openai)", f"Lege die Datei {W}/quality_out.txt an. Inhalt genau: QUALITY-OK"),
    ("quality-lazy-mcp", "local-quality(openai)", "Nutze tool_search mit query 'select:knowledge_search' und rufe danach knowledge_search mit query 'Qwen Update' auf. Antworte mit der Anzahl der Treffer."),
    ("quality-lazy-memory", "local-quality(openai)", "Nutze tool_search mit query 'select:memory_load' und rufe danach memory_load auf. Nenne danach nur das erste Wort aus STATE."),
    ("coder-read", CODER, f"Lies {W}/calc.py und sag in einem Satz, was an add() falsch ist."),
    ("coder-write", CODER, f"Korrigiere den Fehler in {W}/calc.py, so dass add(a, b) die Summe liefert. Ändere sonst nichts."),
    ("coder-lazy-mcp", CODER, "Nutze tool_search mit query 'select:knowledge_search' und rufe danach knowledge_search mit query 'local-coder' auf. Antworte mit der Anzahl der Treffer."),
]
only = set(sys.argv[1:])
nss.install_voter(BASE)
results = []
for name, model, prompt in CASES:
    if only and name not in only:
        continue
    t0 = time.time()
    try:
        r = nss.run_probe_prompt(BASE, prompt, model_id=model)
        r["ok_run"] = True
    except Exception as exc:  # noqa: BLE001
        r = {"ok_run": False, "error": repr(exc)}
    r.update({"case": name, "model": model, "seconds": round(time.time() - t0, 1)})
    print(json.dumps({k: r.get(k) for k in ("case", "seconds", "ok_run", "error")}, ensure_ascii=False), flush=True)
    print("  tools:", [(t.get("name"), t.get("status")) for t in r.get("tools", [])], flush=True)
    print("  text:", (r.get("text") or "")[-300:].replace("\n", " "), flush=True)
    results.append(r)
    (OUT / os.environ.get("FUNC_RESULTS", "results.json")).write_text(json.dumps(results, indent=2, ensure_ascii=False, default=str) + "\n")
