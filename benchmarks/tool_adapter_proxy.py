#!/usr/bin/env python3
"""Localhost-only tool-call adapter. Forwards 127.0.0.1:11437 → 11434.

Some models (Flint) call tools by the names of their training harness
(`shell`, `read_file(path=…)`). Qwen Code rejects those and its loop guard
ends the turn. This proxy rewrites tool calls in OpenAI chat responses onto
the tool schemas sent in the request — only when the target tool exists and
the mapping is unambiguous. Every rewrite is logged.

Usage: tool_adapter_proxy.py [LOG_JSONL] [PORT]
"""

from __future__ import annotations

import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, urlopen

UPSTREAM = "http://127.0.0.1:11434"
LOG = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/tool-adapter.jsonl")
HOST = "127.0.0.1"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 11437
REDACT = ("authorization", "x-api-key", "api-key")

NAME_ALIASES = {
    "run_shell_command": ("shell", "bash", "run_command", "exec", "execute", "terminal", "run", "command"),
    "read_file": ("read", "view", "cat", "open_file", "view_file"),
    "write_file": ("write", "create_file", "create", "save_file"),
    "edit": ("edit_file", "str_replace", "str_replace_editor", "replace", "apply_edit", "patch"),
    "grep_search": ("grep", "search", "search_files", "rg", "ripgrep"),
    "glob": ("find_files", "find", "file_search"),
    "list_directory": ("ls", "list_dir", "list_files", "listdir"),
}
PARAM_ALIASES = {
    "file_path": ("path", "filepath", "filename", "file", "target_file"),
    "absolute_path": ("path", "file_path", "filepath"),
    "old_string": ("old_str", "old", "old_text", "search"),
    "new_string": ("new_str", "new", "new_text", "replacement", "file_str", "edit_text", "edit_string"),
    "command": ("cmd", "script", "commands"),
    "content": ("text", "contents", "file_text", "data", "file_plain"),
    "path": ("dir", "directory", "dir_path", "folder"),
    "pattern": ("query", "regex", "glob"),
}


# Qwen Code core tools. With lazy tool loading the request only carries
# tool_search/tool_call, but the model may still call these by name.
CORE_SCHEMAS = {
    "read_file": ["file_path", "offset", "limit"],
    "write_file": ["file_path", "content"],
    "edit": ["file_path", "old_string", "new_string", "replace_all"],
    "run_shell_command": ["command", "description", "is_background", "directory"],
    "grep_search": ["pattern", "path", "glob"],
    "glob": ["pattern", "path"],
    "list_directory": ["path", "ignore"],
}


def tool_schemas(body: dict) -> dict[str, dict]:
    out = {name: {"properties": {k: {} for k in keys}} for name, keys in CORE_SCHEMAS.items()}
    for t in body.get("tools") or []:
        fn = t.get("function") if isinstance(t, dict) else None
        if isinstance(fn, dict) and fn.get("name"):
            out[fn["name"]] = fn.get("parameters") or {}
    return out


def map_name(name: str, schemas: dict) -> str:
    if name in schemas:
        return name
    low = name.lower()
    for target, aliases in NAME_ALIASES.items():
        if target in schemas and (low == target or low in aliases):
            return target
    return name


WORKDIR_KEYS = ("workdir", "cwd", "working_dir", "working_directory")


def map_args(args: dict, schema: dict, core: bool = False) -> dict:
    props = schema.get("properties") or {}
    if not props or not isinstance(args, dict):
        return args
    out = dict(args)
    # Single-entry multi-edit list (`edits: [{old_str, new_str}]`) flattens into one edit.
    edits = out.get("edits")
    if "old_string" in props and isinstance(edits, list) and len(edits) == 1 and isinstance(edits[0], dict):
        out.pop("edits")
        for key, value in edits[0].items():
            out.setdefault(key, value)
    # Shell working dir: Qwen's `directory` is workspace-relative, so prefix a cd instead.
    if "command" in props and isinstance(out.get("command"), str):
        for key in WORKDIR_KEYS:
            wd = out.pop(key, None)
            if isinstance(wd, str) and wd:
                out["command"] = f"cd {json.dumps(wd)} && {out['command']}"
                break
    for key in list(out):
        if key in props:
            continue
        for target, aliases in PARAM_ALIASES.items():
            if target in props and target not in out and key in aliases:
                out[target] = out.pop(key)
                break
    if core:
        # Qwen rejects additional properties (e.g. shell `timeout`) on its core tools.
        out = {k: v for k, v in out.items() if k in props}
    return out


def rewrite_call(name: str, raw_args: str, schemas: dict) -> tuple[str, str, dict | None]:
    new_name = map_name(name, schemas)
    try:
        args = json.loads(raw_args) if raw_args else {}
    except json.JSONDecodeError:
        return new_name, raw_args, ({"from": name, "to": new_name} if new_name != name else None)
    if new_name == "tool_call" and isinstance(args, dict) and isinstance(args.get("name"), str):
        inner = args.get("arguments")
        inner_raw = inner if isinstance(inner, str) else json.dumps(inner or {})
        inner_name, inner_args, inner_note = rewrite_call(args["name"], inner_raw, schemas)
        if not inner_note:
            return new_name, raw_args, None
        new_args = {**args, "name": inner_name, "arguments": inner_args if isinstance(inner, str) else json.loads(inner_args)}
        return new_name, json.dumps(new_args, ensure_ascii=False), {"via": "tool_call", **inner_note}
    new_args = map_args(args, schemas.get(new_name) or {}, core=new_name in CORE_SCHEMAS)
    changed = new_name != name or new_args != args
    note = {"from": name, "to": new_name, "args_from": sorted(args), "args_to": sorted(new_args)} if changed else None
    return new_name, json.dumps(new_args, ensure_ascii=False), note


def rewrite_sse(text: str, schemas: dict) -> tuple[str, list]:
    """Merge streamed tool-call fragments per index, rewrite, emit once at the first fragment."""
    lines = text.split("\n")
    parsed = []
    calls: dict[int, dict] = {}
    for line in lines:
        obj = None
        if line.startswith("data:") and line[5:].strip() not in ("", "[DONE]"):
            try:
                obj = json.loads(line[5:].strip())
            except json.JSONDecodeError:
                obj = None
        parsed.append((line, obj))
        if not obj:
            continue
        for choice in obj.get("choices") or []:
            for tc in (choice.get("delta") or {}).get("tool_calls") or []:
                slot = calls.setdefault(tc.get("index", 0), {"id": None, "name": "", "args": ""})
                fn = tc.get("function") or {}
                slot["id"] = slot["id"] or tc.get("id")
                slot["name"] += fn.get("name") or ""
                slot["args"] += fn.get("arguments") or ""
    if not calls:
        return text, []
    notes = []
    final = {}
    for idx, c in calls.items():
        name, args, note = rewrite_call(c["name"], c["args"], schemas)
        final[idx] = {"index": idx, "id": c["id"], "type": "function", "function": {"name": name, "arguments": args}}
        if note:
            notes.append(note)
    if not notes:
        return text, []
    emitted: set[int] = set()
    out = []
    for line, obj in parsed:
        if not obj:
            out.append(line)
            continue
        touched = False
        for choice in obj.get("choices") or []:
            delta = choice.get("delta") or {}
            if not delta.get("tool_calls"):
                continue
            touched = True
            keep = []
            for tc in delta["tool_calls"]:
                idx = tc.get("index", 0)
                if idx not in emitted:
                    emitted.add(idx)
                    keep.append(final[idx])
            if keep:
                delta["tool_calls"] = keep
            else:
                del delta["tool_calls"]
        out.append("data: " + json.dumps(obj, ensure_ascii=False) if touched else line)
    return "\n".join(out), notes


def rewrite_json(payload: dict, schemas: dict) -> list:
    notes = []
    for choice in payload.get("choices") or []:
        for tc in (choice.get("message") or {}).get("tool_calls") or []:
            fn = tc.get("function") or {}
            name, args, note = rewrite_call(fn.get("name") or "", fn.get("arguments") or "", schemas)
            fn["name"], fn["arguments"] = name, args
            if note:
                notes.append(note)
    return notes


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:
        sys.stderr.write("adapter: " + (fmt % args) + "\n")

    def do_GET(self) -> None:
        self._forward()

    def do_POST(self) -> None:
        self._forward()

    def _forward(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        headers = {k: v for k, v in self.headers.items() if k.lower() not in REDACT and k.lower() != "host"}
        schemas = {}
        model = None
        if raw and self.path.rstrip("/").endswith("/chat/completions"):
            try:
                body = json.loads(raw.decode())
                schemas = tool_schemas(body)
                model = body.get("model")
                if os.environ.get("ADAPTER_DUMP"):
                    Path(os.environ["ADAPTER_DUMP"]).write_text(json.dumps(body, ensure_ascii=False))
            except Exception:
                schemas = {}
        req = Request(UPSTREAM + self.path, data=raw or None, method=self.command, headers=headers)
        try:
            with urlopen(req, timeout=900) as resp:
                payload = resp.read()
                ctype = resp.headers.get("Content-Type", "")
                notes = []
                if schemas:
                    text = payload.decode("utf-8", "replace")
                    if "event-stream" in ctype:
                        text, notes = rewrite_sse(text, schemas)
                    else:
                        try:
                            obj = json.loads(text)
                            notes = rewrite_json(obj, schemas)
                            text = json.dumps(obj, ensure_ascii=False)
                        except json.JSONDecodeError:
                            pass
                    if notes:
                        payload = text.encode("utf-8")
                        with LOG.open("a", encoding="utf-8") as fh:
                            fh.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "model": model, "rewrites": notes}, ensure_ascii=False) + "\n")
                self.send_response(resp.status)
                for k, v in resp.headers.items():
                    if k.lower() in {"transfer-encoding", "connection", "content-length"}:
                        continue
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
        except Exception as exc:
            self.send_error(502, str(exc)[:200])


if __name__ == "__main__":
    LOG.parent.mkdir(parents=True, exist_ok=True)
    httpd = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"tool-adapter-proxy {HOST}:{PORT} -> {UPSTREAM} log={LOG}", flush=True)
    httpd.serve_forever()
