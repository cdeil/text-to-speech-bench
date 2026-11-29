#!/usr/bin/env bash
# Build a debug APK in scratch, install on the specified emulator, and run one mode.
set -euo pipefail
device=${1:?Pass the target ADB serial}
mode=${2:-native}
scratch=${TTS_BENCH_DATA:-"$HOME/data/text-to-speech-bench"}/tasks/native-trials/android
repo=$(cd "$(dirname "$0")/../.." && pwd)
sdk=${ANDROID_HOME:-"$HOME/Library/Android/sdk"}
build=${ANDROID_BUILD_TOOLS:-"$sdk/build-tools/36.0.0"}
platform=${ANDROID_JAR:-"$sdk/platforms/android-36/android.jar"}
java_dir=${JAVA_HOME:-"/Applications/Android Studio.app/Contents/jbr/Contents/Home"}
mkdir -p "$scratch"/{classes,dex,assets}
cp "$repo/site/data/corpus.json" "$scratch/assets/corpus.json"
cat > "$scratch/AndroidManifest.xml" <<'XML'
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="dev.ttsbench.probe">
 <uses-sdk android:minSdkVersion="29" android:targetSdkVersion="35"/>
 <uses-permission android:name="android.permission.INTERNET"/>
 <queries><intent><action android:name="android.intent.action.TTS_SERVICE"/></intent></queries>
 <application android:label="Voice benchmark probe" android:debuggable="true" android:usesCleartextTraffic="true">
 <activity android:name=".AndroidProbe" android:exported="true"/></application></manifest>
XML
export JAVA_HOME="$java_dir"
"$java_dir/bin/javac" --release 11 -classpath "$platform" -d "$scratch/classes" "$repo/scripts/native/AndroidProbe.java"
"$build/d8" --min-api 29 --lib "$platform" --output "$scratch/dex" "$scratch"/classes/dev/ttsbench/probe/*.class
"$build/aapt2" link -I "$platform" --manifest "$scratch/AndroidManifest.xml" -A "$scratch/assets" -o "$scratch/base.apk"
(cd "$scratch/dex" && zip -q "$scratch/base.apk" classes.dex)
"$build/zipalign" -f 4 "$scratch/base.apk" "$scratch/aligned.apk"
if [ ! -f "$scratch/probe.jks" ]; then
 "$java_dir/bin/keytool" -genkeypair -keystore "$scratch/probe.jks" -storepass android -alias probe -keypass android -keyalg RSA -validity 30 -dname "CN=Local trial" >/dev/null
fi
"$build/apksigner" sign --ks "$scratch/probe.jks" --ks-pass pass:android --out "$scratch/probe.apk" "$scratch/aligned.apk"
if [[ "$mode" == build ]]; then exit 0; fi
adb -s "$device" install -r "$scratch/probe.apk"
adb -s "$device" shell am start -S -n dev.ttsbench.probe/.AndroidProbe --es mode "$mode"
