# /// script
# requires-python = "==3.12.*"
# dependencies = ["piper-tts==1.8.0", "onnxruntime==1.32.0", "huggingface-hub==2.5.0"]
# [tool.uv]
# exclude-newer = "2026-11-29T00:00:00Z"
# ///
"""Render the four pinned medium Piper voices with their stock eSpeak frontends."""

from pathlib import Path
from time import perf_counter

import numpy as np
import onnxruntime as ort
from edge_audio import DATA, HUB, read_json, run_one_voice
from huggingface_hub import snapshot_download
from piper import PiperVoice
from piper.config import PiperConfig

REPO = "rhasspy/piper-voices"
REVISION = "7d1912925c997866f80a3948d2122926c87a6058"
PRESETS = {
    "en": ("en_US", "ljspeech", "LJSpeech"),
    "de": ("de_DE", "thorsten", "Thorsten"),
    "fr": ("fr_FR", "mls", "MLS-1840"),
    "es": ("es_ES", "davefx", "Davefx"),
}


def main():
    graphs = {
        lang: f"{lang}/{locale}/{name}/medium/{locale}-{name}-medium.onnx"
        for lang, (locale, name, _) in PRESETS.items()
    }
    files = [graph + suffix for graph in graphs.values() for suffix in ("", ".json")]
    root = Path(
        snapshot_download(REPO, revision=REVISION, allow_patterns=files, cache_dir=HUB)
    )

    def load(lang, _voice):
        path = root / graphs[lang]
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        session = ort.InferenceSession(
            str(path), options, providers=["CPUExecutionProvider"]
        )
        config = PiperConfig.from_dict(read_json(path.with_suffix(".onnx.json")))
        model = PiperVoice(session, config, download_dir=DATA / "models/piper")

        def synth(text):
            start = perf_counter()
            chunks = iter(model.synthesize(text))
            head = next(chunks)
            onset = perf_counter() - start
            return (
                np.concatenate([c.audio_float_array for c in (head, *chunks)]),
                head.sample_rate,
                onset,
            )

        return synth

    run_one_voice(
        "piper",
        {lang: preset[2] for lang, preset in PRESETS.items()},
        [root / f for f in files],
        load,
    )


if __name__ == "__main__":
    main()
