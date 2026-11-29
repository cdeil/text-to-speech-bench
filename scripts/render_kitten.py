# /// script
# requires-python = "==3.12.*"
# dependencies = [
#   "kittenml==0.9.8",
#   "onnxruntime==1.32.0",
#   "en-core-web-sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl",
# ]
# [tool.uv]
# exclude-newer = "2026-11-29T00:00:00Z"
# ///
"""Render the comparison files and export the fixed prompts' ONNX inputs.

Run with uv run --script scripts/render_kitten.py. Requires ffmpeg with libmp3lame.
Each time is a single warm raw-text-to-PCM call, including the stock frontend.
It excludes model transfer, the unmeasured warm-up, gain matching and encoding.
"""

import hashlib
import json
import math
import os
import subprocess
from pathlib import Path
from time import perf_counter

import numpy as np
from huggingface_hub import snapshot_download
from kittenml.kittentts2_tiny.model import KittenTTS2Tiny

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
MODEL = "KittenML/kitten-tts-2-pico"
REVISION = "a5632deac7d92f6178db814d933eba746a97f2dc"
VOICES = {
    "en": ("Edith", "Otis"),
    "de": ("Anna", "Paul"),
    "fr": ("Amelie", "Theo"),
    "es": ("Sofia", "Pablo"),
}
RATE = 24_000


def sha256(data):
    return hashlib.sha256(data).hexdigest()


class BenchPico(KittenTTS2Tiny):
    """Capture the exact inputs handed to ONNX by the pinned provider frontend."""

    def _run(self, lang, tokens, style, speed):
        self.chunks.append((tokens, style, speed))
        return super()._run(lang, tokens, style, speed)


def encode(waveform, output):
    """Apply EBU loudness matching and encode at a shared MP3 delivery format."""
    if not len(waveform) or not np.isfinite(waveform).all() or not np.any(waveform):
        raise ValueError(f"Empty, silent or non-finite waveform for {output}")
    pcm = np.asarray(waveform, dtype="<f4").tobytes()
    ffmpeg = [
        "ffmpeg",
        "-hide_banner",
        "-nostdin",
        "-y",
        "-f",
        "f32le",
        "-ar",
        str(RATE),
        "-ac",
        "1",
        "-i",
        "pipe:0",
    ]
    target = "loudnorm=I=-16:LRA=7:TP=-1.5"
    result = subprocess.run(
        [*ffmpeg, "-af", target + ":print_format=json", "-f", "null", "-"],
        input=pcm,
        capture_output=True,
        check=True,
    )
    report = result.stderr.decode()
    measured, _ = json.JSONDecoder().raw_decode(report[report.rindex("{") :])
    if math.isfinite(float(measured["input_i"])):
        volume_filter = (
            f"{target}:measured_I={measured['input_i']}:measured_TP={measured['input_tp']}"
            f":measured_LRA={measured['input_lra']}:measured_thresh={measured['input_thresh']}"
            f":offset={measured['target_offset']}:linear=true"
        )
    else:
        # Shorter than the integrated measurement window: match the true-peak ceiling.
        volume_filter = f"volume={-1.5 - float(measured['input_tp']):.2f}dB"
    subprocess.run(
        [
            *ffmpeg,
            "-loglevel",
            "error",
            "-af",
            volume_filter,
            "-ar",
            str(RATE),
            "-ac",
            "1",
            "-c:a",
            "libmp3lame",
            "-b:a",
            "48k",
            "-map_metadata",
            "-1",
            str(output),
        ],
        input=pcm,
        check=True,
    )


def write_json(path, value, *, compact=False):
    data = json.dumps(
        value,
        ensure_ascii=False,
        allow_nan=False,
        indent=None if compact else 2,
        separators=(",", ":") if compact else None,
    )
    path.write_text(data + "\n", encoding="utf-8")


def main():
    corpus = json.loads((SITE / "data/corpus.json").read_text(encoding="utf-8"))
    data_root = Path(
        os.getenv("TTS_BENCH_DATA", Path.home() / "data/text-to-speech-bench")
    )
    files = ["config.json", "vocab.json", "g2p/*"]
    for lang in VOICES:
        files.extend([f"kitten_tts_2_pico_{lang}.onnx", f"voices_{lang}.npz"])
    model_dir = Path(
        snapshot_download(
            MODEL,
            revision=REVISION,
            allow_patterns=files,
            cache_dir=data_root / "models/hf/hub",
        )
    )
    model = BenchPico(str(model_dir), backend="cpu", threads=2)
    models, records, recordings = {}, [], []
    (SITE / "audio").mkdir(exist_ok=True)
    for lang, voices in VOICES.items():
        graph = model_dir / model.config["languages"][lang]["model_file"]
        models[lang] = {
            "url": f"https://huggingface.co/{MODEL}/resolve/{REVISION}/{graph.name}",
            "sha256": sha256(graph.read_bytes()),
            "bytes": graph.stat().st_size,
        }
        model.chunks = []
        model.generate(corpus[0]["text"][lang], voice=voices[0], language=lang)
        for prompt in corpus:
            text = prompt["text"][lang]
            text_hash = sha256(text.encode("utf-8"))
            for voice in voices:
                model.chunks = []
                start = perf_counter()
                audio = model.generate(text, voice=voice, language=lang)
                seconds = perf_counter() - start
                file = f"audio/kitten-{lang}-{voice.lower()}-{prompt['id']}.mp3"
                encode(audio, SITE / file)
                identity = {
                    "prompt": prompt["id"],
                    "lang": lang,
                    "voice": voice,
                    "textHash": text_hash,
                }
                recordings.append(
                    {
                        "engine": "kitten",
                        **identity,
                        "file": file,
                        "duration": len(audio) / RATE,
                        "seconds": round(seconds, 6),
                        "sha256": sha256((SITE / file).read_bytes()),
                    }
                )
                records.append(
                    {
                        **identity,
                        "chunks": [
                            {
                                "ids": tokens,
                                "style": style.reshape(-1).tolist(),
                                "speed": speed,
                            }
                            for tokens, style, speed in model.chunks
                        ],
                    }
                )
                print(file, flush=True)
    write_json(
        SITE / "data/kitten-inputs.json",
        {
            "model": MODEL,
            "revision": REVISION,
            "rate": RATE,
            "models": models,
            "records": records,
        },
        compact=True,
    )
    write_json(SITE / "data/kitten.json", recordings)


if __name__ == "__main__":
    main()
