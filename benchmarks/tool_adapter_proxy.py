#!/usr/bin/env python3
"""Localhost-only tool-call adapter. Forwards 127.0.0.1:11437 → 11434.

Some models (Flint) call tools by the names of their training harness
(`shell`, `read_file(path=…)`). Qwen Code rejects those and its loop guard
ends the turn. This proxy rewrites tool calls in OpenAI chat responses onto
the tool schemas sent in the request — only when the target tool exists and
the mapping is unambiguous. Every rewrite is logged.

Usage: tool_adapter_proxy.py [LOG_JSONL] [PORT] [UPSTREAM]
(UPSTREAM z. B. http://127.0.0.1:8095 für llama-server; nur 127.0.0.1)

Mit ADAPTER_LAZY_UNIT (Rolle local-coder) startet der Adapter diese systemd-User-Unit
erst bei der ersten Anfrage: Ollama-Modelle entladen, warten bis genug VRAM frei ist,
dann starten. Nach ADAPTER_IDLE_S Sekunden ohne Anfrage wird die Unit wieder gestoppt.
"""

from __future__ import annotations

import json
import os
import select
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.client import HTTPConnection
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

UPSTREAM = sys.argv[3] if len(sys.argv) > 3 else "http://127.0.0.1:11434"
if not UPSTREAM.startswith("http://127.0.0.1:"):
    raise SystemExit("UPSTREAM muss auf 127.0.0.1 zeigen")
LOG = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/tool-adapter.jsonl")
HOST = "127.0.0.1"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 11437
REDACT = ("authorization", "x-api-key", "api-key")

LAZY_UNIT = os.environ.get("ADAPTER_LAZY_UNIT")
LAZY_MODEL = os.environ.get("ADAPTER_MODEL_ID", "local-coder")
IDLE_S = int(os.environ.get("ADAPTER_IDLE_S", "900"))
NEED_MIB = int(os.environ.get("ADAPTER_NEED_MIB", "14000"))
GPU_WAIT_S = int(os.environ.get("ADAPTER_GPU_WAIT_S", "600"))
# Solange diese Datei existiert, gibt der KI-Arbeitsplatz ein warmes ComfyUI frei.
WANT_FILE = Path(os.environ.get("ADAPTER_WANT_FILE", f"/run/user/{os.getuid()}/local-coder.want"))
OLLAMA = "http://127.0.0.1:11434"
# Qwen 0.29.1 fragt mit tool_choice=required und max_tokens 32000; Inkling hängt sich darin auf.
MAX_TOKENS_REQUIRED = int(os.environ.get("ADAPTER_MAX_TOKENS_REQUIRED", "0"))
START_LOCK = threading.Lock()
ACTIVITY = {"last": time.time(), "busy": 0}
ACTIVITY_LOCK = threading.Lock()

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


BRIDGE_ARG_KEYS = ("args", "parameters", "params", "input")


def guess_core_tool(args: dict) -> str | None:
    """Core tool for a bridge call without `name`, only when the argument set is unambiguous."""
    keys = set(args)
    if "command" in keys:
        return "run_shell_command"
    if "file_path" in keys and "content" in keys:
        return "write_file"
    if "file_path" in keys and keys & {"old_string", "new_string"}:
        return "edit"
    if keys and keys <= {"file_path", "offset", "limit"}:
        return "read_file"
    return None


def normalize_bridge(args: dict) -> tuple[dict, list[str]]:
    """Repair the tool_call envelope (Inkling): `args`/`parameters` instead of `arguments`,
    a doubly nested `arguments`, arguments flat on the top level, or a missing `name`."""
    out, fixes = dict(args), []
    for key in BRIDGE_ARG_KEYS:
        if "arguments" not in out and key in out:
            out["arguments"] = out.pop(key)
            fixes.append(f"{key}->arguments")
    inner = out.get("arguments")
    if isinstance(inner, dict) and set(inner) == {"arguments"}:
        out["arguments"] = inner = inner["arguments"]
        fixes.append("unnest arguments")
    if "arguments" not in out and isinstance(out.get("name"), str) and len(out) > 1:
        out = {"name": out["name"], "arguments": {k: v for k, v in out.items() if k != "name"}}
        inner = out["arguments"]
        fixes.append("flat->arguments")
    if not isinstance(out.get("name"), str):
        if isinstance(inner, str):
            try:
                inner = json.loads(inner)
            except json.JSONDecodeError:
                inner = None
        guessed = guess_core_tool(inner) if isinstance(inner, dict) else None
        if guessed:
            out["name"] = guessed
            fixes.append(f"name={guessed}")
    return out, fixes


def rewrite_call(name: str, raw_args: str, schemas: dict) -> tuple[str, str, dict | None]:
    new_name = map_name(name, schemas)
    try:
        args = json.loads(raw_args) if raw_args else {}
    except json.JSONDecodeError:
        return new_name, raw_args, ({"from": name, "to": new_name} if new_name != name else None)
    if new_name == "tool_call" and isinstance(args, dict):
        args, fixes = normalize_bridge(args)
        if fixes and isinstance(args.get("name"), str):
            inner = args.get("arguments")
            inner_raw = inner if isinstance(inner, str) else json.dumps(inner or {})
            inner_name, inner_args, inner_note = rewrite_call(args["name"], inner_raw, schemas)
            new_args = {**args, "name": inner_name, "arguments": inner_args if isinstance(inner, str) else json.loads(inner_args)}
            return new_name, json.dumps(new_args, ensure_ascii=False), {"via": "tool_call", "bridge": fixes, **(inner_note or {})}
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


def upstream_ready() -> bool:
    try:
        with urlopen(UPSTREAM + "/health", timeout=2) as resp:
            return resp.status == 200
    except Exception:
        return False


def systemctl(*args: str) -> int:
    return subprocess.run(["systemctl", "--user", *args], capture_output=True, timeout=60).returncode


def free_vram_mib() -> int:
    out = subprocess.run(["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True, timeout=10).stdout
    return int(out.split()[0]) if out.strip() else 0


def unload_ollama() -> None:
    try:
        with urlopen(OLLAMA + "/api/ps", timeout=5) as resp:
            models = json.loads(resp.read()).get("models") or []
    except Exception:
        return
    for item in models:
        body = json.dumps({"model": item.get("name") or item.get("model"), "keep_alive": 0}).encode()
        try:
            urlopen(Request(OLLAMA + "/api/generate", data=body, method="POST",
                            headers={"Content-Type": "application/json"}), timeout=30).read()
        except Exception:
            pass


def ensure_upstream() -> None:
    """Start LAZY_UNIT on demand; raises RuntimeError with a message for the user."""
    if not LAZY_UNIT or upstream_ready():
        return
    with START_LOCK:
        if upstream_ready():
            return
        WANT_FILE.touch()
        try:
            if systemctl("is-active", "--quiet", LAZY_UNIT) != 0:
                unload_ollama()
                deadline = time.time() + GPU_WAIT_S
                while free_vram_mib() < NEED_MIB:
                    if time.time() > deadline:
                        raise RuntimeError(f"GPU nach {GPU_WAIT_S} s nicht frei ({free_vram_mib()} MiB frei, "
                                           f"{NEED_MIB} nötig). Läuft ein Bildjob?")
                    time.sleep(2)
                if systemctl("start", LAZY_UNIT) != 0:
                    raise RuntimeError(f"{LAZY_UNIT} ließ sich nicht starten")
            deadline = time.time() + 300
            while not upstream_ready():
                if systemctl("is-active", "--quiet", LAZY_UNIT) != 0:
                    raise RuntimeError(f"{LAZY_UNIT} ist beim Laden beendet worden "
                                       f"(journalctl --user -u {LAZY_UNIT})")
                if time.time() > deadline:
                    raise RuntimeError(f"{LAZY_UNIT} ist nach 300 s nicht bereit")
                time.sleep(1)
        finally:
            WANT_FILE.unlink(missing_ok=True)


def idle_reaper() -> None:
    while True:
        time.sleep(30)
        with ACTIVITY_LOCK:
            idle = ACTIVITY["busy"] == 0 and time.time() - ACTIVITY["last"] > IDLE_S
        if idle and systemctl("is-active", "--quiet", LAZY_UNIT) == 0:
            systemctl("stop", LAZY_UNIT)
            sys.stderr.write(f"adapter: {LAZY_UNIT} nach {IDLE_S} s Leerlauf gestoppt\n")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:
        sys.stderr.write("adapter: " + (fmt % args) + "\n")

    def do_GET(self) -> None:
        if LAZY_UNIT and not upstream_ready():
            # Modellliste beantworten, ohne die GPU zu belegen
            if self.path.rstrip("/").endswith("/models"):
                return self._send_json(200, {"object": "list", "data": [{"id": LAZY_MODEL, "object": "model"}]})
            if self.path.rstrip("/") == "/health":
                return self._send_json(200, {"status": "idle"})
        self._forward()

    def do_POST(self) -> None:
        if not LAZY_UNIT:
            return self._forward()
        with ACTIVITY_LOCK:
            ACTIVITY["busy"] += 1
        try:
            try:
                ensure_upstream()
            except Exception as exc:  # noqa: BLE001
                self.rfile.read(int(self.headers.get("Content-Length") or 0))
                return self._send_json(503, {"error": {"message": f"local-coder: {exc}", "type": "unavailable"}})
            self._forward()
        finally:
            with ACTIVITY_LOCK:
                ACTIVITY["busy"] -= 1
                ACTIVITY["last"] = time.time()

    def _send_json(self, status: int, obj: dict) -> None:
        data = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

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
                if MAX_TOKENS_REQUIRED and body.get("tool_choice") == "required" \
                        and int(body.get("max_tokens") or 0) > MAX_TOKENS_REQUIRED:
                    body["max_tokens"] = MAX_TOKENS_REQUIRED
                    raw = json.dumps(body).encode()
                    headers = {k: v for k, v in headers.items() if k.lower() != "content-length"}
            except Exception:
                schemas = {}
        try:
            resp, payload = self._upstream(raw, headers)
            if resp is None:
                return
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

    def _client_gone(self) -> bool:
        try:
            readable, _, _ = select.select([self.connection], [], [], 0)
            return bool(readable) and self.connection.recv(1, socket.MSG_PEEK) == b""
        except OSError:
            return True

    def _upstream(self, raw: bytes, headers: dict):
        """Forward the request; if the client hangs up first, drop the upstream
        connection too, so llama-server cancels the generation and frees its slot."""
        target = urlsplit(UPSTREAM)
        conn = HTTPConnection(target.hostname, target.port, timeout=900)
        result: dict = {}

        def work() -> None:
            try:
                conn.request(self.command, self.path, body=raw or None, headers=headers)
                resp = conn.getresponse()
                result["payload"] = resp.read()
                result["resp"] = resp
            except Exception as exc:  # noqa: BLE001
                result["exc"] = exc

        worker = threading.Thread(target=work, daemon=True)
        worker.start()
        while worker.is_alive():
            worker.join(0.5)
            if worker.is_alive() and self._client_gone():
                try:
                    conn.sock.shutdown(socket.SHUT_RDWR)
                except Exception:
                    pass
                conn.close()
                sys.stderr.write(f"adapter: Client hat abgebrochen, Upstream-Anfrage {self.path} beendet\n")
                return None, b""
        conn.close()
        if "exc" in result:
            raise result["exc"]
        return result["resp"], result["payload"]


if __name__ == "__main__":
    LOG.parent.mkdir(parents=True, exist_ok=True)
    httpd = ThreadingHTTPServer((HOST, PORT), Handler)
    if LAZY_UNIT:
        threading.Thread(target=idle_reaper, daemon=True).start()
    print(f"tool-adapter-proxy {HOST}:{PORT} -> {UPSTREAM} log={LOG}", flush=True)
    httpd.serve_forever()
