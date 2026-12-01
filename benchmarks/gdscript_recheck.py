#!/usr/bin/env python3
"""Prüft gespeicherte GDScript-Antworten erneut (mit Projekt-Import), ohne das Modell neu zu fragen.

  python3 gdscript_recheck.py in.jsonl out.jsonl
"""
from __future__ import annotations

import json
import sys

from gdscript_check import check

src, dst = sys.argv[1], sys.argv[2]
with open(dst, "w") as out:
    for line in open(src):
        d = json.loads(line)
        if "code" in d:
            d["parse_ok_v1"] = d.get("parse_ok")
            d["parse_ok"], d["errors"] = check(d["code"])
        out.write(json.dumps(d, ensure_ascii=False) + "\n")
        print(d["model"], d["task"], d.get("parse_ok_v1"), "->", d.get("parse_ok"), (d.get("errors") or "")[:120].replace("\n", " | "))
