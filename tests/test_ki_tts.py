from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path


SERVER = Path(__file__).parents[1] / "apps" / "ki-tts" / "server.py"
SPEC = importlib.util.spec_from_file_location("ki_tts_server", SERVER)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class TtsParseTests(unittest.TestCase):
    def test_valid_request(self):
        text, lang = MODULE.parse_synthesize({"text": "  Hallo  ", "lang": "de"})
        self.assertEqual(text, "Hallo")
        self.assertEqual(lang, "de")

    def test_empty_text_rejected(self):
        with self.assertRaises(MODULE.AppError):
            MODULE.parse_synthesize({"text": " ", "lang": "de"})

    def test_unknown_lang_rejected(self):
        with self.assertRaises(MODULE.AppError):
            MODULE.voice_model("xx")


class TtsChunkTests(unittest.TestCase):
    def test_split_keeps_sentences_under_limit(self):
        text = "Erster Satz. " * 80
        chunks = MODULE.split_text(text, limit=100)
        self.assertTrue(all(len(c) <= 100 for c in chunks))
        self.assertEqual(" ".join(chunks).split(), text.split())

    def test_split_hard_wraps_long_sentence(self):
        text = "wort " * 200
        chunks = MODULE.split_text(text, limit=50)
        self.assertTrue(all(len(c) <= 50 for c in chunks))
        self.assertEqual(" ".join(chunks).split(), text.split())

    def test_speed_bounds(self):
        self.assertEqual(MODULE.parse_speed(None), 1.0)
        with self.assertRaises(MODULE.AppError):
            MODULE.parse_speed(3)

    def test_concat_wavs(self):
        import io
        import wave

        def tone(n):
            buf = io.BytesIO()
            with wave.open(buf, "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(22050)
                w.writeframes(b"\x00\x01" * n)
            return buf.getvalue()

        with wave.open(io.BytesIO(MODULE.concat_wavs([tone(10), tone(5)])), "rb") as w:
            self.assertEqual(w.getnframes(), 15)


class OpenAiSpeechTests(unittest.TestCase):
    def test_openai_voice_falls_back_to_german(self):
        text, lang, speed, fmt = MODULE.parse_openai_speech({"input": "Hallo", "voice": "alloy"})
        self.assertEqual((text, lang, speed, fmt), ("Hallo", "de", 1.0, "mp3"))

    def test_language_voice_and_wav(self):
        _, lang, speed, fmt = MODULE.parse_openai_speech({"input": "Hi", "voice": "en", "speed": 1.2, "response_format": "wav"})
        self.assertEqual((lang, speed, fmt), ("en", 1.2, "wav"))

    def test_bad_format_rejected(self):
        with self.assertRaises(MODULE.AppError):
            MODULE.parse_openai_speech({"input": "Hi", "response_format": "opus"})


if __name__ == "__main__":
    unittest.main()
