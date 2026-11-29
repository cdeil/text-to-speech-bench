"""Render a whole original corpus with one local runtime. Environments in workstation-trials.md."""

import argparse
import contextlib
import datetime
import hashlib
import importlib.metadata
import json
import os
import platform
import resource
import statistics
import subprocess
import time
from pathlib import Path

import numpy as np
from huggingface_hub import snapshot_download

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
DATA = Path(
    os.environ.get("TTS_BENCH_DATA", "~/data/text-to-speech-bench")
).expanduser()
CACHE = DATA / "models/workstations"
ANCHORS = {
    "en": "I always keep a little notebook nearby. Every morning I write down a new question.",
    "de": "Ich habe immer ein kleines Heft dabei. Jeden Morgen schreibe ich eine neue Frage auf.",
    "fr": "Je garde toujours un petit carnet près de moi. Chaque matin, je note une nouvelle question.",
    "es": "Siempre tengo un pequeño cuaderno a mano. Cada mañana escribo una pregunta nueva.",
}
SPECS = {
    "voxcpm": (
        "mlx-community/VoxCPM2-4bit",
        "dc9e5c187858da5f4a13dc4c247e297339216381",
        ["*.json", "*.safetensors"],
    ),
    "chatterbox": (
        "mlx-community/chatterbox-multilingual-v3",
        "03565773edd72e949572557597af8063bb49a18a",
        ["*.json", "*.safetensors"],
    ),
    "s3": (
        "mlx-community/S3TokenizerV2",
        "e0c9886f0e1c35ae85b1f27277416fb19fc72bec",
        ["config.json", "model.safetensors"],
    ),
    "zonos": (
        "Zyphra/ZONOS3-Mini",
        "2921b8821772b0bd10a04456863d21abf9d2f283",
        ["gguf/backbone-ptq.gguf", "gguf/zac-keep2.gguf"],
    ),
    "scylla": (
        "spybyscript/scyllasband",
        "b0fe862261f24923fe94eb5527e5e4f64285c93a",
        ["litert/*"],
    ),
}
VOICES = {
    "voxcpm": "Linden",
    "chatterbox": "Linden",
    "zonos": "Unconditioned",
    "scylla": "Ink",
}
RUNTIMES = {
    "voxcpm": ("mlx-audio", "https://github.com/Blaizzy/mlx-audio"),
    "chatterbox": ("mlx-audio", "https://github.com/Blaizzy/mlx-audio"),
    "zonos": (
        "zonos3-mlx",
        "https://github.com/Zyphra/ZONOS3-Mini/tree/a50e14117d99181ba7f28047b451ba03ba1a09a9",
    ),
    "scylla": (
        "scyllasband",
        "https://github.com/lowkeytea/scyllasband/tree/0541ca64424cf8e30d6b539d440ef3675a262a28",
    ),
}


def snapshot(key):
    model, revision, patterns = SPECS[key]
    return Path(
        snapshot_download(
            model, revision=revision, allow_patterns=patterns, cache_dir=CACHE
        )
    )


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )
    tmp.replace(path)


def trial_context(key, records, snapshot_bytes):
    package, runtime_source = RUNTIMES[key]
    model, revision, _ = SPECS[key]
    data = {
        "runtime": f"{package} {importlib.metadata.version(package)}",
        "modelCard": f"https://huggingface.co/{model}/tree/{revision}",
        "runtimeSource": runtime_source,
        "voice": VOICES[key],
        "rtfMedianPerClip": round(
            statistics.median(row["seconds"] / row["duration"] for row in records), 4
        ),
        "firstChunkSeconds": None,
        "totalSelectedAssetBytes": snapshot_bytes,
    }
    if platform.system() == "Darwin":
        data["physicalMemoryBytes"] = int(
            subprocess.check_output(["sysctl", "-n", "hw.memsize"])
        )
    if key == "chatterbox":
        from perth.perth_net import PREPACKAGED_MODELS_DIR

        watermark_weights = (
            Path(PREPACKAGED_MODELS_DIR) / "implicit/perth_net_250000.pth.tar"
        )
        data["watermarkWeightBytes"] = watermark_weights.stat().st_size
        data["totalSelectedAssetBytes"] += data["watermarkWeightBytes"]
        tokenizer, revision, _ = SPECS["s3"]
        data["tokenizerSource"] = f"https://huggingface.co/{tokenizer}/tree/{revision}"
    return data


def mlx_speech(model, **args):
    import mlx.core as mx

    mx.random.seed(37)
    chunks = list(model.generate(**args))
    return np.concatenate(
        [np.asarray(c.audio, dtype="<f4").reshape(-1) for c in chunks]
    ), chunks[0].sample_rate


def encode(samples, rate, dest):
    if not len(samples) or not np.isfinite(samples).all() or not np.any(samples):
        raise ValueError("Silent, empty or invalid output")
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "f32le",
            "-ar",
            str(rate),
            "-ac",
            "1",
            "-i",
            "-",
            "-af",
            "loudnorm=I=-16:TP=-1.5:LRA=11",
            "-ar",
            "24000",
            "-ac",
            "1",
            "-b:a",
            "48k",
            "-map_metadata",
            "-1",
            str(dest),
        ],
        input=np.asarray(samples, dtype="<f4").tobytes(),
        check=True,
    )


@contextlib.contextmanager
def runtime(key, path):
    if key == "scylla":
        from scyllasband import ScyllasBandRuntime, SynthesisRequest

        model = ScyllasBandRuntime.from_bundle(str(path / "litert"))

        def generate(lang, text):
            request = SynthesisRequest(
                text=text,
                language="en_gb" if lang == "en" else lang,
                voice_id="ink",
                seed=37,
            )
            result = model.synthesize(request)
            return result.audio, result.sample_rate

        yield generate
        return
    if key == "zonos":
        from zonos3.generation import SAMPLE_RATE
        from zonos3.tokenizer.textnorm import load_normalizer
        from zonos3_mlx.engine import Engine
        from zonos3_mlx.scheduler import Scheduler

        model = Engine.load(
            str(path / "gguf/backbone-ptq.gguf"),
            zac=[str(path / "gguf/zac-keep2.gguf")],
            max_frames=420,
            normalizer=load_normalizer(),
        )
        scheduler = Scheduler(model, batch=2)
        scheduler.start(warmup=False)
        try:
            yield lambda lang, text: (
                scheduler.synthesize(
                    {
                        "text": text,
                        "language": {
                            "en": "en_gb",
                            "fr": "fr_fr",
                            "es": "es",
                            "de": "de",
                        }[lang],
                        "seed": 37,
                        "stream": False,
                    }
                ).pcm,
                SAMPLE_RATE,
            )
        finally:
            scheduler.stop()
        return

    import mlx.core as mx
    from mlx_audio.tts.utils import load_model

    refs = DATA / "models/workstation-anchors"
    refs.mkdir(parents=True, exist_ok=True)
    if key == "voxcpm":
        from scipy.io import wavfile

        model = load_model(str(path))
        for lang, text in ANCHORS.items():
            audio, rate = mlx_speech(
                model,
                text=text,
                instruct="A calm middle-aged teacher with a friendly, patient voice.",
                max_tokens=240,
            )
            wavfile.write(refs / f"linden-{lang}.wav", rate, audio.astype("float32"))
        yield lambda lang, text: mlx_speech(
            model, text=text, ref_audio=str(refs / f"linden-{lang}.wav"), max_tokens=240
        )
        return

    from unittest.mock import patch

    import perth

    s3 = snapshot("s3")

    # The converter loads one auxiliary tokenizer by mutable hub name inside its hook.
    # Bind that lookup to the same pinned, local snapshot on every run.
    def pinned_tokenizer(repo_id, **kwargs):
        if repo_id != SPECS["s3"][0]:
            raise ValueError(f"Unexpected model lookup {repo_id}")
        return str(s3)

    with patch("huggingface_hub.snapshot_download", pinned_tokenizer):
        model = load_model(str(path))
    marker = perth.PerthImplicitWatermarker()
    conditions = {}
    for lang in ANCHORS:
        args = [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(refs / f"linden-{lang}.wav"),
            "-f",
            "f32le",
            "-ar",
            "24000",
            "-ac",
            "1",
            "-",
        ]
        pcm = np.frombuffer(subprocess.check_output(args), dtype="<f4")
        conditions[lang] = model.prepare_conditionals(
            mx.array(pcm), 24000, exaggeration=0.5
        )

    def generate(lang, text):
        samples, rate = mlx_speech(
            model,
            text=text,
            conds=conditions[lang],
            lang_code=lang,
            exaggeration=0.5,
            max_tokens=600,
            verbose=False,
        )
        return marker.apply_watermark(samples, sample_rate=rate), rate

    yield generate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", choices=VOICES)
    args = parser.parse_args()
    key = args.engine
    path = snapshot(key)
    size = (
        sum(
            p.stat().st_size
            for pattern in SPECS[key][2]
            for p in path.glob(pattern)
            if p.is_file()
        )
        if key != "scylla"
        else sum(p.stat().st_size for p in (path / "litert").rglob("*") if p.is_file())
    )
    if key == "chatterbox":
        size += sum(p.stat().st_size for p in snapshot("s3").rglob("*") if p.is_file())
    start = time.perf_counter()
    records = []
    with runtime(key, path) as synthesize:
        load_seconds = time.perf_counter() - start
        for prompt in json.loads((SITE / "data/corpus.json").read_text()):
            for lang, text in prompt["text"].items():
                start = time.perf_counter()
                samples, rate = synthesize(lang, text)
                seconds = time.perf_counter() - start
                dest = (
                    SITE
                    / "audio"
                    / f"{key}-{lang}-{VOICES[key].lower()}-{prompt['id']}.mp3"
                )
                encode(samples, rate, dest)
                records.append(
                    {
                        "engine": key,
                        "prompt": prompt["id"],
                        "lang": lang,
                        "voice": VOICES[key],
                        "textHash": digest(text.encode()),
                        "file": f"audio/{dest.name}",
                        "duration": round(len(samples) / rate, 6),
                        "seconds": round(seconds, 6),
                        "sha256": digest(dest.read_bytes()),
                    }
                )
                write_json(SITE / f"data/{key}.json", records)
                print(f"{dest.name} {seconds:.2f} s", flush=True)
    elapsed = sum(row["seconds"] for row in records)
    duration = sum(row["duration"] for row in records)
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    evidence = {
        "engine": key,
        "date": datetime.datetime.now(datetime.UTC).date().isoformat(),
        "model": SPECS[key][0],
        "revision": SPECS[key][1],
        "runtimeSnapshotBytes": size,
        "clips": len(records),
        "initializationSeconds": round(load_seconds, 4),
        "synthesisSeconds": round(elapsed, 4),
        "audioSeconds": round(duration, 4),
        "rtfDurationWeighted": round(elapsed / duration, 4),
        "processPeakRssBytes": rss if platform.system() == "Darwin" else rss * 1024,
        "hardware": subprocess.check_output(
            ["sysctl", "-n", "machdep.cpu.brand_string"], text=True
        ).strip()
        if platform.system() == "Darwin"
        else platform.machine(),
        "os": platform.platform(),
        "clock": "Whole raw-text-to-PCM calls after initialization, one take per cell including first inference. Encoding excluded.",
        **trial_context(key, records, size),
    }
    if key != "scylla":
        import mlx.core as mx

        evidence["mlxPeakMemoryBytes"] = mx.get_peak_memory()
    write_json(ROOT / f"research/trials/{key}.json", evidence)


if __name__ == "__main__":
    main()
