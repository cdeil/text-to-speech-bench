"""Compile Google's pinned Swift audio SDK and run it on a booted ARM64 iOS simulator."""

import argparse
import hashlib
import re
import subprocess
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--simulator", required=True)
parser.add_argument("--model", type=Path, required=True)
parser.add_argument("--scratch", type=Path, required=True)
args = parser.parse_args()
work = args.scratch.resolve()
work.mkdir(parents=True, exist_ok=True)

manifest = (
    "https://raw.githubusercontent.com/google-ai-edge/mediapipe/v1.2.3/Package.swift"
)
with urlopen(manifest, timeout=30) as response:
    package = response.read().decode()
assets = re.findall(
    r'url: "(https://dl\.google\.com/[^"]+)",\s*checksum: "([a-f0-9]{64})"', package
)
if len(assets) != 7:
    raise ValueError("Unexpected binary target list in upstream SwiftPM manifest")
for url, checksum in assets:
    archive = work / url.rsplit("/", 1)[1]
    if not archive.exists():
        with urlopen(url, timeout=90) as response:
            archive.write_bytes(response.read())
    with archive.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != checksum:
            raise ValueError(f"Checksum mismatch for {archive.name}")
    with ZipFile(archive) as zipped:
        for name in zipped.namelist():
            if "/ios-arm64-simulator/" in name:
                zipped.extract(name, work)

sdk = subprocess.check_output(
    ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-path"], text=True
).strip()
command = [
    "xcrun",
    "--sdk",
    "iphonesimulator",
    "swiftc",
    "-O",
    "-parse-as-library",
    "-sdk",
    sdk,
    "-target",
    "arm64-apple-ios18.0-simulator",
    "-module-cache-path",
    str(work / "cache"),
]
frameworks = sorted(work.glob("*.xcframework/ios-arm64-simulator/*.framework"))
for framework in frameworks:
    command.extend(["-F", str(framework.parent)])
command.extend(
    [
        str(Path(__file__).with_name("PocketProbe.swift")),
        str(next(work.glob("*.xcframework/ios-arm64-simulator/*.a"))),
        "-Xlinker",
        "-all_load",
        "-lc++",
        "-lsqlite3",
    ]
)
system_frameworks = [
    "Accelerate",
    "AVFoundation",
    "CoreMedia",
    "AudioToolbox",
    "CoreGraphics",
    "CoreImage",
    "CoreVideo",
    "QuartzCore",
    "Metal",
    "OpenGLES",
    "UIKit",
]
for name in [*(framework.stem for framework in frameworks), *system_frameworks]:
    command.extend(["-framework", name])
binary = work / "probe"
subprocess.run([*command, "-o", str(binary)], check=True)
subprocess.run(
    [
        "xcrun",
        "simctl",
        "spawn",
        args.simulator,
        str(binary),
        str(args.model.resolve()),
    ],
    check=True,
)
