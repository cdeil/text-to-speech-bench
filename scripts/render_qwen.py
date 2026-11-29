# /// script
# requires-python = ">=3.13,<3.14"
# dependencies = ["mlx-audio==0.6.5", "mlx==0.32.4", "transformers==5.22.2", "numpy==2.5.4", "scipy==1.18.1", "huggingface-hub==2.4.0"]
# ///
"""Render original synthetic voices on Apple Silicon. See README for cache settings."""

import gc
import hashlib
import json
import os
import resource
import subprocess
import time
from pathlib import Path

import mlx.core as mx
import numpy as np
from huggingface_hub import snapshot_download
from mlx_audio.tts.utils import load_model

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(
    os.environ.get("TTS_BENCH_DATA", "~/data/text-to-speech-bench")
).expanduser()
HUB = os.environ.get("HF_HUB_CACHE", str(DATA / "models"))
DESIGN = (
    "mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-bf16",
    "7d3824abff87e49756bb0f83fb5411de75d160c4",
)
BASE = (
    "mlx-community/Qwen3-TTS-12Hz-1.7B-Base-bf16",
    "a6eb4f68e4b056f1215157bb696209bc82a6db48",
)
LANGS = {"en": "English", "de": "German", "fr": "French", "es": "Spanish"}
ANCHORS = {
    "en": "I keep a notebook on my desk. Every morning I open it and write down one question about the world.",
    "de": "Auf meinem Schreibtisch liegt ein Heft. Jeden Morgen schlage ich es auf und schreibe eine Frage über die Welt hinein.",
    "fr": "Je garde un carnet sur mon bureau. Chaque matin, je l’ouvre et je note une question sur le monde.",
    "es": "Guardo un cuaderno en mi escritorio. Cada mañana lo abro y escribo una pregunta sobre el mundo.",
}
ROLES = {
    "Mira": "A calm middle-aged female science teacher. Clear consonants and an unhurried, encouraging delivery.",
    "Jules": "An enthusiastic young adult male game guide. An energetic lift, crisp articulation and a playful smile.",
    "Robin": "A warm older male storyteller in his seventies. Relaxed pace, resonant tone and thoughtful phrasing.",
    "Pip": "A fictional school-age girl character. A bright, curious and youthful voice, clear and conversational.",
}
ACCENTS = {
    "en": "standard British English",
    "de": "standard German",
    "fr": "standard French from France",
    "es": "standard European Spanish",
}
RATE = 24000


def digest(data):
    return hashlib.sha256(data).hexdigest()


def snapshot(model):
    name, revision = model
    return snapshot_download(name, revision=revision, cache_dir=HUB)


def synth(model, seed, **kwargs):
    mx.random.seed(seed)
    parts = model.generate(**kwargs, split_pattern="", max_tokens=420)
    return np.concatenate(
        [np.asarray(part.audio, dtype=np.float32).reshape(-1) for part in parts]
    )


def main():
    corpus = json.loads((ROOT / "site/data/corpus.json").read_text())
    out = ROOT / "site/audio"
    out.mkdir(exist_ok=True)
    path = ROOT / "site/data/qwen.json"
    records = json.loads(path.read_text()) if path.exists() else []
    known = {(r["prompt"], r["lang"], r["voice"]): r for r in records}
    pending = set()
    for prompt in corpus:
        for lang, text in prompt["text"].items():
            for voice in ROLES:
                key = (prompt["id"], lang, voice)
                row = known.get(key)
                if (
                    row is None
                    or row["textHash"] != digest(text.encode())
                    or not (ROOT / "site" / row["file"]).exists()
                    or row["sha256"]
                    != digest((ROOT / "site" / row["file"]).read_bytes())
                ):
                    pending.add(key)
    if not pending:
        return
    records = [
        r for r in records if (r["prompt"], r["lang"], r["voice"]) not in pending
    ]
    refs = {}
    designer = load_model(snapshot(DESIGN))
    for lang, language in LANGS.items():
        for voice, direction in ROLES.items():
            print("design", lang, voice, flush=True)
            refs[lang, voice] = synth(
                designer,
                17,
                text=ANCHORS[lang],
                lang_code=language.lower(),
                instruct=f"{direction} A native speaker of {ACCENTS[lang]}.",
            )
    del designer
    gc.collect()
    mx.clear_cache()
    model = load_model(snapshot(BASE))
    for prompt in corpus:
        for lang, text in prompt["text"].items():
            for voice in ROLES:
                if (prompt["id"], lang, voice) not in pending:
                    continue
                start = time.perf_counter()
                samples = synth(
                    model,
                    31,
                    text=text,
                    ref_audio=mx.array(refs[lang, voice]),
                    lang_code=LANGS[lang].lower(),
                )
                elapsed = time.perf_counter() - start
                dest = out / f"qwen-{lang}-{voice.lower()}-{prompt['id']}.mp3"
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
                        "24000",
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
                        str(dest),
                    ],
                    input=samples.astype("<f4").tobytes(),
                    check=True,
                )
                records.append(
                    {
                        "engine": "qwen",
                        "prompt": prompt["id"],
                        "lang": lang,
                        "voice": voice,
                        "file": f"audio/{dest.name}",
                        "textHash": digest(text.encode()),
                        "duration": round(len(samples) / RATE, 4),
                        "seconds": round(elapsed, 4),
                        "sha256": digest(dest.read_bytes()),
                    }
                )
                print(dest.name, round(elapsed, 2), flush=True)
    path = ROOT / "site/data/qwen.json"
    path.write_text(json.dumps(records, indent=2) + "\n")
    print(
        "Process high-water RSS bytes (macOS)",
        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
    print("MLX peak allocated bytes", mx.get_peak_memory())


if __name__ == "__main__":
    main()
