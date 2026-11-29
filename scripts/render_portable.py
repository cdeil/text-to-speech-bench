# /// script
# requires-python = ">=3.12,<3.14"
# dependencies = ["libra-tts @ https://github.com/ekambrar100/Libra-TTS/archive/2642632179db91866041ba1a90d0988705217a09.zip","ptts==0.8.0","huggingface-hub==2.4.0","numpy==2.5.4"]
# ///
"""Compare the released Libra and Phonon checkpoints on a Mac. Run once per engine."""

import argparse
import hashlib
import json
import os
import resource
import subprocess
from pathlib import Path
from time import perf_counter

import numpy as np
from huggingface_hub import snapshot_download

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.getenv("TTS_BENCH_DATA", "~/data/text-to-speech-bench")).expanduser()
MODELS = {
    "libra": (
        "Ekam/Libra-TTS",
        "a29b9e64155bffd08966f180502ca412cb358c92",
        ["*.safetensors", "*.json", "frontend/*"],
    ),
    "phonon": (
        "gradium/phonon-31m-en",
        "8f7a37c94a4c58b04c8287300c53f11d2e208eae",
        ["default-voice.safetensors", "*.json", "tokenizer.model", "model.q8.gguf"],
    ),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", choices=MODELS)
    engine = parser.parse_args().engine
    repo, revision, files = MODELS[engine]
    folder = Path(
        snapshot_download(
            repo,
            revision=revision,
            allow_patterns=files,
            cache_dir=DATA / "models/hf/hub",
        )
    )
    if engine == "libra":
        from libra_tts import LibraTTS

        model = LibraTTS(model=str(folder), backend="mlx")

        def read(text, lang):
            return model.synthesize(text, lang=lang, voice="nina", seed=17)

        languages = ["en", "de", "fr", "es"]
        voice = "Nina"
    else:
        import ptts

        model = ptts.TTS(str(folder), lang="en", quant="q8")

        def read(text, lang):
            return model.synth(text)

        languages = ["en"]
        voice = "Default"
    corpus = json.loads((ROOT / "site/data/corpus.json").read_text())
    records = []
    for lang in languages:
        read(corpus[0]["text"][lang], lang)
        for p in corpus:
            text = p["text"][lang]
            start = perf_counter()
            audio = np.asarray(read(text, lang), dtype="<f4").reshape(-1)
            seconds = perf_counter() - start
            if not audio.size or not np.isfinite(audio).all():
                raise ValueError("No finite audio")
            dest = (
                ROOT / "site/audio" / f"{engine}-{lang}-{voice.lower()}-{p['id']}.mp3"
            )
            subprocess.run(
                [
                    "ffmpeg",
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
                input=audio.tobytes(),
                check=True,
            )
            records.append(
                {
                    "engine": engine,
                    "prompt": p["id"],
                    "lang": lang,
                    "voice": voice,
                    "file": "audio/" + dest.name,
                    "textHash": hashlib.sha256(text.encode()).hexdigest(),
                    "duration": len(audio) / 24000,
                    "seconds": round(seconds, 5),
                    "sha256": hashlib.sha256(dest.read_bytes()).hexdigest(),
                }
            )
            print(dest.name, round(seconds, 3), flush=True)
    (ROOT / f"site/data/{engine}.json").write_text(json.dumps(records, indent=2) + "\n")
    print("Peak RSS bytes (macOS)", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    print(
        "Selected model files bytes",
        sum(f.stat().st_size for f in folder.rglob("*") if f.is_file()),
    )


if __name__ == "__main__":
    main()
