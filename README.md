# Voice Bench

A static listening bench for developers choosing text to speech for a tutor, a game or a mobile app. Play the same script with two voices, hide their identities, or generate it locally in the browser. **English and German are the primary languages. French and Spanish use parallel scripts and the same controls.**

[Read the model landscape](research/landscape.md) · [Copy the three deep-research prompts](research/prompts.md) · [See the listening audit](research/listening-audit.md)

## Listen locally

Install Bun, Python 3 and prek, then run:

```sh
make setup
make preview
```

Open [the listening room](http://127.0.0.1:5318/). To hear where the engines disagree, try [German numbers and units](http://127.0.0.1:5318/?lang=de&case=numbers#listen). Choose two recordings, press **Blind A/B**, listen to A and B, then reveal their identities. Choosing another language or script resets the blind comparison.

## What you can hear

| Path | Voices and coverage | What is measured |
| --- | --- | --- |
| Qwen3-TTS 1.7B, prerecorded | A calm middle-aged female tutor, an enthusiastic young adult male guide, an older male storyteller and a fictional schoolgirl. Four designed voices per language, 64 first takes. Ages and styles describe the design directions. | Local full-utterance synthesis on an Apple M5 Pro with 24 GB of unified memory, using MLX. Median RTF **0.406**. Timers exclude checkpoint loading, one-time voice design and MP3 encoding. |
| KittenTTS 2 Pico, prerecorded | One female and one male stock preset per language, 32 first takes. English uses Edith and Otis. | M5 Pro CPU, two threads, ONNX Runtime 1.32.0, int8. One warm-up per language. Median RTF **0.027** including the text frontend, before encoding. |
| KittenTTS 2 Pico, live | The same presets and fixed scripts as the recordings. One WASM worker performs local inference. The build supplies the prepared phonemes and voice vectors for these specific scripts. | Click-to-playable-buffer time, model source and inference RTF on the visitor's device. Each language graph is **7,953,526 bytes**. The runtime adds about 14 MB of uncompressed WASM plus JavaScript. It loads on first neural playback. |
| Installed system voice, live | The local voices the browser actually exposes for that language. Voice selection depends on the device, browser and installed voices. | Click to the browser's utterance start event. The API supplies no PCM clock. |
| OpenAI and Gemini, operator-generated | The gallery picks up verified recordings when the operator generates them. API access stays in the offline operator workflow. | Elapsed request time through complete audio receipt, including network and provider time. [Generation instructions and cost controls](research/cloud-generation.md) |

The two batch medians cover different voice sets and a single first take for each combination. RTF is generation time divided by audio length. A small RTF measures throughput. Use word fidelity, accent and listener preference to decide whether that throughput is useful.

### Measured in the browser

With the English tutor script and Edith (6.175 s of speech), the M5 Pro generated the complete playable buffer in a median **494 ms in Chromium** and **488 ms in WebKit** across five warm plays per engine. The first play in a fresh browser context took **2.10 s** and **1.84 s**, respectively, including the language graph fetch, WASM startup and generation. Both used one WASM thread, headless desktop Chromium 156.0.8078.4 or WebKit 27.2, macOS 27.2.1, and the local static server. These click-to-buffer observations depend on network and device. Neither test measured speaker onset. All four language graphs also ran on both engines. Physical iOS, iPadOS and Android timings are still open.

## Corpus and listening protocol

The [corpus](site/data/corpus.json) contains four cases per language. A short science lesson tests a pause before a question. A game hint switches from celebration to instruction. A walk description contains an unexpanded clock time, a decimal and a distance unit. An isolated vocabulary word exposes damaged first or last sounds. Every engine receives the same raw text within a locale.

Listen first for changed meaning, added answers, missing syllables and incorrect figures. Next compare pronunciation, pacing, expression and consistency across prompts. Use a listener who speaks the language. The [per-clip transcripts](site/data/asr.json) come from a local Whisper pass. For example, Whisper transcribed the German word *Radius* as *Radios* for two Qwen voices. This flags specific recordings for review.

For a device run, record browser/app version, OS, device, language assets and power state. Test first use with an empty cache, reload with cached weights, then repeat in the same warm session. Record bytes transferred, peak RAM/VRAM if observable, first playable buffer and complete utterance time. The two live paths report different milestones. Prerecorded playback uses static MP3 files and has no inference cost for the visitor.

## Reproduce the recordings

From the repository root, with uv and FFmpeg installed:

```sh
uv run --script scripts/render_qwen.py       # Apple Silicon, MLX
uv run --script scripts/render_kitten.py     # CPU, ONNX
uv run --script scripts/transcribe.py        # Apple Silicon, local Whisper
make check test build
```

The scripts pin model revisions and dependency versions. `TTS_BENCH_DATA` defaults to `~/data/text-to-speech-bench` for the regenerable model cache. An existing Hugging Face hub can be selected with `HF_HUB_CACHE` for the MLX models. Qwen creates one synthetic reference per voice and language, then conditions every line on that reference. Kitten exports the exact graph inputs alongside its audio. The MP3s are mono, 24 kHz, 48 kbit/s. Both paths target −16 LUFS; very short items can fall outside the integrated loudness measurement window.

Manifests contain the voice, script ID, locale, SHA-256 of the original text and encoded MP3, observed duration and generation time. The build checks each asset and rejects stale text, mismatched bytes and orphaned recordings. Local recordings and their manifests are small benchmark fixtures. Model weights stay outside Git.

## GitHub Pages

`make build` produces the static site in `dist/` with project-relative URLs, research articles, fonts, WASM and audio. On release, select **GitHub Actions** as the Pages source. The [deployment workflow](.github/workflows/deploy.yaml) publishes only from a public repository's default `main` branch, on a push or manual dispatch. The listening room runs without an API key. A visitor who selects live neural speech downloads that language's pinned model from Hugging Face. The browser checks its SHA-256 and uses local cache storage when available.

[Project license](LICENSE) · [Audio, models and third-party notices](research/credits.md)
