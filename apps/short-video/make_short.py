#!/usr/bin/env python3
"""Local vertical short (TikTok / YouTube Shorts) from a topic or storyboard.

Pipeline, all on 127.0.0.1:
  topic --Ollama--> storyboard (scenes with narration + image prompt)
  narration --ki-tts :8792 /v1/audio/speech--> WAV per scene (sets scene length)
  image prompt --KI-Arbeitsplatz :8790 /api/images/generate--> FLUX.2 still
  optional: still --/api/videos/generate--> Wan 2.2 clip for the first N scenes
  ffmpeg: Ken-Burns stills / clips at 1080x1920, captions burned in, narration mixed.

Every step writes into the job folder and is skipped when its file exists,
so a crashed run resumes with --job <dir>. Stdlib + ffmpeg only.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import wave
from datetime import datetime
from pathlib import Path

OLLAMA = "http://127.0.0.1:11434"
TTS = os.environ.get("KI_TTS_URL", "http://127.0.0.1:8792")
WORKPLACE = "http://127.0.0.1:8790"
ARCHIVE = Path("/mnt/ai-archive/ki-videos/shorts")
W, H, FPS = 1080, 1920, 30
STORY_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "scenes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "narration": {"type": "string"},
                    "image_prompt": {"type": "string"},
                },
                "required": ["narration", "image_prompt"],
            },
        },
    },
    "required": ["title", "scenes"],
}


def log(msg: str) -> None:
    print(f"[{datetime.now():%H:%M:%S}] {msg}", flush=True)


def http_json(url: str, payload: dict, timeout: int) -> dict:
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read())


def http_bytes(url: str, payload: dict, timeout: int) -> bytes:
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def make_storyboard(topic: str, seconds: int, lang: str, model: str) -> dict:
    scenes = max(4, round(seconds / 6))
    words = int(seconds * 2.4)
    per_scene = round(words / scenes)
    prompt = (
        f"Schreibe ein Storyboard für ein vertikales Kurzvideo (TikTok/YouTube Shorts) über: {topic}\n"
        f"- Sprache der Sprechertexte: {lang}. Sprich die Zuschauer mit „du“ an.\n"
        f"- Genau {scenes} Szenen. Jede narration hat {per_scene - 3} bis {per_scene + 3} Wörter (zwei Sätze), "
        f"zusammen mindestens {words} Wörter. Kürzere Texte sind ein Fehler.\n"
        "- Szene 1 ist ein Hook: eine überraschende Frage oder Aussage.\n"
        "- Die letzte Szene fordert zur Interaktion auf (Frage an die Zuschauer, Kommentar, Folgen).\n"
        "- image_prompt: englisch, konkret, ein Motiv, filmisch, Hochformat, keine Schrift im Bild.\n"
        "Antworte nur mit JSON."
    )
    messages = [{"role": "user", "content": prompt}]
    for _ in range(3):
        body = {
            "model": model,
            "messages": messages,
            "format": STORY_SCHEMA,
            "stream": False,
            "think": False,
            "options": {"temperature": 0.7, "num_ctx": 8192},
        }
        out = http_json(f"{OLLAMA}/api/chat", body, timeout=600)
        story = json.loads(out["message"]["content"])
        got = sum(len(s["narration"].split()) for s in story["scenes"])
        log(f"Storyboard-Entwurf: {len(story['scenes'])} Szenen, {got}/{words} Wörter")
        if got >= words * 0.85:
            break
        messages += [
            out["message"],
            {"role": "user", "content": f"Zu kurz: {got} Wörter. Schreibe jede narration länger, insgesamt mindestens {words} Wörter. Nur JSON."},
        ]
    http_json(f"{OLLAMA}/api/generate", {"model": model, "keep_alive": 0}, timeout=60)
    return story


def wav_seconds(path: Path) -> float:
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / w.getframerate()


def render_voice(job: Path, story: dict, lang: str, speed: float) -> None:
    for i, scene in enumerate(story["scenes"]):
        out = job / f"voice-{i:02d}.wav"
        if not out.exists():
            data = http_bytes(
                f"{TTS}/v1/audio/speech",
                {"input": scene["narration"], "voice": lang, "speed": speed, "response_format": "wav"},
                timeout=300,
            )
            out.write_bytes(data)
        scene["seconds"] = round(wav_seconds(out) + 0.25, 3)


def newest(directory: Path, suffixes: tuple[str, ...]) -> Path:
    files = [p for p in directory.iterdir() if p.suffix.lower() in suffixes]
    if not files:
        raise RuntimeError(f"no {suffixes} in {directory}")
    return max(files, key=lambda p: p.stat().st_mtime)


def render_images(job: Path, story: dict, style: str, seed: int) -> None:
    for i, scene in enumerate(story["scenes"]):
        out = job / f"image-{i:02d}.png"
        if out.exists():
            continue
        t0 = time.monotonic()
        res = {}
        # 768x1344 (9:16) needs the newer workplace; older deployments only allow 768x1024.
        for width, height in ((768, 1344), (768, 1024)):
            try:
                res = http_json(
                    f"{WORKPLACE}/api/images/generate",
                    {"prompt": f"{scene['image_prompt']}, {style}", "width": width, "height": height, "seed": seed + i},
                    timeout=600,
                )
            except urllib.error.HTTPError as exc:
                res = {"ok": False, "error": exc.read().decode("utf-8", "replace")[:300]}
            if res.get("ok") or "Bildgr" not in str(res.get("error")):
                break
        if not res.get("ok"):
            raise RuntimeError(f"image {i}: {res.get('error')}")
        shutil.copy2(newest(Path(res["archive_directory"]), (".png",)), out)
        log(f"Bild {i + 1}/{len(story['scenes'])} in {time.monotonic() - t0:.0f}s")


def render_clips(job: Path, story: dict, count: int, seed: int) -> None:
    for i, scene in enumerate(story["scenes"][:count]):
        out = job / f"clip-{i:02d}.mp4"
        if out.exists():
            continue
        t0 = time.monotonic()
        res = http_json(
            f"{WORKPLACE}/api/videos/generate",
            {
                "prompt": f"{scene['image_prompt']}, smooth slow camera motion, cinematic",
                "input_path": str(job / f"image-{i:02d}.png"),
                "width": 704,
                "height": 1280,
                "length": 81,
                "seed": seed + i,
            },
            timeout=1200,
        )
        if not res.get("ok"):
            raise RuntimeError(f"clip {i}: {res.get('error')}")
        shutil.copy2(newest(Path(res["archive_directory"]), (".mp4", ".webm", ".mkv")), out)
        log(f"Clip {i + 1}/{count} in {time.monotonic() - t0:.0f}s")


def ass_time(t: float) -> str:
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def caption_events(story: dict, words_per_caption: int = 3) -> list[tuple[float, float, str]]:
    """Split each scene's narration into short captions, timed by character share of the scene."""
    events = []
    start = 0.0
    for scene in story["scenes"]:
        words = scene["narration"].split()
        groups = [" ".join(words[i : i + words_per_caption]) for i in range(0, len(words), words_per_caption)]
        total = sum(len(g) + 1 for g in groups) or 1
        speak = scene["seconds"] - 0.25
        t = start
        for g in groups:
            d = speak * (len(g) + 1) / total
            events.append((t, t + d, g))
            t += d
        start += scene["seconds"]
    return events


def write_ass(path: Path, events: list[tuple[float, float, str]]) -> None:
    head = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: Cap,DejaVu Sans,86,&H00FFFFFF,&H0000FFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,7,2,2,80,80,620,1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    lines = []
    for a, b, text in events:
        safe = re.sub(r"[{}\\]", "", text).upper()
        lines.append(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},Cap,,0,0,0,,{{\\fad(60,60)}}{safe}")
    path.write_text(head + "\n".join(lines) + "\n", encoding="utf-8")


def ffmpeg(*args: str) -> None:
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def render_segments(job: Path, story: dict) -> list[Path]:
    segs = []
    moves = [
        "z='min(zoom+0.0009,1.25)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
        "z='1.2':x='(iw-iw/zoom)*on/{n}':y='ih/2-(ih/zoom/2)'",
        "z='max(1.25-0.0009*on,1.0)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
        "z='1.2':x='(iw-iw/zoom)*(1-on/{n})':y='ih/2-(ih/zoom/2)'",
    ]
    for i, scene in enumerate(story["scenes"]):
        seg = job / f"seg-{i:02d}.mp4"
        segs.append(seg)
        if seg.exists():
            continue
        dur = scene["seconds"]
        clip = job / f"clip-{i:02d}.mp4"
        if clip.exists():
            # Wan clip is ~3.4 s: slow it to fill the scene, cover-crop to 9:16.
            clip_len = float(
                subprocess.run(
                    ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(clip)],
                    capture_output=True, text=True, check=True,
                ).stdout.strip()
            )
            factor = max(1.0, dur / clip_len)
            vf = f"setpts={factor:.4f}*PTS,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},tpad=stop_mode=clone:stop_duration={dur}"
            ffmpeg("-i", str(clip), "-an", "-vf", vf, "-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", str(seg))
        else:
            n = math.ceil(dur * FPS)
            move = moves[i % len(moves)].replace("{n}", str(n))
            # Cover-scale the still to 1216x2160 (9:16 with headroom) so zoompan has pixels to pan.
            vf = f"scale=1216:2160:force_original_aspect_ratio=increase,crop=1216:2160,zoompan={move}:d={n}:s={W}x{H}:fps={FPS}"
            ffmpeg("-loop", "1", "-i", str(job / f"image-{i:02d}.png"), "-vf", vf, "-frames:v", str(n), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", str(seg))
    return segs


def assemble(job: Path, story: dict, segs: list[Path], music: Path | None) -> Path:
    (job / "segments.txt").write_text("".join(f"file '{s.name}'\n" for s in segs))
    ffmpeg("-f", "concat", "-safe", "0", "-i", str(job / "segments.txt"), "-c", "copy", str(job / "video-silent.mp4"))
    voice_list = job / "voices.txt"
    padded = []
    for i, scene in enumerate(story["scenes"]):
        p = job / f"voicepad-{i:02d}.wav"
        ffmpeg("-i", str(job / f"voice-{i:02d}.wav"), "-af", f"apad=whole_dur={scene['seconds']:.3f}", "-ar", "44100", "-ac", "1", str(p))
        padded.append(p)
    voice_list.write_text("".join(f"file '{p.name}'\n" for p in padded))
    ffmpeg("-f", "concat", "-safe", "0", "-i", str(voice_list), "-c", "copy", str(job / "voice.wav"))
    write_ass(job / "captions.ass", caption_events(story))
    out = job / "short.mp4"
    inputs = ["-i", str(job / "video-silent.mp4"), "-i", str(job / "voice.wav")]
    if music:
        inputs += ["-stream_loop", "-1", "-i", str(music)]
        mix = "[1:a]volume=1.0[v];[2:a]volume=0.12[m];[v][m]amix=inputs=2:duration=first[a]"
        audio_map = ["-filter_complex", mix, "-map", "0:v", "-map", "[a]"]
    else:
        audio_map = ["-map", "0:v", "-map", "1:a"]
    ffmpeg(
        *inputs, *audio_map,
        "-vf", f"ass={job / 'captions.ass'}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-shortest", str(out),
    )
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--topic", help="Thema; das Storyboard schreibt ein lokales LLM")
    src.add_argument("--storyboard", type=Path, help="fertiges storyboard.json (title, scenes[narration, image_prompt])")
    src.add_argument("--job", type=Path, help="abgebrochenen Job-Ordner fortsetzen")
    ap.add_argument("--seconds", type=int, default=60, help="Ziellänge (Storyboard aus --topic)")
    ap.add_argument("--lang", default="de")
    ap.add_argument("--speed", type=float, default=1.1, help="Sprechtempo 0.5–2.0")
    ap.add_argument("--model", default="local-fast", help="Ollama-Modell für das Storyboard")
    ap.add_argument("--clips", type=int, default=0, help="so viele erste Szenen als Wan-Clip statt Standbild")
    ap.add_argument("--style", default="cinematic lighting, highly detailed, vertical composition")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--music", type=Path, help="optionale Hintergrundmusik (leise gemischt)")
    ap.add_argument("--out", type=Path, default=ARCHIVE)
    args = ap.parse_args()

    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg fehlt")
    if args.job:
        job = args.job
        story = json.loads((job / "storyboard.json").read_text())
    else:
        job = args.out / datetime.now().strftime("%Y%m%d-%H%M%S")
        job.mkdir(parents=True)
        t0 = time.monotonic()
        story = make_storyboard(args.topic, args.seconds, args.lang, args.model) if args.topic else json.loads(args.storyboard.read_text())
        log(f"Storyboard: {len(story['scenes'])} Szenen in {time.monotonic() - t0:.0f}s")
    timings = {}
    for name, step in (
        ("voice", lambda: render_voice(job, story, args.lang, args.speed)),
        ("images", lambda: render_images(job, story, args.style, args.seed)),
        ("clips", lambda: render_clips(job, story, args.clips, args.seed)),
    ):
        t0 = time.monotonic()
        step()
        timings[name] = round(time.monotonic() - t0, 1)
        (job / "storyboard.json").write_text(json.dumps(story, indent=2, ensure_ascii=False) + "\n")
        log(f"{name}: {timings[name]}s")
    t0 = time.monotonic()
    out = assemble(job, story, render_segments(job, story), args.music)
    timings["ffmpeg"] = round(time.monotonic() - t0, 1)
    total = sum(s["seconds"] for s in story["scenes"])
    (job / "timings.json").write_text(json.dumps({**timings, "video_seconds": round(total, 1)}, indent=2) + "\n")
    log(f"fertig: {out} ({total:.0f}s Video) {timings}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
