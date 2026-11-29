# /// script
# requires-python = ">=3.13,<3.14"
# dependencies = ["mlx-audio==0.6.5", "mlx==0.32.4", "transformers==5.22.2", "numpy==2.5.4", "scipy==1.18.1", "huggingface-hub==2.4.0"]
# ///
"""Transcribe first takes with local Whisper and flag lexical differences.

Run on Apple Silicon with ffmpeg and uv run --script scripts/transcribe.py.
Verified prior transcripts are reused when the model revision and audio match. Decode the same
delivered MP3s that listeners can play. Never provide the expected text to ASR.
"""

import hashlib
import json
import os
import re
import subprocess
import unicodedata
from pathlib import Path

import mlx.core as mx
import numpy as np
from huggingface_hub import snapshot_download
from mlx_audio.stt.utils import load_model

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
MODEL = "mlx-community/whisper-large-v3-turbo-asr-fp16"
REVISION = "624c19c9af5603fa73b83bce14d4aeea96156d18"


def words(text):
    return re.findall(r"[^\W_]+", unicodedata.normalize("NFC", text).casefold())


def edit_distance(reference, transcript):
    previous = list(range(len(transcript) + 1))
    for i, expected in enumerate(reference, start=1):
        current = [i]
        for j, actual in enumerate(transcript, start=1):
            current.append(
                min(
                    previous[j] + 1,
                    current[-1] + 1,
                    previous[j - 1] + (expected != actual),
                )
            )
        previous = current
    return previous[-1]


def main():
    data_root = Path(
        os.getenv("TTS_BENCH_DATA", "~/data/text-to-speech-bench")
    ).expanduser()
    cache = os.getenv("HF_HUB_CACHE", str(data_root / "models"))
    model = load_model(snapshot_download(MODEL, revision=REVISION, cache_dir=cache))
    prompts = {
        p["id"]: p["text"] for p in json.loads((SITE / "data/corpus.json").read_text())
    }
    report_path = SITE / "data/asr.json"
    previous = json.loads(report_path.read_text()) if report_path.exists() else {}
    current_revision = (
        previous.get("model") == MODEL and previous.get("revision") == REVISION
    )
    fields = ("engine", "lang", "voice", "prompt")
    known = {
        (r["audioSha256"], *(r[k] for k in fields)): r
        for r in previous.get("records", [])
        if current_revision
    }
    records = []
    for manifest in sorted((SITE / "data").glob("*.json")):
        rows = json.loads(manifest.read_text())
        if (
            not isinstance(rows, list)
            or not rows
            or not all(
                isinstance(r, dict) and "file" in r and "engine" in r for r in rows
            )
        ):
            continue
        for sample in rows:
            engine = sample["engine"]
            path = SITE / sample["file"]
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            expected = prompts[sample["prompt"]][sample["lang"]]
            if (
                digest != sample["sha256"]
                or hashlib.sha256(expected.encode()).hexdigest() != sample["textHash"]
            ):
                raise ValueError(f"Stale text or audio for {path.name}")
            previous_row = known.get((digest, *(sample[k] for k in fields)))
            if previous_row:
                records.append(previous_row)
                continue
            pcm = subprocess.check_output(
                [
                    "ffmpeg",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-i",
                    str(path),
                    "-f",
                    "f32le",
                    "-ac",
                    "1",
                    "-ar",
                    "16000",
                    "pipe:1",
                ]
            )
            result = model.generate(
                mx.array(np.frombuffer(pcm, dtype="<f4")),
                language=sample["lang"],
                temperature=0.0,
                condition_on_previous_text=False,
            )
            heard = result.text.strip()
            reference = words(expected)
            records.append(
                {
                    "engine": engine,
                    "prompt": sample["prompt"],
                    "lang": sample["lang"],
                    "voice": sample["voice"],
                    "audioSha256": digest,
                    "transcript": heard,
                    "wordEdits": edit_distance(reference, words(heard)),
                    "referenceWords": len(reference),
                }
            )
            print(len(records), path.name, heard, flush=True)
    report = {"model": MODEL, "revision": REVISION, "records": records}
    temporary = report_path.with_suffix(".tmp")
    temporary.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    temporary.replace(report_path)


if __name__ == "__main__":
    main()
