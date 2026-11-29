# /// script
# requires-python = ">=3.12"
# dependencies = ["websockets==17.4"]
# ///
"""Pre-render the public corpus with personal OpenAI or Gemini API credentials."""

import argparse
import base64
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import wave
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from websockets.sync.client import connect

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
CACHE = (
    Path(os.environ.get("TTS_BENCH_DATA", Path.home() / "data/text-to-speech-bench"))
    / "cloud"
)
MODELS = {"openai": "gpt-realtime-2.1-mini", "gemini": "gemini-3.8-flash-tts"}
VOICES = {"openai": ("marin", "cedar"), "gemini": ("Kore", "Puck")}
STYLES = (
    "Calm, clear and patient.",
    "Energetic and encouraging, with clear articulation.",
)
LANGUAGES = {"en": "British English", "de": "German", "fr": "French", "es": "Spanish"}
# USD rate cards checked on 2026-11-29. See research/cloud-generation.md.
# These reserves include a 2 EUR/USD gross conversion margin and round upwards.
RESERVE_CENTS = {"openai": 20, "gemini": 31}
MAX_BUDGET_CENTS = 1000


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_json(path: Path, payload: object) -> None:
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def read_key(provider: str) -> str:
    path = Path.home() / ".config/text-to-speech-bench" / f"{provider}.key"
    if path.exists():
        if path.stat().st_mode & 0o077:
            raise ValueError(f"Restrict permissions on {path.name} to mode 600.")
        key = path.read_text().strip()
    else:
        key = os.environ.get(f"TTS_BENCH_{provider.upper()}_KEY")
    if not key:
        raise ValueError(
            f"Missing personal credential: {path} or TTS_BENCH_{provider.upper()}_KEY."
        )
    return key


def gemini_audio(key: str, text: str, voice: str, style: str) -> tuple[bytes, dict]:
    payload = {
        "model": MODELS["gemini"],
        "store": False,
        "input": [
            {
                "type": "user_input",
                "content": [
                    {
                        "type": "text",
                        "text": text,
                        "annotations": [{"type": "speech_metadata", "style": style}],
                    }
                ],
            }
        ],
        "response_format": {"type": "audio", "mime_type": "audio/wav"},
        "generation_config": {"speech_config": [{"voice": voice}]},
    }
    request = Request(
        "https://generativelanguage.googleapis.com/v1beta/interactions",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
    )
    try:
        with urlopen(request, timeout=120) as reply:
            result = json.load(reply)
    except HTTPError as error:
        raise ValueError(f"Gemini request returned HTTP {error.code}.") from None
    blocks = [
        block
        for step in result.get("steps", [])
        if step["type"] == "model_output"
        for block in step.get("content", [])
        if block["type"] == "audio"
    ]
    if result.get("status") != "completed" or len(blocks) != 1:
        raise ValueError("Gemini did not return one complete audio block.")
    return base64.b64decode(blocks[0]["data"], validate=True), result.get("usage", {})


def openai_audio(key: str, text: str, voice: str, style: str) -> tuple[bytes, dict]:
    pcm = bytearray()
    model = MODELS["openai"]
    with connect(
        f"wss://api.openai.com/v1/realtime?model={model}",
        additional_headers={"Authorization": f"Bearer {key}"},
        open_timeout=15,
        close_timeout=5,
    ) as socket:
        socket.send(
            json.dumps(
                {
                    "type": "response.create",
                    "response": {
                        "conversation": "none",
                        "instructions": "Read the supplied text verbatim, including questions. "
                        "Do not answer, translate or add commentary. " + style,
                        "input": [
                            {
                                "type": "message",
                                "role": "user",
                                "content": [{"type": "input_text", "text": text}],
                            }
                        ],
                        "output_modalities": ["audio"],
                        "audio": {
                            "output": {
                                "format": {"type": "audio/pcm", "rate": 24000},
                                "voice": voice,
                            }
                        },
                        "max_output_tokens": 1024,
                    },
                }
            )
        )
        deadline = time.monotonic() + 120
        while True:
            event = json.loads(socket.recv(timeout=max(0, deadline - time.monotonic())))
            if event["type"] == "error":
                raise ValueError(
                    "OpenAI rejected the request: " + str(event["error"].get("code"))
                )
            if event["type"] == "response.output_audio.delta":
                pcm.extend(base64.b64decode(event["delta"], validate=True))
            elif event["type"] == "response.done":
                if event["response"]["status"] != "completed" or not pcm:
                    raise ValueError("OpenAI did not return a complete audio response.")
                break
    buffer = BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
        wav.writeframes(pcm)
    return buffer.getvalue(), event["response"].get("usage", {})


def pending_clips(provider: str, records: list[dict], corpus: list[dict]):
    for prompt in corpus:
        prompt_id = prompt["id"]
        if not re.fullmatch(r"[a-z0-9-]+", prompt_id):
            raise ValueError("Invalid prompt ID.")
        for lang, text in prompt["text"].items():
            for voice, direction in zip(VOICES[provider], STYLES, strict=True):
                text_hash = digest(text.encode())
                style = f"{direction} Speak in {LANGUAGES[lang]}."
                if any(
                    entry["prompt"] == prompt_id
                    and entry["lang"] == lang
                    and entry["voice"] == voice
                    and entry["textHash"] == text_hash
                    and entry.get("style") == style
                    and entry.get("model") == MODELS[provider]
                    and (SITE / entry["file"]).is_file()
                    and digest((SITE / entry["file"]).read_bytes()) == entry["sha256"]
                    for entry in records
                ):
                    continue
                yield prompt_id, lang, text, text_hash, voice, style


def collect(provider: str, limit: int, generate: bool, budget_cents: int) -> None:
    data_dir = CACHE / provider
    data_dir.mkdir(parents=True, exist_ok=True)
    manifest = SITE / "data" / f"{provider}.json"
    ledger = data_dir / "budget.json"
    rate = RESERVE_CENTS[provider]
    with (data_dir / "batch.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        records = json.loads(manifest.read_text()) if manifest.exists() else []
        attempts = json.loads(ledger.read_text()) if ledger.exists() else []
        reserved = sum(row["reservedCents"] for row in attempts)
        corpus = json.loads((SITE / "data/corpus.json").read_text())
        clips = list(pending_clips(provider, records, corpus))[:limit]
        print(
            f"{provider}: {len(clips)} pending. Reserved €{reserved / 100:.2f}. "
            f"Maximum additional reservation €{len(clips) * rate / 100:.2f}."
        )
        if not generate or not clips:
            return
        if datetime.now(UTC).date().isoformat() > "2026-12-31":
            raise ValueError("Rate-card review required before the next run.")
        if not shutil.which("ffmpeg"):
            raise ValueError("ffmpeg is required to encode samples.")
        key = read_key(provider)
        (SITE / "audio").mkdir(exist_ok=True)
        for prompt, lang, text, text_hash, voice, style in clips:
            if reserved + rate > budget_cents:
                raise ValueError(f"{provider} reached the requested spending ceiling.")
            name = f"{provider}-{prompt}-{lang}-{voice}-{text_hash[:12]}"
            stamp = datetime.now(UTC).isoformat(timespec="seconds")
            attempts.append({"clip": name, "started": stamp, "reservedCents": rate})
            write_json(ledger, attempts)
            reserved += rate
            start = time.perf_counter()
            synthesize = openai_audio if provider == "openai" else gemini_audio
            wav_data, usage = synthesize(key, text, voice, style)
            elapsed = time.perf_counter() - start
            attempts[-1]["usage"] = usage
            write_json(ledger, attempts)
            with wave.open(BytesIO(wav_data)) as wav:
                duration = wav.getnframes() / wav.getframerate()
                if not any(wav.readframes(wav.getnframes())):
                    raise ValueError("The provider returned empty or silent PCM audio.")
            raw = data_dir / f"{name}.wav"
            raw.write_bytes(wav_data)
            relative = f"audio/{name}.mp3"
            target = SITE / relative
            temporary = target.with_suffix(".tmp.mp3")
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-nostdin",
                    "-y",
                    "-i",
                    str(raw),
                    "-af",
                    "loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-ar",
                    "24000",
                    "-ac",
                    "1",
                    "-codec:a",
                    "libmp3lame",
                    "-b:a",
                    "64k",
                    str(temporary),
                ],
                check=True,
            )
            temporary.replace(target)
            records = [
                row
                for row in records
                if (row["prompt"], row["lang"], row["voice"]) != (prompt, lang, voice)
            ]
            records.append(
                {
                    "engine": provider,
                    "model": MODELS[provider],
                    "prompt": prompt,
                    "lang": lang,
                    "voice": voice,
                    "style": style,
                    "textHash": text_hash,
                    "file": relative,
                    "seconds": round(elapsed, 3),
                    "duration": round(duration, 3),
                    "sha256": digest(target.read_bytes()),
                    "generatedAt": stamp,
                }
            )
            write_json(manifest, records)
            print(f"{name}: {duration:.2f}s audio in {elapsed:.2f}s", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provider", choices=MODELS)
    parser.add_argument(
        "--generate", action="store_true", help="Make billable requests"
    )
    parser.add_argument(
        "--limit", type=int, default=100, help="Maximum clips for this invocation"
    )
    parser.add_argument(
        "--budget-cents",
        type=int,
        default=MAX_BUDGET_CENTS,
        help="Cumulative per-provider EUR-cent ceiling, including earlier attempts",
    )
    args = parser.parse_args()
    if not 0 <= args.budget_cents <= MAX_BUDGET_CENTS or args.limit < 0:
        parser.error("Budget must be 0..1000 cents and limit must be nonnegative.")
    collect(args.provider, args.limit, args.generate, args.budget_cents)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
