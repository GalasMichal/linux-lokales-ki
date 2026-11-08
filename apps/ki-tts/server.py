#!/usr/bin/env python3
"""Local-only Piper TTS (CPU). Binds 127.0.0.1 only — no LAN, no cloud."""

from __future__ import annotations

import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import uuid
import wave
from pathlib import Path
from typing import Any

from aiohttp import web

HOST = "127.0.0.1"
PORT = int(os.environ.get("KI_TTS_PORT", "8792"))
PIPER_BIN = Path(os.environ.get("KI_PIPER_BIN", "/srv/ai/apps/piper/piper/piper"))
VOICE_ROOT = Path(os.environ.get("KI_PIPER_VOICES", "/srv/ai/models/piper/voices"))

LANG_VOICES: dict[str, str] = {
    "de": "de_DE-thorsten-medium",
    "en": "en_US-lessac-medium",
    "pl": "pl_PL-gosia-medium",
    "es": "es_ES-davefx-medium",
    "fr": "fr_FR-siwis-medium",
    "tr": "tr_TR-dfki-medium",
}

# Long narration (e.g. a 60 s short) is split into sentence chunks for Piper.
MAX_TEXT_CHARS = 5000
CHUNK_CHARS = 400
# OpenAI voice names (Open WebUI default "alloy") fall back to German.
DEFAULT_LANG = "de"


class AppError(Exception):
    def __init__(self, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status = status


def voice_model(lang: str) -> Path:
    code = lang.strip().lower()[:2]
    if code not in LANG_VOICES:
        raise AppError(f"Unsupported lang '{lang}'. Allowed: {', '.join(sorted(LANG_VOICES))}")
    base = VOICE_ROOT / code / LANG_VOICES[code]
    onnx = base.with_suffix(".onnx")
    if not onnx.is_file():
        raise AppError(f"Voice model missing for '{code}': {onnx}", 503)
    return onnx


def parse_synthesize(body: dict[str, Any]) -> tuple[str, str]:
    text = body.get("text")
    if not isinstance(text, str) or not text.strip():
        raise AppError("text must be a non-empty string")
    text = text.strip()
    if len(text) > MAX_TEXT_CHARS:
        raise AppError(f"text must be at most {MAX_TEXT_CHARS} characters")
    lang = body.get("lang", "de")
    if not isinstance(lang, str):
        raise AppError("lang must be a string")
    return text, lang


def split_text(text: str, limit: int = CHUNK_CHARS) -> list[str]:
    """Split on sentence ends; hard-wrap on spaces only when one sentence is longer than limit."""
    chunks: list[str] = []
    current = ""
    for sentence in re.split(r"(?<=[.!?…])\s+", text.strip()):
        while len(sentence) > limit:
            cut = sentence.rfind(" ", 0, limit)
            cut = cut if cut > 0 else limit
            if current:
                chunks.append(current)
                current = ""
            chunks.append(sentence[:cut].strip())
            sentence = sentence[cut:].strip()
        if current and len(current) + 1 + len(sentence) > limit:
            chunks.append(current)
            current = sentence
        else:
            current = f"{current} {sentence}".strip()
    if current:
        chunks.append(current)
    return [c for c in chunks if c]


def parse_speed(raw: Any) -> float:
    try:
        speed = float(raw if raw is not None else 1.0)
    except (TypeError, ValueError):
        raise AppError("speed must be a number")
    if not 0.5 <= speed <= 2.0:
        raise AppError("speed must be between 0.5 and 2.0")
    return speed


def concat_wavs(parts: list[bytes]) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as dst:
        for i, blob in enumerate(parts):
            with wave.open(io.BytesIO(blob), "rb") as src:
                if i == 0:
                    dst.setparams(src.getparams())
                dst.writeframes(src.readframes(src.getnframes()))
    return out.getvalue()


def synthesize_wav(text: str, lang: str, speed: float = 1.0) -> bytes:
    if not PIPER_BIN.is_file():
        raise AppError(f"Piper binary not found: {PIPER_BIN}", 503)
    model = voice_model(lang)
    parts = []
    with tempfile.TemporaryDirectory(prefix="ki-tts-") as tmp:
        for chunk in split_text(text):
            out = Path(tmp) / f"{uuid.uuid4().hex}.wav"
            proc = subprocess.run(
                [
                    str(PIPER_BIN),
                    "--model",
                    str(model),
                    "--length_scale",
                    f"{1.0 / speed:.3f}",
                    "--output_file",
                    str(out),
                ],
                input=chunk.encode("utf-8"),
                capture_output=True,
                check=False,
            )
            if proc.returncode != 0 or not out.is_file():
                detail = proc.stderr.decode("utf-8", errors="replace")[:400]
                raise AppError(f"Piper failed: {detail or proc.returncode}", 500)
            parts.append(out.read_bytes())
    return concat_wavs(parts)


def wav_to_mp3(data: bytes) -> bytes:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise AppError("mp3 needs ffmpeg; request response_format=wav", 503)
    proc = subprocess.run(
        [ffmpeg, "-hide_banner", "-loglevel", "error", "-i", "pipe:0", "-f", "mp3", "-q:a", "4", "pipe:1"],
        input=data,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise AppError("ffmpeg mp3 encode failed", 500)
    return proc.stdout


def parse_openai_speech(body: dict[str, Any]) -> tuple[str, str, float, str]:
    """OpenAI /v1/audio/speech: `voice` is a language code (de, en, …); unknown names use DEFAULT_LANG."""
    text = body.get("input")
    if not isinstance(text, str) or not text.strip():
        raise AppError("input must be a non-empty string")
    text = text.strip()
    if len(text) > MAX_TEXT_CHARS:
        raise AppError(f"input must be at most {MAX_TEXT_CHARS} characters")
    voice = str(body.get("voice") or DEFAULT_LANG).strip().lower()[:2]
    lang = voice if voice in LANG_VOICES else DEFAULT_LANG
    fmt = str(body.get("response_format") or "mp3").lower()
    if fmt not in ("mp3", "wav"):
        raise AppError("response_format must be mp3 or wav")
    return text, lang, parse_speed(body.get("speed")), fmt


async def api_status(_request: web.Request) -> web.Response:
    voices: dict[str, str] = {}
    missing: list[str] = []
    for lang, name in LANG_VOICES.items():
        path = VOICE_ROOT / lang / f"{name}.onnx"
        voices[lang] = str(path)
        if not path.is_file():
            missing.append(lang)
    return web.json_response(
        {
            "ok": PIPER_BIN.is_file() and not missing,
            "host": HOST,
            "port": PORT,
            "piper_bin": str(PIPER_BIN),
            "voice_root": str(VOICE_ROOT),
            "languages": sorted(LANG_VOICES),
            "voices": voices,
            "missing": missing,
        }
    )


async def api_synthesize(request: web.Request) -> web.Response:
    try:
        body = await request.json()
    except json.JSONDecodeError:
        raise AppError("Invalid JSON body")
    if not isinstance(body, dict):
        raise AppError("JSON body must be an object")
    text, lang = parse_synthesize(body)
    data = synthesize_wav(text, lang, parse_speed(body.get("speed")))
    return web.Response(body=data, content_type="audio/wav")


async def api_openai_speech(request: web.Request) -> web.Response:
    try:
        body = await request.json()
    except json.JSONDecodeError:
        raise AppError("Invalid JSON body")
    if not isinstance(body, dict):
        raise AppError("JSON body must be an object")
    text, lang, speed, fmt = parse_openai_speech(body)
    data = synthesize_wav(text, lang, speed)
    if fmt == "mp3":
        return web.Response(body=wav_to_mp3(data), content_type="audio/mpeg")
    return web.Response(body=data, content_type="audio/wav")


@web.middleware
async def error_middleware(request: web.Request, handler):
    try:
        return await handler(request)
    except AppError as exc:
        return web.json_response({"error": exc.message}, status=exc.status)


def create_app() -> web.Application:
    app = web.Application(middlewares=[error_middleware])
    app.router.add_get("/api/tts/status", api_status)
    app.router.add_post("/api/tts/synthesize", api_synthesize)
    app.router.add_post("/v1/audio/speech", api_openai_speech)
    return app


def main() -> None:
    web.run_app(create_app(), host=HOST, port=PORT)


if __name__ == "__main__":
    main()
