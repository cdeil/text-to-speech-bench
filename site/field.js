export const engines = {
  qwen: "Qwen3-TTS",
  kitten: "KittenTTS Pico",
  openai: "OpenAI Realtime",
  gemini: "Gemini Flash TTS",
  local: "System voice · live",
  neural: "Kitten Pico · live",
};
export const roles = {
  Mira: "Calm tutor · middle-aged woman",
  Jules: "Enthusiastic guide · young adult man",
  Robin: "Warm storyteller · older man",
  Pip: "Curious pupil · fictional girl",
  Edith: "Soft older female preset",
  Otis: "Male preset",
  Anna: "Female preset",
  Paul: "Male preset",
  Amelie: "Female preset",
  Theo: "Male preset",
  Sofia: "Female preset",
  Pablo: "Male preset",
};
export const groups = ["All", "Cloud API", "Workstation", "On device"];
export function fieldRows(records) {
  const median = (engine) => {
    const values = records
      .filter((r) => r.engine === engine)
      .map((r) => r.seconds / r.duration)
      .sort((a, b) => a - b);
    const n = values.length;
    return n
      ? ((values[Math.floor((n - 1) / 2)] + values[Math.floor(n / 2)]) / 2).toFixed(3)
      : "unmeasured";
  };
  return [
    [
      "Qwen3-TTS",
      "Workstation",
      "Apple GPU / CUDA",
      "M5 Pro, 24 GB unified: " +
        median("qwen") +
        " median batch RTF. BF16 1.7B base checkpoint plus a design pass.",
      "Test whether the same tutor sounds consistent across lessons.",
      "https://github.com/QwenLM/Qwen3-TTS",
    ],
    [
      "KittenTTS 2 Pico",
      "On device",
      "CPU / WASM",
      "7.95 MB graph per language in this demo, plus runtime. M5 Pro CPU: " +
        median("kitten") +
        " median RTF.",
      "Quick first listen for offline apps. Try the same preset recorded and live.",
      "https://huggingface.co/KittenML/kitten-tts-2-pico",
    ],
    [
      "Web Speech",
      "On device",
      "Web browser",
      "Uses installed voices exposed by the browser. The local demo times the start event.",
      "Try on the actual target phone. Voice inventory can differ across browsers.",
      "https://webaudio.github.io/web-speech-api/#tts-section",
    ],
    [
      "OpenAI Realtime",
      "Cloud API",
      "Provider servers",
      "No client GPU. Realtime 2.1 mini: $20 per million audio output tokens, plus input.",
      "Ask it to read a question verbatim. Listen for an added answer. Ten preset voices.",
      "https://developers.openai.com/api/docs/guides/text-to-speech",
    ],
    [
      "Gemini 3.8 Flash TTS",
      "Cloud API",
      "Provider servers",
      "No client GPU. Flash audio output ≈ $0.0135/min plus input through Dec 2026. Lite ≈ $0.009/min.",
      "Compare an energetic game line and a calm tutor using the same preset.",
      "https://aistudio.google.com/docs/speech-generation",
    ],
    [
      "VoxCPM2",
      "Workstation",
      "NVIDIA GPU",
      "Publisher: ≈8 GB VRAM; RTX 4090 RTF ≈0.30 stock or ≈0.13 with Nano-vLLM.",
      "A voice-design alternative for narration. Test age, pace and consistent timbre.",
      "https://huggingface.co/openbmb/VoxCPM2",
    ],
    [
      "Pocket TTS",
      "On device",
      "CPU / WASM ports",
      "Publisher: ≈200 ms to first chunk and ≈6× real time on an M4 Air CPU in its reference setup.",
      "Compare sentence onsets and numbers by language and model revision.",
      "https://huggingface.co/kyutai/pocket-tts",
    ],
    [
      "ZONOS3-Mini",
      "On device",
      "WebGPU / MLX / CUDA",
      "Publisher browser first audio: <570 ms on Pixel 9, <150 ms on M3 Air. Initial download is separate.",
      "An expressive neural option for compatible GPUs. Test cold start on mobile.",
      "https://www.zyphra.com/our-work/zonos3-mini",
    ],
    [
      "AVSpeechSynthesizer",
      "On device",
      "iOS / iPadOS / macOS",
      "System-managed voices. Enhanced and Premium voices may require a separate download.",
      "Compare native tiers and Safari on one device with the same installed voices.",
      "https://developer.apple.com/documentation/avfaudio/avspeechsynthesizer",
    ],
    [
      "Android TTS / ML Kit",
      "On device",
      "Android native",
      "Classic voices vary by engine. ML Kit GenAI alpha: Google reports ≈100 ms startup on supported devices.",
      "Query installed language packs. Compare the named voice with the system default.",
      "https://developers.google.com/ml-kit/genai/text-to-speech/android",
    ],
  ];
}
