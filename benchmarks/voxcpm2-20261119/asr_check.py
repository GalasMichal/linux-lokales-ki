"""Intelligibility check: transcribe TTS samples with whisper-small, report word error rate vs. the input text."""
import json
import re
import sys
from pathlib import Path

from transformers import pipeline

TEXTS = json.loads(Path(sys.argv[1]).read_text())  # {wav_path: [lang, reference_text]}
asr = pipeline("automatic-speech-recognition", model="openai/whisper-small", device=0)


def words(s):
    return re.sub(r"[^\w\s]", " ", s.lower()).split()


def wer(ref, hyp):
    r, h = words(ref), words(hyp)
    d = list(range(len(h) + 1))
    for i, rw in enumerate(r, 1):
        prev, d[0] = d[0], i
        for j, hw in enumerate(h, 1):
            prev, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, prev + (rw != hw))
    return d[len(h)] / max(len(r), 1)


rows = []
for wav, (lang, ref) in TEXTS.items():
    hyp = asr(wav, generate_kwargs={"language": lang, "task": "transcribe"}, return_timestamps=True)["text"].strip()
    rows.append({"file": Path(wav).name, "lang": lang, "wer": round(wer(ref, hyp), 3), "heard": hyp})
    print(rows[-1], flush=True)
Path(sys.argv[2]).write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n")
