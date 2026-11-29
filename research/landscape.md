# Choosing a voice for an app

Research and tests from 29 November 2026. English and German are the primary languages. French and Spanish use parallel scripts.

## Start with how the text reaches the learner

| Application | First choice to audition | What could change the choice? |
| --- | --- | --- |
| A fixed lesson, vocabulary card or game line | **Qwen3-TTS**, generated ahead of time. The project owner judged its sample quality sufficient. Review the selected takes, then ship one audio asset per line and language. | Adding arbitrary text at runtime makes a finite catalogue insufficient. A long catalogue may exceed the size of a small model. |
| Live web and mobile, with the same speaker for each locale | **KittenTTS Pico**. The bench uses the same graph and preset vectors in a browser and an app's web view. Each int8 graph is 7.95 MB. | The demo supplies phonemes for the seven known scripts. A general-purpose app also needs a tested multilingual text frontend. Compare Mini and Nano for pronunciation before choosing a size. [Kitten Pico](https://huggingface.co/KittenML/kitten-tts-2-pico) |
| Live arbitrary text, one published web/Swift/Kotlin model family | **Pocket TTS via MediaPipe**. Its ~760 MB multilingual CPU bundle includes EN, DE, FR and ES. It contains several English voices and one stock voice each for German, French and Spanish. | Our Pocket demo spoke new sentences in Chrome and macOS WebKit. Native Swift and Kotlin also synthesized all four from the identical bundle. The iPhone WKWebView rejected relaxed SIMD, and the Android WebView ran out of memory when switching to Spanish in the 4 GiB guest. Spanish worked in a fresh renderer. See the [mobile trials](native-trials.md). The same preset can follow a locale across supported devices. A single multilingual character is a separate requirement. The gallery uses the upstream Python runtime with a licensed reference, so its output and memory figures do not characterize Google's quantized bundle. [Google AI Edge model and voice table](https://developers.google.com/edge/mediapipe/solutions/audio/text_to_speech/index) |
| Small app, local voices may differ | Enumerate local **Web Speech**, **AVSpeechSynthesizer** or **Android TextToSpeech** voices and offer the ones actually installed. | A language supported by the OS can be absent from a particular device. Check inventory again after installation or a user gesture. [Device trials](native-trials.md) |
| Expressive character recordings | Compare the synthetic Qwen tutors with **VoxCPM2**, **Chatterbox** and **ZONOS3-Mini** on the lookout line. Libra's preset and Scylla's Ink provide fixed-speaker controls. | Compare the warning and the urgent command blind. ASR can catch a changed line while giving a flat performance a perfect score. [Workstation trials](workstation-trials.md) |

## What the three research reports changed

We synthesized three completed Deep Research reports. These are their titles and the decisions each informed.

- **Current state of text-to-speech APIs for a multilingual educational listening gallery.** A tutor must read the question and leave room for the learner to answer. We retained that test, fixed input texts, first takes and an audit of what the voice actually said. A future extension could add prerecorded references from OpenAI and Gemini. [OpenAI speech](https://developers.openai.com/api/docs/guides/text-to-speech) · [Gemini speech](https://aistudio.google.com/docs/speech-generation)
- **Open-weight TTS for reusable lesson and game recordings on NVIDIA GPUs and Apple Silicon.** We added the compact Libra model to the Mac and NVIDIA tests and compared open workstation voices with CPU baselines. Model download, peak RAM, decoder allocation and speed answer different deployment questions. ZONOS3-Mini releases inference code and weights, but its training corpus includes private data. [Libra](https://huggingface.co/Ekam/Libra-TTS) · [ZONOS3 technical report](https://arxiv.org/abs/2611.16525)
- **Local, no-cloud text-to-speech on user devices.** We separated stock system voices, bundled neural inference and playing files. MediaPipe publishes a Pocket bundle for all four languages, a Kokoro bundle without German, and an English-only Phonon bundle. These differences matter more than an English-only demo when selecting a German tutor. [MediaPipe model table](https://developers.google.com/edge/mediapipe/solutions/audio/text_to_speech/index) · [Browser API](https://webaudio.github.io/web-speech-api/#tts-section)

In the earlier Earth Explorer lesson, English and German narration was generated on a Mac with Qwen3-TTS and checked with Whisper. The earlier word-game experiment responded to reports of a robotic tutor by offering two designed Qwen characters, local Pocket synthesis for names and numbers, and the installed browser voice. Fixed recordings could fall back to live speech for a new line. These were product observations without a matched quality ranking. This bench uses newly written scripts and measures each runtime independently.

The [free-text demo](../site/pocket-live.html) loads Pocket's pinned 760,061,960-byte bundle only on request. Four previously unseen sentences reached first PCM in 92–126 ms on desktop Chrome after loading. A fresh download and initialization took 14.8 seconds on the test connection. In the iPhone simulator the native Swift API returned first PCM in 54–365 ms across the same four sentences. In the Android 16 emulator with 4 GiB RAM the native Kotlin API returned first PCM in 100–284 ms. The three SDKs returned the same frame count per test sentence. Compare the actual voices before assuming perceptually identical output. [Desktop browser measurements](trials/pocket-web.json) · [Mobile measurements](trials/pocket-mobile.json)

## Openness has several parts

The deployment table identifies the runtime, checkpoint and voice conditions. Its permissive-code-and-weights filter covers models whose released inference code and weights permit redistribution under the named licenses. Full training reproducibility also requires access to the training inputs, recipe and rights. We have not established all three for any shortlisted model. A source-available runtime or a downloadable weight file alone does not establish permission to reuse a speaker. Pocket, for example, has both donated CC0 and separately licensed voices. Piper's voice cards are individual releases. [Kyutai voice sources](https://huggingface.co/kyutai/tts-voices) · [Piper voices](https://huggingface.co/rhasspy/piper-voices)

Other report candidates remain outside the listening leaderboard. Reverb and Mistral Voxtral's TTS weights have noncommercial conditions. Gradium's multilingual Phonon has different terms from the English Apache-2.0 checkpoint. Orca is a proprietary embedded engine. ML Kit GenAI speech is an additional system-managed path on compatible Android devices. These are literature entries, with no timed corpus run here. [Reverb](https://huggingface.co/software-mansion/Reverb-TTS) · [Voxtral](https://huggingface.co/mistralai/Voxtral-4B-TTS-2603) · [Magpie](https://huggingface.co/nvidia/magpie_tts_multilingual_357m) · [Phonon](https://huggingface.co/gradium/phonon-40m-multilingual) · [Orca](https://picovoice.ai/platform/orca/) · [ML Kit](https://developers.google.com/ml-kit/genai/text-to-speech/android)

## When is a model download worth it?

Mira’s seven English MP3s occupy 236,811 bytes for 38.8 seconds of audio. All 28 scripts across four languages occupy **984,108 bytes** for 161.36 seconds. A single Kitten Pico language graph already occupies 7,953,526 bytes before its runtime. At the gallery’s 48 kbit/s encoding, that graph alone is about 22 minutes of MP3 audio. Known, short lines favor files. A model earns its download when the user can ask for new text or when the catalogue grows large. [Recording manifest](../site/data/qwen.json) · [Pico model assets](trials/edge.json)

## Where the harder scripts change the choice

Across the 28 matched first takes, Pico's reference presets yielded **8.3%** pooled word error and Mira yielded **9.1%**. Each matched exactly on 14 of 28 lines. These are small-corpus transcript scores. In the algebra test Whisper recovered the equation in three Pico locales and two Mira locales. Mira's German line became *3x plus 2, Welt hat f14* in the transcript. For a published math lesson, listen to the formula in the target language and consider supplying a spoken form of the notation before approving the take. [Per-clip transcripts](../site/data/asr.json)

Piper's French lookout produced a long repeated *ah* in Whisper. That one recognition contributes 223 edits to the twelve-word reference. This is why the site exposes each cell and retains WER above 100%. Use blind playback to judge the audio. [Listening audit](listening-audit.md)

## Reading the hardware figures

An English Kitten Pico shadow lesson produces 6.175 seconds of speech. On an M5 Pro with one WASM thread, five warm runs took a median 494 ms in desktop Chromium and 488 ms in WebKit to reach a **complete playable buffer**. First plays in fresh contexts took 2.10 s and 1.84 s, respectively. Mobile simulator and emulator trials use their host CPU. Their results establish compatibility of the tested build. Battery, thermal throttling and physical-device latency need measurement on the target. [Device trials](native-trials.md)

<a id="desktop-profile"></a>

### Same Libra model on NVIDIA and Apple Silicon

We warmed Nina once and timed the same seven English scripts with seed 17, compilation disabled and complete waveform generation on both machines. The RTX 4060 Ti (16 GB) took **0.131× RTF**, using **1.70 GB** peak device allocation and **2.73 GB** peak process RSS. The M5 Pro (24 GB unified) took **0.147× RTF**, with **1.44 GB** allocated by MLX and **1.29 GB** process RSS. Each value is one run. Backends can produce different durations even with the same seed. Device allocator peaks exclude driver and OS allocations. Per-backend allocations and process RSS can overlap. [CUDA measurements](trials/libra-cuda.json) · [MLX measurements](trials/libra-mlx.json) · [Profiling script](../scripts/profile_libra.py)

**MagpieTTS v2607** was tested separately on the RTX 4060 Ti. Its Aria stock voice read all 28 scripts with an aggregate RTF of **0.044**. Its median first PCM callback took **19 ms** after initialization. The CUDA run used 1.49 GB peak process RAM and 1.45 GB peak sampled GPU memory. Magpie participates in the listening and fidelity comparisons. Its speed and memory measurements sit outside the Mac-only leaderboards. Its weights use the NVIDIA Open Model License. [Run data](trials/magpie.json) · [NVIDIA model card](https://huggingface.co/nvidia/magpie_tts_multilingual_357m)

The gallery compares synthetic first takes. A model ranking should be read with its language filter, number of scripts and runtime. Use the equation and physics lines to check meaning. Expand a recording’s Whisper transcript to see where the quality score came from. [Listening audit](listening-audit.md) · [CPU trials](edge-trials.md) · [Workstation trials](workstation-trials.md)

[Prompts for the next research update](prompts.md)
