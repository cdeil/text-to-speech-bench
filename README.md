# Text-to-speech bench

Choose a local text-to-speech engine for a lesson, a game or an app. The static listening bench prioritizes **English and German** and includes **French and Spanish**. The gallery contains 476 first takes across 14 local engine configurations. Compare two recorded voices blind, run Kitten Pico on your device, or audition the voices installed on your system.

[Open the text-to-speech bench](https://christophdeil.com/text-to-speech-bench/).

For the other half of a spoken lesson, the **Speech-to-text bench** compares how recognizers transcribe learners’ answers and game commands. [Compare the transcripts](https://christophdeil.com/speech-to-text-bench/) · [Browse the companion repository](https://github.com/cdeil/speech-to-text-bench)

## Start here

| If your app needs… | Start with… |
| --- | --- |
| The same approved narration on every device | Prerecord **Qwen3-TTS**. Four synthetic voices cover a calm tutor, an enthusiastic guide, an older storyteller and a fictional pupil. |
| Live, consistent voices in a web app and mobile apps | Audition **KittenTTS Pico**, including its one-thread WASM demo. The identical graph ran in desktop browsers, iPhone and iPad Safari and WKWebView, and Android Chrome and WebView. The demo uses prepared inputs for the benchmark scripts. |
| Arbitrary text with a published browser, Swift and Kotlin integration | Try the [Pocket TTS free-text demo](site/pocket-live.html) using **MediaPipe**. The same bundle spoke new text in all four languages on desktop Chrome and WebKit, native Swift on the iPhone simulator, and native Kotlin on the Android emulator. The iPhone web view rejected the SDK’s WASM and the Android web view ran into memory limits. |
| The smallest app download | Enumerate installed system voices. Our iOS simulator had local voices in all four languages. Our Android emulator had only English installed. |

The [research synthesis](research/landscape.md) takes about ten minutes. It links the three completed research reports' findings to deployment choices, model rights and first-hand trials. [Mobile device trials](research/native-trials.md) · [CPU trials and voice attribution](research/edge-trials.md) · [Workstation trials](research/workstation-trials.md)

## Listen and compare

The seven [parallel scripts](site/data/corpus.json) begin with a single word. Education adds a shadow lesson, a time and distance, a linear equation and acceleration in m/s². Game tests feedback and a lookout's change of tone. Each model receives the original notation. Keep the first take and listen in the language your app will ship.

The site plots word error rate, exact transcripts, recovery of the equation, synthesis speed, peak resident memory and selected model bytes. Choose a language or highlight a model across axes. Click a quality-matrix cell to hear its sample. The gallery exposes the individual Whisper transcripts and lets you hide the identity of a recording. [Scoring and limitations](research/listening-audit.md) · [Per-clip transcripts](site/data/asr.json)

## Run locally

With Bun, prek and Python available:

```sh
make setup
make check test build
make preview
```

Open [the local site](http://127.0.0.1:5318). The build verifies the script and audio hashes and writes the Pages-ready static site to `dist/`. Model downloads happen on demand. Recorded comparisons use only the shipped MP3s. The [deployment workflow](.github/workflows/deploy.yaml) is conditional on the repository being public and the deployment originating from the default branch.

## Reproduce a run

With uv and FFmpeg installed, use the renderers below. Keep bulky downloads under `TTS_BENCH_DATA`, which defaults to `~/data/text-to-speech-bench`. To preserve published first takes, use a separate checkout for a fresh render. Model revisions, voices and runtime details are in the scripts and trial reports.

```sh
uv run --script scripts/render_qwen.py             # Apple Silicon
uv run --script scripts/render_portable.py libra   # Apple Silicon
uv run --script scripts/render_portable.py phonon  # English CPU baseline
uv run --script scripts/profile_libra.py           # CUDA or MLX, seven English scripts
uv run --script scripts/transcribe.py              # local MLX Whisper on delivered MP3s
```

The Qwen renderer and transcriber accept `HF_HUB_CACHE` to reuse existing checkpoints. Follow the CPU and workstation reports for the remaining engines. Peak process RSS, GPU allocations, bytes stored, first PCM and completed-audio time are separate measurements. The speed and RAM rankings compare Mac gallery runs. The hardware trials report NVIDIA results separately.

[Research refresh prompts](research/prompts.md) · [Project license](LICENSE) · [Audio, model and third-party credits](research/credits.md)
