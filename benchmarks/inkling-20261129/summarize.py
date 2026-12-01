#!/usr/bin/env python3
"""Tabellen für SUMMARY.md aus den Ergebnissen der Nacht 29./30.11."""
from __future__ import annotations

import collections
import json
import re
import statistics
from pathlib import Path

HERE = Path(__file__).parent
OLD = HERE.parent / "flint-realistic-20261108"


def rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = {}
    for line in path.read_text().splitlines():
        d = json.loads(line)
        out[(d["task"], d["run_id"])] = d  # letzter Versuch zählt
    return list(out.values())


def all_rows(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text().splitlines()] if path.exists() else []


def bench_line(name: str, path: Path) -> str:
    res = rows(path)
    if not res:
        return f"| {name} | – | – | – | – |"
    solved = [r for r in res if r["resolved"]]
    total_min = sum(r["elapsed_s"] for r in all_rows(path)) / 60
    med = statistics.median(r["elapsed_s"] for r in solved) if solved else 0
    fails = collections.Counter(r["error_class"] for r in res if not r["resolved"])
    return (f"| {name} | **{len(solved)}/{len(res)}** ({100 * len(solved) // len(res)} %) | {total_min:.0f} min "
            f"| {med:.0f} s | {', '.join(f'{k} {v}' for k, v in fails.most_common()) or '–'} |")


def per_task(paths: dict[str, Path]) -> str:
    tasks = sorted({r["task"] for p in paths.values() for r in rows(p)})
    head = "| Aufgabe | " + " | ".join(paths) + " |\n|---|" + "---:|" * len(paths)
    lines = [head]
    for t in tasks:
        cells = []
        for p in paths.values():
            rs = [r for r in rows(p) if r["task"] == t]
            cells.append(f"{sum(r['resolved'] for r in rs)}/{len(rs)}" if rs else "–")
        lines.append(f"| {t} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def musts_passed(r: dict) -> int:
    out = ((r.get("score") or {}).get("musts") or {}).get("out", "")
    m = re.search(r"(\d+) passed", out)
    return int(m.group(1)) if m else 0


def long_line(name: str, path: Path) -> str:
    res = rows(path)
    if not res:
        return f"| {name} | – | – | – |"
    runs = ", ".join(
        f"{musts_passed(r)}/18{' ✔' if r['resolved'] else ''} ({r['elapsed_s'] / 60:.0f} min, {r['error_class']})"
        for r in sorted(res, key=lambda r: r["run_id"])
    )
    return f"| {name} | **{sum(r['resolved'] for r in res)}/{len(res)}** | {max(musts_passed(r) for r in res)}/18 | {runs} |"


def needle_table() -> str:
    lines = ["| Modell | Kontext | Prompt-Tokens | gefunden | Prompt-Zeit | VRAM |", "|---|---:|---:|---:|---:|---:|"]
    for l in (HERE / "needle.jsonl").read_text().splitlines():
        d = json.loads(l)
        if d.get("error"):
            lines.append(f"| {d['model']} | {d['ctx'] // 1024}K | – | Fehler: {d['error'][:40]} | – | – |")
            continue
        lines.append(f"| {d['model']} | {d['ctx'] // 1024}K | {d.get('prompt_tokens')} | {d.get('hits')}/3 "
                     f"| {d.get('prompt_s')} s | {d.get('vram_mib', 0) / 1024:.1f} GB |")
    return "\n".join(lines)


def gdscript_table() -> str:
    p = HERE / "gdscript-v2.jsonl"
    if not p.exists():
        return "(noch keine Daten)"
    by = collections.defaultdict(list)
    for l in p.read_text().splitlines():
        d = json.loads(l)
        by[d["model"]].append(d)
    lines = ["| Modell | Godot 4 parst fehlerfrei | Godot-3-Altlasten | Zeit gesamt | Fehlgeschlagen |", "|---|---:|---:|---:|---|"]
    for m, ds in by.items():
        ok = sum(bool(d.get("parse_ok")) for d in ds)
        g3 = sum(len(d.get("godot3") or []) for d in ds)
        bad = ", ".join(d["task"] for d in ds if not d.get("parse_ok"))
        lines.append(f"| {m} | **{ok}/{len(ds)}** | {g3} | {sum(d['s'] for d in ds) / 60:.1f} min | {bad or '–'} |")
    return "\n".join(lines)


if __name__ == "__main__":
    print("## Coding 11×3 (64K)\n")
    print("| Modell | gelöst | Zeit 33 Läufe | Median bis gelöst | Fehler |\n|---|---:|---:|---:|---|")
    print(bench_line("Inkling 2 Mini IQ3_S", HERE / "inkling-medium/results.jsonl"))
    print(bench_line("Bonsai 2.5 27B Q2_0", HERE / "bonsai-medium/results.jsonl"))
    print(bench_line("Flint + Thinking (8.11.)", OLD / "flint-final11/results.jsonl"))
    print(bench_line("Quality 27B (8.11.)", OLD / "quality-final11/results.jsonl"))
    print()
    print(per_task({"Inkling": HERE / "inkling-medium/results.jsonl", "Bonsai": HERE / "bonsai-medium/results.jsonl",
                    "Flint": OLD / "flint-final11/results.jsonl", "Quality": OLD / "quality-final11/results.jsonl"}))
    print("\n## Langer Task colony_sim\n")
    print("| Modell | gelöst | beste MUST-Quote | Läufe (MUST-Tests bestanden) |\n|---|---:|---:|---|")
    print(long_line("Inkling 128K", HERE / "long-inkling-v3/results.jsonl"))
    print(long_line("Bonsai 128K", HERE / "long-bonsai-v3/results.jsonl"))
    print(long_line("Flint 64K", HERE / "long-flint/results.jsonl"))
    print(long_line("Quality 64K", HERE / "long-quality/results.jsonl"))
    print("\n## Kontext (Nadel-Test)\n")
    print(needle_table())
    print("\n## GDScript (Godot 4.7.1 --check-only)\n")
    print(gdscript_table())
