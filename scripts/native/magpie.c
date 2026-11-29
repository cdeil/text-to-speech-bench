/* Adapter from the pinned NeMo-Speech.cpp C header to Python's ctypes. */
#include <nemo_speech/tts.h>

static nemo_speech_tts_synthesizer *synth;

int magpie_open(const char *model, const char *codec, const char *tokenizer,
                const char *normalizer) {
    nemo_speech_tts_model_config paths = {
        .size = sizeof(paths), .magpie_model = model, .codec_model = codec,
        .tokenizer_model_dir = tokenizer, .text_normalizer_model_dir = normalizer,
    };
    nemo_speech_tts_runtime_config runtime = nemo_speech_tts_runtime_config_default();
    runtime.lt_backend = NEMO_SPEECH_TTS_BACKEND_CUDA;
    runtime.sampling_backend = NEMO_SPEECH_TTS_BACKEND_CUDA;
    nemo_speech_tts_synthesizer_config config = {
        .size = sizeof(config), .model = &paths, .runtime = &runtime,
        .default_language_code = "en-US", .default_voice_name = "Aria",
    };
    return nemo_speech_tts_create(&config, &synth);
}

int magpie_speak(const char *text, const char *language, nemo_speech_tts_pcm_callback callback) {
    nemo_speech_tts_synthesis_options options = nemo_speech_tts_synthesis_options_default();
    options.language_code = language;
    options.voice_name = "Aria";
    options.seed = 37;
    return nemo_speech_tts_synthesize_text(synth, &options, text, callback, NULL, NULL);
}

int magpie_rate(void) { return nemo_speech_tts_sample_rate(synth); }
void magpie_close(void) { nemo_speech_tts_destroy(synth); }
const char *magpie_error(void) { return nemo_speech_tts_last_error(); }
