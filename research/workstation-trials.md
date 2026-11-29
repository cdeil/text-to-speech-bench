# Workstation listening trials

Five configurations each read all seven original prompts in English, German, French and Spanish. The 140 downloadable recordings use the text exactly as displayed. Each corpus cell gets one take, with seed 37. The site receives mono 24 kHz, 48 kbit/s MP3 after FFmpeg loudness processing. The measurement clock starts at the raw text call and stops when the full PCM waveform is available. Encoding and model transfer have separate costs. These are single-run measurements during a shared workstation session, with other applications and inference workloads active. Use them to reproduce a trial or find a large difference. Re-run in isolation for a hardware speed ranking.

## Measured performance

The November 29, 2026 Mac trials ran on an M5 Pro with 24 GiB unified memory. The separate Linux machine had an RTX 4060 Ti with 16 GiB dedicated video memory. RTF divides total synthesis time by total native audio duration. Values below 1 mean synthesis beat playback. Figures use decimal GB. Device memory is the MLX allocator peak on the Mac and process GPU memory sampled by NVIDIA every 100 ms on Linux.

| Model | Speech / synthesis (s) | RTF | Initialize (s) | Local model assets (GB) | Peak process RSS (GB) | Peak device (GB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Scylla's Band · LiteRT CPU](trials/scylla.json) | 131.63 / 20.42 | 0.155 | 0.41 | 0.493 | 1.239 | CPU |
| [ZONOS3-Mini · MLX](trials/zonos.json) | 159.67 / 34.26 | 0.215 | 4.69 | 1.115 | 2.628 | 2.226 |
| [Chatterbox Multilingual v3 · MLX](trials/chatterbox.json) | 149.72 / 85.70 | 0.572 | 6.83 | 3.245 | 3.121 | 5.353 |
| [VoxCPM2 · MLX](trials/voxcpm.json) | 164.64 / 363.68 | 2.209 | 26.15 | 2.301 | 0.758 | 6.647 |
| [Magpie v2607 · CUDA](trials/magpie.json) | 184.55 / 8.06 | 0.044 | 1.27 | 0.812 | 1.494 | 1.447 |

On the RTX 4060 Ti, Magpie produced its **first PCM chunk in 18.9 ms** at the median across all 28 requests to the loaded model. The first request for each language took 414 ms for English, 496 ms for German, 39 ms for French and 374 ms for Spanish. Subsequent callbacks happen before the end of the clip. Hardware audio startup and browser playback add their own latency. Compare the per-clip timings for short game cues separately from long tutor explanations. [Original Magpie measurements](../site/data/magpie.json)

## Models, voices and public evidence

| Model and runtime | Voice input and coverage | Code, parameters and data |
| --- | --- | --- |
| **VoxCPM2** · 2B, 4-bit MLX conversion, FP VAE/DiT | Linden is an original, text-designed middle-aged tutor. The renderer makes one new synthetic anchor in each language, then conditions the whole language on that anchor. No real speaker recording enters this path. | Apache-2.0 code and weights. The authors report over two million hours of training speech. The sources here provide no equivalent downloadable copy of that entire training corpus. [Upstream](https://github.com/OpenBMB/VoxCPM) · [Original card](https://huggingface.co/openbmb/VoxCPM2) · [Pinned MLX export](https://huggingface.co/mlx-community/VoxCPM2-4bit/tree/dc9e5c187858da5f4a13dc4c247e297339216381) |
| **Chatterbox Multilingual v3** · MLX export, PerTh | A second model reads the same scripts with the same synthetic Linden anchors. The text language is supplied explicitly. The runner applies Resemble's PerTh audio watermark before encoding. | MIT code and checkpoint, plus the MIT PerTh watermarker. The auxiliary tokenizer conversion credits CosyVoice2, whose checkpoint has Apache-2.0 terms. Resemble reports 500,000 hours of cleaned training speech. The cited material documents the model and inference code without providing that complete corpus or per-speaker releases. [Original card](https://huggingface.co/ResembleAI/chatterbox) · [Pinned conversion](https://huggingface.co/mlx-community/chatterbox-multilingual-v3/tree/03565773edd72e949572557597af8063bb49a18a) · [Tokenizer](https://huggingface.co/mlx-community/S3TokenizerV2) · [Tokenizer upstream](https://huggingface.co/FunAudioLLM/CosyVoice2-0.5B) · [Watermarker](https://github.com/resemble-ai/Perth) |
| **ZONOS3-Mini** · native MLX, quantized backbone and keep2 decoder | Unconditioned generation uses the fixed seed and per-language normalizer. Speaker identity is free to vary with the text. The trial uses no preset voice sample or personal voice reference. | Apache-2.0 weights and MIT runtime. Zyphra also released training code. The paper describes 6.1 million hours of public and private pre-training corpora. The full corpus and its individual speaker releases are unavailable from that publication. [Pinned model](https://huggingface.co/Zyphra/ZONOS3-Mini/tree/2921b8821772b0bd10a04456863d21abf9d2f283) · [Pinned runtime](https://github.com/Zyphra/ZONOS3-Mini/tree/a50e14117d99181ba7f28047b451ba03ba1a09a9) · [Technical report, §4](https://arxiv.org/html/2611.16525) |
| **Scylla's Band v4** · LiteRT INT8, Python CPU | The model contains Ink's fixed conditioning for British English, German, French and Spanish. This trial uses its default pace, intensity and pitch on every line. | Apache-2.0 weights and runtime with third-party component notices. The producer explicitly says training audio is not distributed. Ink is a provider-supplied managed voice. Individual speaker consent records were not available in the model card. [Pinned card](https://huggingface.co/spybyscript/scyllasband/blob/b0fe862261f24923fe94eb5527e5e4f64285c93a/README.md) · [Runtime and bundled components](https://github.com/lowkeytea/scyllasband/tree/0541ca64424cf8e30d6b539d440ef3675a262a28) |
| **Magpie Multilingual v2607** · official F16 Magpie, F16 NanoCodec, native CUDA | Aria is one of four NVIDIA proprietary stock voices. All four locales use the same preset, regular text normalization and seed. NVIDIA also supplies a fifth voice sourced from LibriVox. The model card describes speaker provenance at catalogue level. It does not supply individual consent records. | Apache-2.0 native runtime, NVIDIA Open Model License for the model. NVIDIA allows commercial use, claims no ownership of outputs, requires its Trustworthy AI terms for use, and requires the license and attribution notice when redistributing models. The training data section includes public datasets and proprietary Riva recordings. [Versioned runtime](https://github.com/NVIDIA/NeMo-Speech.cpp/tree/v0.3.0) · [Magpie model card](https://huggingface.co/nvidia/magpie_tts_multilingual_357m) · [NanoCodec](https://huggingface.co/nvidia/nemo-nano-codec-22khz-1.89kbps-21.5fps) · [Weight and output terms](https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/) |

These licenses describe the stated upstream artifacts. The downloadable files are the bench's original text rendered locally. No third-party demo clip, privately recorded voice, or trained checkpoint is copied into the public artifact. A corpus containing synthetic voices is still distinct from openly released training data.

## Reproduce on Apple Silicon

The renderer needs FFmpeg with libmp3lame and the repository's corpus. The first invocation downloads pinned model artifacts. By default it stores them under `~/data/text-to-speech-bench/models/workstations`. Set `TTS_BENCH_DATA` to choose another scratch root. Work from the repository root and run one model at a time. Complete the VoxCPM2 trial before Chatterbox so its four synthetic anchors are available.

```sh
data="${TTS_BENCH_DATA:-$HOME/data/text-to-speech-bench}"
work="$data/tasks/workstations"
mkdir -p "$work"

uv venv --python 3.13 "$work/mlx-venv"
uv pip install --python "$work/mlx-venv/bin/python" \
  mlx-audio==0.6.5 mlx==0.32.4 transformers==5.22.2 numpy==2.5.4 \
  scipy==1.18.1 huggingface-hub==2.4.0 torch==2.9.1 torchaudio==2.9.1 \
  resemble-perth==1.0.1 librosa==1.0.1 setuptools==80.9.0 omegaconf==2.4.0 einops==0.8.2
"$work/mlx-venv/bin/python" scripts/render_workstation.py voxcpm
"$work/mlx-venv/bin/python" scripts/render_workstation.py chatterbox

git clone https://github.com/Zyphra/ZONOS3-Mini.git "$work/zonos"
git -C "$work/zonos" switch --detach a50e14117d99181ba7f28047b451ba03ba1a09a9
git -C "$work/zonos" submodule update --init third_party/fusealign-multilingual
UV_PROJECT_ENVIRONMENT="$work/zonos-venv" uv sync --project "$work/zonos" --locked --package zonos3-mlx
"$work/zonos-venv/bin/python" scripts/render_workstation.py zonos

uv venv --python 3.12 "$work/scylla-venv"
uv pip install --python "$work/scylla-venv/bin/python" \
  'scyllasband @ git+https://github.com/lowkeytea/scyllasband.git@0541ca64424cf8e30d6b539d440ef3675a262a28' \
  ai-edge-litert==2.2.0
"$work/scylla-venv/bin/python" scripts/render_workstation.py scylla
```

The per-engine JSON under `research/trials/` records selected model file bytes, initialization time, duration-weighted RTF, process peak RSS, and, on MLX paths, the MLX allocator peak. RSS and MLX peaks are different measurements from shared-memory hardware and should not be added. Initialization for VoxCPM2 includes designing its four anchors. Chatterbox initialization includes preparing conditioning features. Model-file bytes exclude the Python environment, caches, generated anchors and the MP3s. Chatterbox also needs a 37.43 MB watermark checkpoint shipped with its Python package, included in its asset total. The four Mac runs returned complete clips. Their streaming time to first audio is unmeasured.

## Reproduce Magpie on Linux with CUDA

This path uses the v0.3.0 Linux x86-64 CUDA SDK from NVIDIA. The SDK checks each model asset against its release-pinned hash. The tiny C adapter keeps the model in process and forwards the original PCM callback, so the first audio can be timed directly. The Python renderer additionally needs a C compiler, FFmpeg, `uv` and `nvidia-smi`. Run from the project root on the CUDA host.

```sh
data="${TTS_BENCH_DATA:-$HOME/data/text-to-speech-bench}"
work="$data/tasks/magpie"
cache="$data/models/magpie"
mkdir -p "$work" "$cache"
base=https://github.com/NVIDIA/NeMo-Speech.cpp/releases/download/v0.3.0
pkg=nemo-speech-0.3.0-linux-x86_64-cuda.tar.gz
curl -fL "$base/$pkg" -o "$work/$pkg"
(cd "$work" && echo "eca00a1f67d3ca200ddba11dd71c4f3d67e044cc0939d17d073978e40b995917  $pkg" | sha256sum -c - && tar -xf "$pkg")
export MAGPIE_SDK="$work/nemo-speech-0.3.0-linux-x86_64-cuda"
XDG_CACHE_HOME="$cache" "$MAGPIE_SDK/bin/nemo-speech" pull magpie
curl -fL "$base/tn_configs.tar.bz2" -o "$cache/tn_configs.tar.bz2"
(cd "$cache" && echo "2ca242c6d29f551eba3663d7e508c0d9dad10440e287628234154c6d1a72c7bc  tn_configs.tar.bz2" | sha256sum -c - && tar -xf tn_configs.tar.bz2)
uv run --no-project --python 3.12 --with numpy==2.4.4 scripts/render_magpie.py
```

The first setup attempt synthesized the English vocabulary word and stopped before writing it when the SDK's bundled C++ library conflicted with the system FFmpeg process. The completed trial used the SDK's embedded runtime paths and the same seed. All 28 encoded outputs come from this single continuous run. The 812 MB asset count includes the full published normalization directory. The compressed SDK itself takes a separate 704 MB download.
