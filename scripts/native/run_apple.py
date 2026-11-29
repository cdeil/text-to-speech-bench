"""Measure a system voice in each language, retaining metrics and discarding the PCM."""

import argparse
import hashlib
import json
import platform
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--simulator", help="Name or UDID of a booted iOS Simulator")
parser.add_argument("--scratch", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
root = Path(__file__).resolve().parents[2]
args.scratch.mkdir(parents=True, exist_ok=True)
sdk = "iphonesimulator" if args.simulator else "macosx"
binary = args.scratch / f"{sdk}-native-probe"
sdkpath = subprocess.check_output(
    ["xcrun", "--sdk", sdk, "--show-sdk-path"], text=True
).strip()
target = (
    ["-target", f"{platform.machine()}-apple-ios18.0-simulator"]
    if args.simulator
    else []
)
subprocess.run(
    [
        "xcrun",
        "--sdk",
        sdk,
        "swiftc",
        "-O",
        *target,
        "-sdk",
        sdkpath,
        "-module-cache-path",
        str(args.scratch / "swift-cache"),
        str(root / "scripts/native/AppleProbe.swift"),
        "-o",
        str(binary),
    ],
    check=True,
)
prefix = ["xcrun", "simctl", "spawn", args.simulator] if args.simulator else []
rows = []
for script in json.loads((root / "site/data/corpus.json").read_text()):
    if script["id"] not in ("radius", "shadow"):
        continue
    for lang, locale in {
        "en": "en-GB",
        "de": "de-DE",
        "fr": "fr-FR",
        "es": "es-ES",
    }.items():
        text = script["text"][lang]
        run = subprocess.run(
            [*prefix, str(binary), locale, text],
            check=False,
            capture_output=True,
            text=True,
            timeout=35,
        )
        result = json.loads(run.stdout.strip().splitlines()[-1])
        result.update(
            prompt=script["id"],
            lang=lang,
            textHash=hashlib.sha256(text.encode()).hexdigest(),
        )
        rows.append(result)
        args.output.write_text(json.dumps(rows, indent=2) + "\n")
        print(lang, script["id"], result["status"], flush=True)
