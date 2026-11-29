# What runs inside a mobile app?

On 29 November 2026 the same **KittenTTS 2 Pico** graphs produced non-silent 24 kHz PCM in all four languages in Mobile Safari, Android Chrome, an iOS/iPadOS app using WKWebView, and a separate Android app using System WebView. The apps used the benchmark's ONNX Runtime WASM worker and prepared phoneme and style inputs. This proves a shared inference path for the fixed corpus. An app that accepts arbitrary user text also needs text normalization and phonemization for each locale. [Production worker](../site/neural-worker.js) · [All measurements and graph hashes](trials/native.json)

## One tutor line through six mobile runtimes

Each row uses the English shadow question, the Edith voice and the same graph. The output contains 148,200 samples, or 6.175 seconds. The load measurement begins when the page dispatches work and includes graph retrieval, hashing, session creation and synthesis. The second request reuses the initialized session. The timer stops on receipt of the complete PCM buffer. All four language graphs passed the same check in each runtime. [Per-language trials](trials/native.json)

| Runtime | First complete buffer | Second complete buffer |
| --- | ---: | ---: |
| iPhone 17 Simulator · Safari 27.2 | 3.463 s | 0.715 s |
| iPhone 17 Simulator · app with WKWebView | 2.316 s | 0.738 s |
| iPad (A16) Simulator · Safari 27.2 | 2.929 s | 0.856 s |
| iPad (A16) Simulator · app with WKWebView | 3.489 s | 0.847 s |
| Android 16 emulator · Chrome 133.0.6943.137 | 6.949 s | 2.332 s |
| Android 16 emulator · app with System WebView 156.0.8078.47 | 6.190 s | 1.501 s |

These are single observations on one 24 GiB M5 Pro Mac under memory pressure, with Xcode 27.2, iOS/iPadOS 27.2 simulators and an arm64 Android API 36 Google Play emulator. The browser read the exact pinned graph bytes from a loopback mirror, and a single WASM thread did the work. A physical phone's download time, battery draw, thermal throttling and ability to sustain these times remain unmeasured. Android's app and WebView renderer showed about 61 MiB and 74 MiB of proportional resident memory, respectively, in separate post-run snapshots. These are whole-process readings. Model-only memory and peak usage remain unknown. [Machine-readable observations](trials/native.json)

## Arbitrary text with Pocket TTS

Four short, original sentences exercised Google's MediaPipe 1.2.3 CPU runtime with the identical 760,061,960-byte multilingual INT8 Pocket TTS bundle. The app supplied raw text and a voice ID for each request. The desktop browser experiment uses the same four phrases. Each timer starts immediately before requesting synthesis, after model initialization. A nonempty 24 kHz PCM stream and nonzero RMS confirm output. Pronunciation and naturalness require listening. [Mobile observations](trials/pocket-mobile.json) · [Desktop browser observations](trials/pocket-web.json) · [Pinned model and voice list](https://huggingface.co/litert-community/pocket-tts/tree/00c866f2397788f514ab6bbcb931be22afc3b58f)

The native Swift SDK on iPhone 17 Simulator initialized in 347 ms and listed 14 voices. The first chunks for English, German, French and Spanish arrived in 54, 307, 307 and 365 ms, respectively. In a WKWebView on that same iOS 27.2 runtime, model transfer and caching succeeded, then the module failed to compile because WebKit rejected relaxed SIMD instructions. Direct compilation reproduced this failure with both WASM binaries in the npm release, including the classic loader variant. [Swift probe](../scripts/native/PocketProbe.swift) · [Contents of the pinned web SDK](https://cdn.jsdelivr.net/npm/@mediapipe/tasks-audio@1.2.3/wasm/)

On the 4 GiB Android 16 emulator, the native Kotlin SDK opened the same file, listed 14 voices in 360 ms, and completed all four sentences. First PCM arrived in 100, 190, 246 and 284 ms. With direct loading, embedded Chromium WebView 156 completed EN, DE and FR before Android's low-memory killer terminated the renderer during the switch to Spanish. At termination, Android reported 1,969,840 KiB of renderer RSS and 999,912 KiB of swap. A fresh renderer on the same guest completed the Spanish prompt in 855 ms and returned its first chunk in 254 ms. A 2.5 GiB guest completed English before its renderer was killed. Two persistent cache writes had failed on its 5.8 GB data partition. These are measurements of the full multilingual model and those emulator configurations. [Android Kotlin probe](../scripts/native/pocket-android/src/main/java/dev/ttsbench/pocket/PocketProbe.kt) · [Per-attempt timing and diagnostics](trials/pocket-mobile.json)

## System speech

- **Apple native.** `AVSpeechSynthesizer.write` produced nonzero PCM for the isolated word and tutor question in EN/DE/FR/ES on macOS and on both simulators. The selected voices were Daniel, Anna, Thomas and Mónica. On the iPhone simulator, for example, the German question produced 7.244 seconds of speech, with its first nonempty buffer at 1.475 seconds and completion at 1.587 seconds. Apple trials used a fresh process per clip and the system may reuse speech services. No listener graded the system voices in this run. [Apple buffer API](https://developer.apple.com/documentation/avfaudio/avspeechsynthesizer/write(_:tobuffercallback:)) · [Results and source hashes](trials/native.json)
- **Classic Android.** The Google engine exposed nine installed local English voices in this image. It returned nonzero audio for both English prompts. The English tutor line delivered a first buffer in 121 ms and finished in 364 ms for 6.104 seconds of speech. The selected voice had a US locale. The DE, FR and ES queries yielded no installed local voices under the probe's offline filter. The probe excludes voices that require a network connection or carry the framework's missing-data flag. Apps can enumerate installed voices and offer voice-data setup where needed. [Android embedded-voice selection](https://developer.android.com/reference/android/speech/tts/TextToSpeech.Engine) · [File synthesis API](https://developer.android.com/reference/android/speech/tts/TextToSpeech) · [Results](trials/native.json)
- **Web Speech.** On iPhone Safari, all four target-language local-voice counts were zero before a tap. The tap exposed 25 English, one German, two French and two Spanish local voices. The iPad WKWebView completed a muted single-word utterance in each locale. Android Chrome also reported four completed utterances after a tap, while the custom Android WebView exposed zero local voices even after tapping. These are API events and provider-reported inventories. They do not verify pronunciation or which installed acoustic model an engine ultimately used. [Web Speech API](https://webaudio.github.io/web-speech-api/) · [Tap and completion records](trials/native.json)
- **Android ML Kit GenAI.** Google documents an alpha TTS SDK, `com.google.mlkit:genai-text-to-speech:1.0.0-alpha1`. It supports the four target languages, eight presets including a younger-sounding male voice, and streamed audio. It requires minSdk 26, the current Google Speech Recognition & Synthesis app and supported physical hardware, including the Pixel 8–11 families and selected Galaxy devices. Apps check voice availability, download an eligible model if needed, and collect audio chunks from synthesis. The generic emulator is outside the supported-device list. This trial did not run ML Kit inference. [ML Kit GenAI TTS prerequisites, voices and locales](https://developers.google.com/ml-kit/genai/text-to-speech/android)

## Reproduction

Build the static site. Supply the directory containing its four pinned `kitten_tts_2_pico_LANGUAGE.onnx` files. Start the probe server in a separate terminal. It binds to loopback and writes only local measurements. The URI of each model is replaced with the loopback mirror. The worker, graph hash and model inputs come from the built site. The trial harness never stores system speech in the website. [Browser probe](../scripts/native/browser_probe.py)

```sh
make build
scratch="${TTS_BENCH_DATA:-$HOME/data/text-to-speech-bench}/tasks/native-trials"
python3 scripts/native/browser_probe.py --models "$model_dir" --output "$scratch"
```

For each booted Apple simulator, set `sim` to its name or local UDID. The first command also works without `--simulator` to test native macOS. After opening the browser probe, let all four language graphs finish. Tap **Test local Web Speech** to request system voices apart from the neural worker. The WKWebView wrapper uses port 5391 on loopback. [Apple PCM probe](../scripts/native/AppleProbe.swift) · [Native WKWebView app](../scripts/native/WebKitProbe.swift)

```sh
python3 scripts/native/run_apple.py --simulator "$sim" --scratch "$scratch" --output "$scratch/apple.json"
xcrun simctl openurl "$sim" 'http://127.0.0.1:5391/probe?device=apple-safari'
python3 scripts/native/install_webkit.py "$sim" --scratch "$scratch"
```

For Android, use a running emulator and set `serial` to its ADB serial. The helper uses the installed JDK, Android API 36, build tools 36.0.0 and a locally generated disposable signing key. Override `JAVA_HOME`, `ANDROID_HOME`, `ANDROID_JAR` or `ANDROID_BUILD_TOOLS` for alternative installations. The Java probe streams each completed row into a private app file. Wait for all eight native rows before changing modes. [Android platform and WebView probe](../scripts/native/AndroidProbe.java) · [APK build and install helper](../scripts/native/android_probe.sh)

```sh
adb -s "$serial" reverse tcp:5391 tcp:5391
scripts/native/android_probe.sh "$serial" native
adb -s "$serial" exec-out run-as dev.ttsbench.probe cat files/native.json
adb -s "$serial" shell am start -S -n dev.ttsbench.probe/.AndroidProbe --es mode web
adb -s "$serial" shell am start -a android.intent.action.VIEW \
  -d 'http://127.0.0.1:5391/probe?device=android-chrome' -p com.android.chrome
```

### Reproduce the multilingual Pocket TTS trials

Download the pinned model once to the local data directory. The simulator's Swift probe verifies Google's published checksums for its XCFrameworks, compiles for arm64 iOS Simulator, and opens the model directly with the native CPU delegate. [Swift build helper](../scripts/native/run_pocket_swift.py) · [Google Swift package manifest](https://github.com/google-ai-edge/mediapipe/blob/v1.2.3/Package.swift)

```sh
scratch="${TTS_BENCH_DATA:-$HOME/data/text-to-speech-bench}/tasks/native-trials"
model_dir="${TTS_BENCH_DATA:-$HOME/data/text-to-speech-bench}/models/pocket-web"
mkdir -p "$model_dir" "$scratch/audio-sdk"
model="$model_dir/pocket_tts_int8.litertlm"
curl -fL --retry 2 -o "$model" 'https://huggingface.co/litert-community/pocket-tts/resolve/00c866f2397788f514ab6bbcb931be22afc3b58f/pocket_tts_int8.litertlm'
echo "9c5427cf3fe2d6680f8268e1c06537496be52d818ef12233a461bf193f314b3c  $model" | shasum -a 256 -c -
python3 scripts/native/run_pocket_swift.py --model "$model" --simulator "$sim" --scratch "$scratch/ios-sdk"
```

For the WebView probes, stop the Kitten server on port 5391 before starting Pocket. Install the same app wrappers as above. Run the server once per mode and relaunch the app. `cached` calls CacheStorage, `direct` reads the fetched model into memory, and `wasm` compiles each SDK binary without loading any weights. [Mobile web worker and loopback server](../scripts/native/pocket_probe.py)

```sh
curl -fL 'https://registry.npmjs.org/@mediapipe/tasks-audio/-/tasks-audio-1.2.3.tgz' | tar xz -C "$scratch/audio-sdk"
python3 scripts/native/pocket_probe.py --model "$model" --sdk "$scratch/audio-sdk/package" \
  --output "$scratch/results" --mode direct
```

For the native Android run, build a copy of the probe in scratch with Gradle 9.8.2 and Android SDK 36. This trial used Android Studio's JDK 25. The debug app reads the manually transferred model in its private files directory. Its manifest requests zero permissions. [Android Kotlin probe project](../scripts/native/pocket-android/build.gradle)

```sh
mkdir -p "$scratch/android-native"
cp -R scripts/native/pocket-android/. "$scratch/android-native/"
gradle -p "$scratch/android-native" -Pandroid.useAndroidX=true assembleDebug
adb -s "$serial" install --no-incremental -r "$scratch"/android-native/build/outputs/apk/debug/*.apk
adb -s "$serial" shell run-as dev.ttsbench.pocket mkdir -p files
adb -s "$serial" exec-in run-as dev.ttsbench.pocket dd of=files/model.litertlm bs=1048576 < "$model"
adb -s "$serial" shell run-as dev.ttsbench.pocket sha256sum files/model.litertlm
adb -s "$serial" shell am start -S -n dev.ttsbench.pocket/.PocketProbe
adb -s "$serial" exec-out run-as dev.ttsbench.pocket cat files/pocket.jsonl
```
