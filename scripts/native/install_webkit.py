"""Install the synthetic WKWebView probe on a booted iOS Simulator."""

import argparse
import platform
import plistlib
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("simulator")
parser.add_argument("--scratch", type=Path, required=True)
args = parser.parse_args()
sdk = subprocess.check_output(
    ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-path"], text=True
).strip()
bundle = args.scratch / "NativeVoiceProbe.app"
bundle.mkdir(parents=True, exist_ok=True)
bundle_id = "dev.ttsbench.WebKitProbe"
(bundle / "Info.plist").write_bytes(
    plistlib.dumps(
        {
            "CFBundleIdentifier": bundle_id,
            "CFBundleName": "NativeVoiceProbe",
            "CFBundleExecutable": "NativeVoiceProbe",
            "CFBundleVersion": "1",
            "CFBundlePackageType": "APPL",
            "CFBundleShortVersionString": "1.0",
            "LSRequiresIPhoneOS": True,
            "MinimumOSVersion": "18.0",
            "UIDeviceFamily": [1, 2],
            "UIApplicationSceneManifest": {
                "UIApplicationSupportsMultipleScenes": False,
                "UISceneConfigurations": {},
            },
            "UILaunchScreen": {},
            "NSAppTransportSecurity": {"NSAllowsLocalNetworking": True},
        }
    )
)
subprocess.run(
    [
        "xcrun",
        "--sdk",
        "iphonesimulator",
        "swiftc",
        "-O",
        "-parse-as-library",
        "-sdk",
        sdk,
        "-target",
        f"{platform.machine()}-apple-ios18.0-simulator",
        "-module-cache-path",
        str(args.scratch / "swift-cache"),
        str(Path(__file__).with_name("WebKitProbe.swift")),
        "-o",
        str(bundle / "NativeVoiceProbe"),
    ],
    check=True,
)
subprocess.run(["codesign", "--force", "--sign", "-", str(bundle)], check=True)
subprocess.run(["xcrun", "simctl", "install", args.simulator, str(bundle)], check=True)
subprocess.run(["xcrun", "simctl", "launch", args.simulator, bundle_id], check=True)
