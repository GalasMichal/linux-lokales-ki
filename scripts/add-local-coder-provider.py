#!/usr/bin/env python3
"""Trägt die Rolle local-coder in ~/.qwen/settings.json ein (Sicherung daneben).

Nur ein zusätzlicher Provider-Eintrag; das aktuelle Modell und alle anderen Einstellungen bleiben.
"""
from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

SETTINGS = Path.home() / ".qwen" / "settings.json"
ENTRY = {
    "id": "local-coder",
    "name": "Local Coder - Inkling 2 Mini (128K, llama.cpp)",
    "envKey": "OLLAMA_API_KEY",
    "baseUrl": "http://127.0.0.1:11438/v1",
    "generationConfig": {
        "timeout": 900000,
        "maxRetries": 1,
        "contextWindowSize": 131072,
        "extra_body": {"reasoning_effort": "medium", "chat_template_kwargs": {"reasoning_effort": "medium"}},
    },
}

data = json.loads(SETTINGS.read_text())
providers = data["modelProviders"]["openai"]
if any(p.get("id") == "local-coder" for p in providers):
    raise SystemExit("local-coder ist schon eingetragen, nichts geändert.")
backup = SETTINGS.with_name(f"settings.json.bak-local-coder-{time.strftime('%Y%m%d-%H%M%S')}")
shutil.copy2(SETTINGS, backup)
after = next((i + 1 for i, p in enumerate(providers) if p.get("id") == "local-fast"), len(providers))
providers.insert(after, ENTRY)
SETTINGS.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
print(f"local-coder eingetragen. Sicherung: {backup}")
