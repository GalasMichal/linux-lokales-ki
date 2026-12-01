#!/usr/bin/env python3
"""night_scoped_shell für Qwen 0.29.1: gleiches isoliertes HOME, aber Auto-Memory aus (sonst blockiert die
Speicher-Auswahl-Anfrage den einzigen llama-server-Slot, siehe SUMMARY.md)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, "/home/mike/Projects/Linux Lokales KI/benchmarks")
import night_scoped_shell as nss  # noqa: E402

_orig = nss.write_isolated_home


def write_isolated_home() -> Path:
    home = _orig()
    path = home / "settings.json"
    settings = json.loads(path.read_text())
    settings["memory"] = {"enableManagedAutoMemory": False, "enableManagedAutoDream": False}
    path.write_text(json.dumps(settings, indent=2, ensure_ascii=False) + "\n")
    return home


nss.write_isolated_home = write_isolated_home
if __name__ == "__main__":
    raise SystemExit(nss.main())
