package dev.ttsbench.pocket

import android.app.Activity
import android.os.Bundle
import android.os.SystemClock
import com.google.mediapipe.tasks.audio.texttospeech.SynthesisOptions
import com.google.mediapipe.tasks.audio.texttospeech.TextToSpeech
import com.google.mediapipe.tasks.audio.texttospeech.TextToSpeechOptions
import com.google.mediapipe.tasks.core.BaseOptions
import com.google.mediapipe.tasks.core.Delegate
import java.io.File
import kotlin.concurrent.thread
import kotlin.math.sqrt
import org.json.JSONObject

class PocketProbe : Activity() {
    private val output get() = File(filesDir, "pocket.jsonl")

    private fun report(stage: String, vararg values: Pair<String, Any>) {
        val row = JSONObject().put("stage", stage)
        values.forEach { (key, value) -> row.put(key, value) }
        output.appendText(row.toString() + "\n")
    }

    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        thread {
            output.writeText("")
            try {
                val start = SystemClock.elapsedRealtime()
                val model = File(filesDir, "model.litertlm")
                require(model.length() == 760061960L) { "Wrong model length" }
                val base = BaseOptions.builder().setDelegate(Delegate.CPU)
                    .setModelAssetPath(model.absolutePath).build()
                val settings = TextToSpeechOptions(baseOptions = base, cacheDirectory = cacheDir.absolutePath)
                TextToSpeech.create(settings).use { tts ->
                    report("ready", "fromStartMs" to SystemClock.elapsedRealtime() - start,
                        "voiceCount" to tts.listVoices().size)
                    for ((lang, voice, text) in listOf(
                        Triple("en", "marius", "Find the brass key beside the blue door."),
                        Triple("de", "juergen", "Hinter dem roten Vorhang liegt ein kleiner Würfel."),
                        Triple("fr", "estelle", "La petite boussole indique le nord."),
                        Triple("es", "lola", "La campana suena cuando sale el sol.")
                    )) {
                        val began = SystemClock.elapsedRealtime()
                        var first: Long? = null
                        var samples = 0
                        var power = 0.0
                        var rate = 0
                        tts.openStream(options = SynthesisOptions(voiceId = voice)).use { stream ->
                            stream.pushText(text)
                            stream.finishInput()
                            while (true) {
                                val chunk = stream.readNext() ?: break
                                if (chunk.samples.isEmpty()) continue
                                if (first == null) first = SystemClock.elapsedRealtime() - began
                                samples += chunk.samples.size
                                rate = chunk.sampleRateHz
                                for (s in chunk.samples) power += s.toDouble() * s
                            }
                        }
                        require(samples > 0 && power > 0 && rate > 0) { "No PCM signal" }
                        report("clip", "lang" to lang, "voice" to voice, "text" to text,
                            "firstMs" to requireNotNull(first), "totalMs" to SystemClock.elapsedRealtime() - began,
                            "samples" to samples, "rate" to rate, "rms" to sqrt(power / samples))
                    }
                }
                report("done")
            } catch (error: Throwable) {
                report("error", "message" to error.toString())
            }
        }
    }
}
