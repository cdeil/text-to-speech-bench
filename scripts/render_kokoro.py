# /// script
# requires-python = "==3.12.*"
# dependencies = ["kokoro-onnx==0.6.1", "onnxruntime==1.32.0"]
# [tool.uv]
# exclude-newer = "2026-11-29T00:00:00Z"
# ///
"""Render the int8 Kokoro v1.0 graph with its complete upstream preset bundle."""

import subprocess

import onnxruntime as ort
from edge_audio import DATA, run_one_voice, sha256
from kokoro_onnx import Kokoro

RELEASE = (
    "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
)
FILES = {
    "kokoro-v1.0.int8.onnx": "6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb",
    "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
}
PRESETS = {"en": "af_heart", "fr": "ff_siwis", "es": "ef_dora"}
LOCALES = {"en": "en-us", "fr": "fr-fr", "es": "es"}


def main():
    folder = DATA / "models/kokoro-v1.0"
    folder.mkdir(parents=True, exist_ok=True)
    for name, digest in FILES.items():
        path = folder / name
        if not path.exists():
            temp = path.with_suffix(".download")
            subprocess.run(
                ["curl", "-fLsS", "--retry", "2", "-o", str(temp), f"{RELEASE}/{name}"],
                check=True,
            )
            if sha256(temp.read_bytes()) != digest:
                raise ValueError(f"Digest mismatch for {name}")
            temp.replace(path)
        if sha256(path.read_bytes()) != digest:
            raise ValueError(f"Digest mismatch for {name}")

    def load(lang, voice):
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        graph = folder / "kokoro-v1.0.int8.onnx"
        session = ort.InferenceSession(
            str(graph), options, providers=["CPUExecutionProvider"]
        )
        model = Kokoro.from_session(session, str(folder / "voices-v1.0.bin"))

        def synth(text):
            waveform, rate = model.create(
                text, voice=voice, speed=1.0, lang=LOCALES[lang], trim=True
            )
            return waveform, rate, None

        return synth

    run_one_voice("kokoro", PRESETS, [folder / name for name in FILES], load)


if __name__ == "__main__":
    main()
