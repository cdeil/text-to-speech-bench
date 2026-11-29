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

import argparse
from pathlib import Path
from time import perf_counter

from edge_audio import (
    HUB,
    SITE,
    existing_samples,
    finish_metrics,
    key,
    publish_sample,
    read_json,
    sha256,
    write_json,
)
from huggingface_hub import snapshot_download
from kittenml.kittentts2_tiny.model import KittenTTS2Tiny

REVISIONS = {
    "nano": "0843ae614780b04e4260c91b601e374c4b81250d",
    "pico": "a5632deac7d92f6178db814d933eba746a97f2dc",
    "mini": "8e89ae2a718ee4bb893c67d67657e520e6112faf",
}
PRESETS = {
    "nano": {"en": ("Max",), "de": ("Anna",), "fr": ("Juliette",), "es": ("Pablo",)},
    "pico": {
        "en": ("Edith", "Otis"),
        "de": ("Anna", "Paul"),
        "fr": ("Amelie", "Theo"),
        "es": ("Sofia", "Pablo"),
    },
    "mini": {"en": ("Grace",), "de": ("Felix",), "fr": ("Camille",), "es": ("Carmen",)},
}


class BenchKitten(KittenTTS2Tiny):
    """Capture the stock frontend's inputs for the Pico browser comparison."""

    def _run(self, lang, tokens, style, speed):
        self.chunks.append((tokens, style, speed))
        return super()._run(lang, tokens, style, speed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--family", choices=PRESETS, default="pico")
    family = parser.parse_args().family
    engine = "kitten" if family == "pico" else f"kitten-{family}"
    repo = f"KittenML/kitten-tts-2-{family}"
    revision = REVISIONS[family]
    voices = PRESETS[family]
    prompts = read_json(SITE / "data/corpus.json")
    files = [
        "config.json",
        "vocab.json",
        "g2p/*",
        *(f"voices_{lang}.npz" for lang in voices),
    ]
    if family != "mini":
        files.extend(f"kitten_tts_2_{family}_{lang}.onnx" for lang in voices)
    else:
        files.append("kitten_tts_2_mini.onnx")
    model_dir = Path(
        snapshot_download(repo, revision=revision, allow_patterns=files, cache_dir=HUB)
    )
    assets = [p for pattern in files for p in model_dir.glob(pattern) if p.is_file()]
    assets.extend(p for p in (model_dir / "g2p").rglob("*") if p.is_file())
    model = BenchKitten(str(model_dir), backend="cpu", threads=2)
    records = existing_samples(engine)
    old = {key(r): r for r in records}
    inputs_path = SITE / "data/kitten-inputs.json"
    inputs = (
        read_json(inputs_path, {"records": []})["records"] if family == "pico" else []
    )
    input_keys = {key(r): r["textHash"] for r in inputs}
    models, loads, count = {}, {}, 0
    for lang, presets in voices.items():
        graph = model_dir / model.config["languages"][lang]["model_file"]
        models[lang] = {
            "url": f"https://huggingface.co/{repo}/resolve/{revision}/{graph.name}",
            "sha256": sha256(graph.read_bytes()),
            "bytes": graph.stat().st_size,
        }
        for prompt in prompts:
            text = prompt["text"][lang]
            text_hash = sha256(text.encode())
            for voice in presets:
                k = (prompt["id"], lang, voice)
                prior = old.get(k)
                if prior:
                    if prior["textHash"] != text_hash:
                        raise ValueError(
                            f"Text differs from first take: {prior['file']}"
                        )
                    if family != "pico" or input_keys.get(k) == text_hash:
                        continue
                if lang not in loads:
                    start = perf_counter()
                    model.chunks = []
                    model.generate(
                        prompts[0]["text"][lang], voice=presets[0], language=lang
                    )
                    loads[lang] = round(perf_counter() - start, 6)
                model.chunks = []
                start = perf_counter()
                waveform = model.generate(text, voice=voice, language=lang)
                seconds = perf_counter() - start
                if family == "pico":
                    inputs = [r for r in inputs if key(r) != k]
                    inputs.append(
                        {
                            "prompt": k[0],
                            "lang": lang,
                            "voice": voice,
                            "textHash": text_hash,
                            "chunks": [
                                {
                                    "ids": ids,
                                    "style": style.reshape(-1).tolist(),
                                    "speed": speed,
                                }
                                for ids, style, speed in model.chunks
                            ],
                        }
                    )
                if not prior:
                    records.append(
                        publish_sample(
                            engine, prompt, lang, voice, waveform, 24000, seconds
                        )
                    )
                    write_json(SITE / "data" / f"{engine}.json", records)
                    count += 1
    if family == "pico":
        write_json(
            inputs_path,
            {
                "model": repo,
                "revision": revision,
                "rate": 24000,
                "models": models,
                "records": inputs,
            },
            compact=True,
        )
    if count:
        finish_metrics(engine, assets, loads, count)


if __name__ == "__main__":
    main()
