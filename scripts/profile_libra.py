# /// script
# requires-python = ">=3.12,<3.14"
# dependencies = ["libra-tts @ https://github.com/ekambrar100/Libra-TTS/archive/2642632179db91866041ba1a90d0988705217a09.zip","safetensors","torch==2.10.0; sys_platform=='linux'"]
# ///
"""Time seven English scripts on CUDA or MLX. Writes a JSON profile to stdout."""

import json
import os
import platform
import resource
import sys
from pathlib import Path
from time import perf_counter

from huggingface_hub import snapshot_download
from libra_tts import LibraTTS

ROOT = Path(__file__).resolve().parents[1]
data = Path(os.getenv("TTS_BENCH_DATA", "~/data/text-to-speech-bench")).expanduser()
revision = "a29b9e64155bffd08966f180502ca412cb358c92"
folder = snapshot_download(
    "Ekam/Libra-TTS",
    revision=revision,
    allow_patterns=["*.safetensors", "*.json", "frontend/*"],
    cache_dir=data / "models/hf/hub",
)
if sys.platform == "darwin":
    import mlx.core as mx

    backend = "mlx"
    device = mx.device_info()["device_name"]

    def peak():
        return mx.get_peak_memory()
else:
    import torch

    backend = "cuda"
    device = torch.cuda.get_device_name()

    def peak():
        return torch.cuda.max_memory_allocated()


model = LibraTTS(model=folder, backend=backend, compile=False)
corpus = json.loads((ROOT / "site/data/corpus.json").read_text())
model.synthesize(corpus[0]["text"]["en"], voice="nina", lang="en", seed=17)
records = []
for prompt in corpus:
    start = perf_counter()
    pcm = model.synthesize(prompt["text"]["en"], voice="nina", lang="en", seed=17)
    records.append(
        {
            "prompt": prompt["id"],
            "seconds": round(perf_counter() - start, 5),
            "duration": len(pcm) / 24000,
        }
    )
print(
    json.dumps(
        {
            "revision": revision,
            "backend": backend,
            "runtime": platform.system(),
            "device": device,
            "peakDeviceAllocatedBytes": peak(),
            "peakProcessRssBytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            * (1 if sys.platform == "darwin" else 1024),
            "voice": "Nina",
            "lang": "en",
            "warmup": "radius",
            "records": records,
        },
        indent=2,
    )
)
