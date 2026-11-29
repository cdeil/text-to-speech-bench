import Foundation
import MediaPipeTasksAudio

@main
struct PocketProbe {
  static func milliseconds(_ start: UInt64) -> Int {
    Int((DispatchTime.now().uptimeNanoseconds - start) / 1_000_000)
  }

  static func report(_ values: [String: Any]) throws {
    let data = try JSONSerialization.data(withJSONObject: values, options: [.sortedKeys])
    FileHandle.standardOutput.write(data + Data([10]))
  }

  static func main() throws {
    guard CommandLine.arguments.count == 2 else { exit(2) }
    let start = DispatchTime.now().uptimeNanoseconds
    let tts = try createTextToSpeech(
      options: TextToSpeechOptions(
        baseOptions: TTSBaseOptions(modelAssetPath: CommandLine.arguments[1], delegate: .cpu)
      ))
    try report([
      "stage": "ready", "fromStartMs": milliseconds(start), "voiceCount": tts.listVoices().count,
    ])
    let examples = [
      ("en", "marius", "Find the brass key beside the blue door."),
      ("de", "juergen", "Hinter dem roten Vorhang liegt ein kleiner Würfel."),
      ("fr", "estelle", "La petite boussole indique le nord."),
      ("es", "lola", "La campana suena cuando sale el sol."),
    ]
    for (lang, voice, text) in examples {
      let started = DispatchTime.now().uptimeNanoseconds
      let stream = try tts.openStream(
        text, options: SynthesisOptions(voiceId: voice), finishInput: true)
      var first: Int?
      var samples = 0
      var power = 0.0
      var rate = 0
      while let chunk = try stream.readNext() {
        guard !chunk.samples.isEmpty else { continue }
        if first == nil { first = milliseconds(started) }
        samples += chunk.samples.count
        rate = chunk.sampleRateHz
        power += chunk.samples.reduce(0.0) { $0 + Double($1) * Double($1) }
      }
      stream.close()
      guard let first, samples > 0, power > 0, rate > 0 else { exit(1) }
      try report([
        "stage": "clip", "lang": lang, "voice": voice, "text": text, "firstMs": first,
        "totalMs": milliseconds(started), "samples": samples, "rate": rate,
        "rms": (power / Double(samples)).squareRoot(),
      ])
    }
  }
}
