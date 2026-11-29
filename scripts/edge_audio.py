"""Shared first-take storage, delivery format, and CPU measurement routines."""

import gc
import hashlib
import json
import math
import os
import resource
import subprocess
import sys
from pathlib import Path
from time import perf_counter

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SITE = Path(os.getenv("TTS_BENCH_SITE", ROOT / "site")).expanduser()
DATA = Path(os.getenv("TTS_BENCH_DATA", "~/data/text-to-speech-bench")).expanduser()
HUB = DATA / "models/hf/hub"
SCRATCH = DATA / "tasks/edge-trials"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_json(path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def write_json(path, value, *, compact=False):
    data = json.dumps(
        value,
        ensure_ascii=False,
        allow_nan=False,
        indent=None if compact else 2,
        separators=(",", ":") if compact else None,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(data + "\n", encoding="utf-8")
    temp.replace(path)


def encode(waveform, output, sample_rate=24_000):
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
        str(sample_rate),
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
            "24000",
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


def key(record):
    return record["prompt"], record["lang"], record["voice"]


def existing_samples(engine):
    samples = read_json(SITE / "data" / f"{engine}.json", [])
    if len(samples) != len({key(sample) for sample in samples}):
        raise ValueError(f"Duplicate sample key in {engine}")
    for sample in samples:
        if sha256((SITE / sample["file"]).read_bytes()) != sample["sha256"]:
            raise ValueError(f"Changed first take: {sample['file']}")
    return samples


def publish_sample(engine, prompt, lang, voice, audio, rate, seconds, first_chunk=None):
    filename = f"audio/{engine}-{lang}-{voice.lower()}-{prompt['id']}.mp3"
    path = SITE / filename
    staging = path.with_suffix(".tmp.mp3")
    encode(audio, staging, rate)
    staging.replace(path)
    record = {
        "engine": engine,
        "prompt": prompt["id"],
        "lang": lang,
        "voice": voice,
        "textHash": sha256(prompt["text"][lang].encode()),
        "file": filename,
        "duration": len(audio) / rate,
        "seconds": round(seconds, 6),
        "sha256": sha256(path.read_bytes()),
    }
    if first_chunk is not None:
        record["firstChunkSeconds"] = round(first_chunk, 6)
    print(filename, flush=True)
    return record


def finish_metrics(engine, assets, loads, new_count):
    unique_files = {Path(f).resolve() for f in assets}
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    report = {
        "engine": engine,
        "newTakes": new_count,
        "assetBytes": sum(f.stat().st_size for f in unique_files),
        "peakRssBytes": rss if sys.platform == "darwin" else 1024 * rss,
        "loadSecondsByLocale": loads,
    }
    write_json(SCRATCH / f"{engine}-metrics.json", report)
    print(json.dumps(report))


def run_one_voice(engine, voices, assets, load):
    """Load one language at a time. A renderer returns PCM, sample rate and optional first chunk time."""
    prompts = read_json(SITE / "data/corpus.json")
    records = existing_samples(engine)
    existing = {key(r): r for r in records}
    loads = {}
    count = 0
    for lang, voice in voices.items():
        pending = []
        for prompt in prompts:
            prior = existing.get((prompt["id"], lang, voice))
            if prior and prior["textHash"] != sha256(prompt["text"][lang].encode()):
                raise ValueError(f"Text differs from first take: {prior['file']}")
            if not prior:
                pending.append(prompt)
        if not pending:
            continue
        t0 = perf_counter()
        synth = load(lang, voice)
        loads[lang] = round(perf_counter() - t0, 6)
        synth(prompts[0]["text"][lang])
        for prompt in pending:
            t0 = perf_counter()
            audio, rate, onset = synth(prompt["text"][lang])
            seconds = perf_counter() - t0
            records.append(
                publish_sample(engine, prompt, lang, voice, audio, rate, seconds, onset)
            )
            write_json(SITE / "data" / f"{engine}.json", records)
            count += 1
        del synth
        gc.collect()
    if count:
        finish_metrics(engine, assets, loads, count)
