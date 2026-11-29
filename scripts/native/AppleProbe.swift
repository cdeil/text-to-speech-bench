import AVFoundation
import Foundation

// Compile for macOS, or for an iOS simulator and run with simctl spawn.
let language = CommandLine.arguments[1]
let text = CommandLine.arguments[2]
let available = AVSpeechSynthesisVoice.speechVoices().filter {
  $0.language.split(separator: "-").first == language.split(separator: "-").first
}
let synthesizer = AVSpeechSynthesizer()
let utterance = AVSpeechUtterance(string: text)
guard let voice = AVSpeechSynthesisVoice(language: language) else {
  print("{\"status\":\"no-matching-voice\"}")
  exit(1)
}
utterance.voice = voice
let started = ProcessInfo.processInfo.systemUptime
let lock = NSLock()
nonisolated(unsafe) var first: Double?
nonisolated(unsafe) var frames: UInt64 = 0
nonisolated(unsafe) var sampleRate: Double = 0
nonisolated(unsafe) var done = false
nonisolated(unsafe) var peak: Float = 0

synthesizer.write(utterance) { buffer in
  guard let pcm = buffer as? AVAudioPCMBuffer else { return }
  lock.lock()
  defer { lock.unlock() }
  if pcm.frameLength == 0 {
    done = true
    return
  }
  if first == nil { first = ProcessInfo.processInfo.systemUptime - started }
  frames += UInt64(pcm.frameLength)
  sampleRate = pcm.format.sampleRate
  if let values = pcm.floatChannelData?[0] {
    for index in 0..<Int(pcm.frameLength) {
      peak = max(peak, abs(values[index]))
    }
  } else if let values = pcm.int16ChannelData?[0] {
    for index in 0..<Int(pcm.frameLength) {
      peak = max(peak, abs(Float(values[index])) / 32768)
    }
  }
}
let deadline = started + 20
while ProcessInfo.processInfo.systemUptime < deadline {
  RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.01))
  if lock.withLock({ done }) { break }
}
lock.lock()
let seconds = ProcessInfo.processInfo.systemUptime - started
let result: [String: Any] = [
  "status": done && frames > 0 && peak > 0 ? "ok" : "no-complete-audio",
  "voice": voice.name, "voiceLocale": voice.language, "matchingVoices": available.count,
  "firstBufferSeconds": first.map { $0 as Any } ?? NSNull(),
  "totalSeconds": seconds, "duration": sampleRate > 0 ? Double(frames) / sampleRate : 0,
  "sampleRate": sampleRate, "frames": frames, "peak": peak,
]
print(
  String(
    decoding: try JSONSerialization.data(withJSONObject: result, options: [.sortedKeys]),
    as: UTF8.self))
