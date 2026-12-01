#!/usr/bin/env python3
"""Prüft validate_qwen_proxy_mutation (live vs. Vorschlag) mit den Pfaden aus dem 0.29.1-Nachttest."""
import importlib.util, json, sys
from pathlib import Path

def load(path):
    spec = importlib.util.spec_from_file_location(Path(path).stem.replace(".", "_"), path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod

J = lambda d: json.dumps(d).encode()
CASES = [  # (method, path, body, soll_gesperrt)
    ("POST", "/session", J({"cwd": "/srv/ai/workspaces"}), False),
    ("POST", "/session", J({"cwd": "/srv/ai/workspaces", "modelServiceId": "local-coder(openai)"}), False),
    ("POST", "/session", J({"cwd": "/srv/ai/workspaces", "modelServiceId": "coder-model(qwen-oauth)"}), True),
    ("POST", "/session", J({"cwd": "/srv/ai/workspaces", "startupConfig": {"modelServiceId": "local-quality(openai)"}}), False),
    ("POST", "/session", J({"cwd": "/srv/ai/workspaces", "startupConfig": {"modelServiceId": "coder-model(qwen-oauth)"}}), True),
    ("POST", "/session", J({"cwd": "/srv/ai/workspaces", "approvalMode": "yolo"}), True),
    ("POST", "/session/abc/model", J({"modelId": "local-fast(openai)"}), False),
    ("POST", "/session/abc/model", J({"modelId": "coder-model(qwen-oauth)"}), True),
    ("POST", "/session/abc/approval-mode", J({"mode": "default"}), False),
    ("POST", "/session/abc/approval-mode", J({"mode": "yolo"}), True),
    ("POST", "/session/abc/approval-mode", J({"mode": "auto-edit", "persist": True}), True),
    ("POST", "/session/abc/prompt", J({"prompt": []}), False),
    ("POST", "/session/abc/permission/r1", J({"outcome": {}}), False),
    ("POST", "/workspace/auth/provider", J({}), True),
    ("POST", "/workspace/auth/device-flow", J({}), True),
    ("POST", "/auth/subscription/flows", J({}), True),
    ("POST", "/auth/subscription/model", J({}), True),
    ("POST", "/auth/weixin/flows", J({}), True),
    ("POST", "/workspaces/%2Fsrv%2Fai%2Fworkspaces/auth/subscription", J({}), True),
    ("POST", "/workspaces//srv/ai/workspaces/auth/subscription", J({}), True),
    ("POST", "/workspaces//srv/ai/workspaces/settings/vision-bridge", J({}), True),
    ("POST", "/remote-access/enable", J({"address": "192.168.178.26"}), True),
    ("POST", "/web-shell/pairing", J({}), True),
    ("POST", "/daemon/update/prepare", J({}), True),
    ("POST", "/live/setup/install", J({}), True),
    ("POST", "/workspace/settings", J({}), True),
    ("POST", "/workspaces/x/settings/vision-bridge", J({}), True),
    ("PATCH", "/workspace/models", J({}), True),
    ("POST", "/workspaces/x/models/reload", J({}), True),
    ("POST", "/workspace/trust/grant", J({}), True),
    ("POST", "/session/abc/shell", J({"command": "id"}), True),
    ("GET", "/remote-access", b"", False),
    ("GET", "/workspace/providers", b"", False),
]

def run(mod):
    out = []
    for method, path, body, want in CASES:
        try:
            mod.validate_qwen_proxy_mutation(path, method, body); blocked = False
        except mod.AppError:
            blocked = True
        out.append((method, path, body.decode()[:70], want, blocked))
    return out

live = run(load("/srv/ai/apps/ki-workplace/server.py"))
prop = run(load(str(Path(__file__).with_name("server.proposed.py"))))
bad = 0
print(f"{'Methode':6} {'Pfad':55} {'soll':6} {'live':6} {'neu':6}")
for (m, p, b, want, lb), (_, _, _, _, pb) in zip(live, prop):
    s = lambda x: "SPERRT" if x else "lässt"
    flag = "" if pb == want else "  <-- FEHLER Vorschlag"
    bad += pb != want
    print(f"{m:6} {p[:55]:55} {s(want):6} {s(lb):6} {s(pb):6}{flag}  {b if 'session' in p and m=='POST' else ''}")
print(f"\nLive falsch: {sum(l[4]!=l[3] for l in live)} von {len(CASES)}; Vorschlag falsch: {bad}")
sys.exit(1 if bad else 0)
