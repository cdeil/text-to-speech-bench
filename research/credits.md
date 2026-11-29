# Sources and credits

The site code, documentation and original multilingual scripts use the [MIT license](../LICENSE). All speech in the listening room is synthetic. The repository supplies short generated audio excerpts for listening comparisons. The code license does not grant rights to third-party voices, trademarks, or checkpoints.

| Asset | Origin and terms |
| --- | --- |
| Qwen3 recordings | Original character directions, synthetic reference voices made from original text, then speaker conditioning with Qwen3-TTS Base. No human reference recordings. The producer lists the checkpoints as Apache-2.0. [VoiceDesign](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign) · [Base](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base) |
| Kitten recordings and prepared voice-vector rows | KittenML's 2 Pico presets. The provider labels the checkpoint, voice packs and bundled pronunciation data Apache-2.0. The browser downloads the selected language's pinned weights on request. [Model and voice card](https://huggingface.co/KittenML/kitten-tts-2-pico/tree/a5632deac7d92f6178db814d933eba746a97f2dc) · [Notice and license](../site/licenses/kitten-pico.txt) |
| Local inference in the browser | ONNX Runtime Web, Microsoft, MIT. The build serves the runtime and its notices alongside the bench. [License](../site/licenses/onnxruntime.txt) · [Third-party notices](../site/licenses/onnxruntime-third-party.txt) |
| Typography | Instrument Serif and DM Sans, distributed by Fontsource under SIL Open Font License 1.1. [Instrument Serif](https://fontsource.org/fonts/instrument-serif) · [DM Sans](https://fontsource.org/fonts/dm-sans) |
| Automatic transcripts | Whisper large-v3-turbo, executed locally via MLX Audio. [Checkpoint](https://huggingface.co/mlx-community/whisper-large-v3-turbo-asr-fp16/tree/624c19c9af5603fa73b83bce14d4aeea96156d18) |

Provider catalogue entries link to their respective documentation; a listing in the field guide does not imply that a recording from that provider is present. The system voice option plays through the visitor's selected local voice.
