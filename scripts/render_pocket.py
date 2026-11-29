# /// script
# requires-python = "==3.12.*"
# dependencies = ["pocket-tts==4.0.1", "torch==2.15.0"]
# [tool.uv]
# exclude-newer = "2026-11-29T00:00:00Z"
# ///
"""Render the public Pocket TTS preset releases on CPU with a CC0 donated voice."""

from pathlib import Path
from time import perf_counter

import pocket_tts
import torch
import yaml
from edge_audio import HUB, SCRATCH, run_one_voice
from huggingface_hub import snapshot_download
from pocket_tts import TTSModel

REPO = "kyutai/pocket-tts-without-voice-cloning"
REVISION = "a7056f505a4a8ca72d8b5fb1440071d6f1a35739"
LANGUAGES = {"en": "english", "de": "german", "fr": "french", "es": "spanish"}


def main():
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    assets = [
        f"languages/{lang}/{name}"
        for lang in LANGUAGES.values()
        for name in (
            "model.safetensors",
            "tokenizer.json",
            "embeddings/marius.safetensors",
        )
    ]
    root = Path(
        snapshot_download(REPO, revision=REVISION, allow_patterns=assets, cache_dir=HUB)
    )

    def load(lang, voice):
        language = LANGUAGES[lang]
        folder = root / "languages" / language
        upstream = Path(pocket_tts.__file__).parent / "config" / f"{language}.yaml"
        config = yaml.safe_load(upstream.read_text())
        config["weights_path"] = str(folder / "model.safetensors")
        config["weights_path_without_voice_cloning"] = None
        config["flow_lm"]["lookup_table"]["tokenizer_path"] = str(
            folder / "tokenizer.json"
        )
        SCRATCH.mkdir(parents=True, exist_ok=True)
        local = SCRATCH / f"pocket-{language}.yaml"
        local.write_text(yaml.safe_dump(config))
        model = TTSModel.load_model(config=local)
        model.has_voice_cloning = False
        state = model.get_state_for_audio_prompt(
            folder / "embeddings" / f"{voice}.safetensors"
        )

        def synth(text):
            start = perf_counter()
            torch.manual_seed(31)
            chunks = iter(model.generate_audio_stream(state, text, copy_state=True))
            head = next(chunks)
            onset = perf_counter() - start
            return (
                torch.cat([head, *chunks]).detach().numpy().reshape(-1),
                model.sample_rate,
                onset,
            )

        return synth

    run_one_voice(
        "pocket",
        dict.fromkeys(LANGUAGES, "marius"),
        [root / name for name in assets],
        load,
    )


if __name__ == "__main__":
    main()
