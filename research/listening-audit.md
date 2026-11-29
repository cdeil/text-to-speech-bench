# How the benchmark scores a voice

The heatmap and rankings use first takes of the [seven scripts](../site/data/corpus.json). Pick one language to compare all engines that actually recorded it. The four-language view requires EN, DE, FR and ES. It excludes an English-only model from a four-language result.

## What is measured

| Measure | Calculation and interpretation |
| --- | --- |
| Word error rate (WER) | Sum of word insertions, deletions and substitutions divided by total reference words. Lower is better. Unicode case and punctuation are normalized. Accents, word boundaries and written units remain. WER can exceed 100%. |
| Exact transcripts | Percentage of scripts with zero token edits. Every script counts once. Written “kilometers” and “km” differ in this measure. |
| Equation recovered | One test per language. The transcript must contain the coefficient, x, plus sign, two, equality and fourteen in order. The rule recognizes symbols and common spoken forms in that language. This small check catches operators that the punctuation-insensitive WER can miss. It can miss a valid paraphrase and an ASR can infer a symbol the voice never said. |
| Synthesis factor (RTF) | Total synthesis time divided by total speech duration on the selected scripts. An RTF of 0.25 means four seconds of audio for one second of generation. It excludes encoding and model downloads. The engine-specific reports document warm-up and first-run differences. |
| Peak process RAM | Mac process high-water RSS across the run. Unified GPU memory tracked by MLX is recorded separately where available. The process high-water mark is not a system RAM or VRAM requirement. |
| Downloaded model assets | Bytes of the selected local checkpoints and assets across the tested locales. The frontend, native apps and browser runtime can add more. Qwen includes both the design and generation checkpoints. See the trial reports for per-language breakdowns. |

The quality ranking uses **one predetermined voice per engine and language**: Qwen Mira, Pico Edith / Anna / Amelie / Sofia, and the recorded stock or synthetic voice for each other engine. The gallery also offers the other Qwen and Pico voices for listening. The heatmap pools the same voice per language. A cell opens the language with the largest WER when several languages are selected. The line profile ranks unique observed values on each axis, highest-performing at the top. A tie has the same position. There is no composite score.

## What to listen for

- **Vocabulary.** In the first German recordings, Whisper heard *Radios* for *Radius* from Qwen Jules and Pip. Compare these with Mira on the same one-word clip.
- **Education.** On the German walk, Whisper rendered Kitten Anna's unit as *Keim* and Kitten Paul's time as *8 Uhr auf 15 Uhr*. For the acceleration question, check the squared second and the duration separately. An accurate word count can still conceal a physically different quantity.
- **Game.** Listen blind for the pivot between the lookout's quiet warning and urgent command. Word fidelity, naturalness, accent and emotional delivery need separate judgments. A native-speaker preference study would be needed to rank the latter three.

Whisper receives the delivered MP3 as mono 16 kHz PCM, with the intended language, temperature zero and no expected text or previous segment. Each transcript is tied to an audio SHA-256. These are ASR-assisted fidelity measures on a small corpus. Whisper itself makes mistakes. The quality matrix lets a listener inspect every result. [Transcription script](../scripts/transcribe.py) · [Raw transcripts](../site/data/asr.json) · [Pinned Whisper checkpoint](https://huggingface.co/mlx-community/whisper-large-v3-turbo-asr-fp16/tree/624c19c9af5603fa73b83bce14d4aeea96156d18)
