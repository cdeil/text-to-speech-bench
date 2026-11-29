# Reproduce the cloud clips

The generator reads the same public corpus that the listening bench displays. Each provider receives two reads per language and prompt. The first voice has a calm delivery and the second has an energetic delivery. OpenAI uses Realtime 2.1 mini with Marin and Cedar. Gemini uses Gemini 3.8 Flash TTS with Kore and Puck. Original scripts, synthesized-voice disclosure and model identity belong alongside the clips. [OpenAI realtime voices](https://developers.openai.com/api/docs/guides/realtime-conversations#voice-options) · [Gemini speech generation](https://aistudio.google.com/docs/speech-generation)

## Run locally

Use macOS or Linux with uv and ffmpeg. A dry run needs no API key.

```sh
uv run --script scripts/cloud_voices.py openai
uv run --script scripts/cloud_voices.py gemini
```

Supply a personal API key to the generation process as `TTS_BENCH_OPENAI_KEY` or `TTS_BENCH_GEMINI_KEY`, or put just the key in a mode-600 file at `~/.config/text-to-speech-bench/openai.key` or `~/.config/text-to-speech-bench/gemini.key`. The local file takes precedence. Use the provider project you intend to bill. Generate a single clip to check a key and the style, then complete the same batch.

```sh
uv run --script scripts/cloud_voices.py openai --generate --limit 1
uv run --script scripts/cloud_voices.py gemini --generate --limit 1
uv run --script scripts/cloud_voices.py openai --generate
uv run --script scripts/cloud_voices.py gemini --generate
```

Each run reserves its worst-case cost before each request. Earlier reservations, including interrupted attempts, count towards the cumulative per-provider ceiling of €10. The optional `--budget-cents` reduces this ceiling. One process per provider holds a local lock. The default data folder is `~/data/text-to-speech-bench/cloud`. Keep the local budget journals there for the entire campaign, across invocations and checkouts. Set `TTS_BENCH_DATA` to select a different common data root before starting a campaign. Avoid running the same campaign independently on several hosts.

The estimates use the 29 November 2026 price sheets, with €2 reserved per USD of maximum model charges to allow for conversion and taxes. For OpenAI, 128,000 text input tokens at $0.60/M plus a forced 1,024 output tokens at up to $20/M gives a reservation of €0.20. For Gemini, the model limit of 8,192 text input tokens at $0.50/M and 16,384 audio output tokens at $9/M gives a reservation of €0.31. A 32-clip campaign therefore reserves at most €6.40 for OpenAI and €9.92 for Gemini. Reservations are upper bounds. Generated clips from these short scripts should cost considerably less. Recheck rates after December and before changing the models. [OpenAI model card and pricing](https://developers.openai.com/api/docs/models/gpt-realtime-2.1-mini) · [Gemini token limits](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/3-8-flash-tts) · [Gemini promotional and regular pricing](https://aistudio.google.com/docs/pricing#gemini-3.8-flash-tts)

## Output and timing

Completed MP3s and their manifest entries appear under `site/audio/` and `site/data/`. The source WAV stays in the local data folder. A digest ties each record to the input text and another to the encoded MP3. Source duration comes from PCM frames. The elapsed time covers session/connection setup, model processing and complete audio transfer, before normalization and encoding. A fresh OpenAI session is used for each line. Gemini uses a single synchronous request. A repeat invocation skips verified matching files, including the model and style. Listen for paraphrases, extra speech and incorrect numbers before using the samples as narration. [OpenAI recitation guidance](https://community.openai.com/t/tts-shutdown-email-tts-1-gpt-4o-mini-tts-jan-6-2027-isnt-on-the-deprecations-page/1402731/18)
