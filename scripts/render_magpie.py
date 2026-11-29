"""Render NVIDIA Magpie v2607 on a CUDA workstation. See research/workstation-trials.md."""

import ctypes as ct
import datetime
import os
import platform
import resource
import statistics
import subprocess
import tempfile
from pathlib import Path
from time import perf_counter

import numpy as np
from edge_audio import DATA, ROOT, SITE, encode, read_json, sha256, write_json

MAGPIE = "19806879b16d3f2ccf28fb112b1bcd16a3c7923e"
CODEC = "fc00890b604aa2de298d2641ffc6c5f6caf8c4d7"
LOCALES = {"en": "en-US", "de": "de-DE", "fr": "fr-FR", "es": "es-ES"}
PCM = ct.CFUNCTYPE(ct.c_bool, ct.c_void_p, ct.c_size_t, ct.c_void_p)


def check(status, lib):
    if status:
        raise RuntimeError(lib.magpie_error().decode())


def speak(lib, text, locale):
    parts = []
    first_chunk = None

    @PCM
    def collect(pointer, length, _):
        nonlocal first_chunk
        if length:
            if first_chunk is None:
                first_chunk = perf_counter() - started
            parts.append(ct.string_at(pointer, length))
        return True

    started = perf_counter()
    check(lib.magpie_speak(text.encode(), locale.encode(), collect), lib)
    elapsed = perf_counter() - started
    if not parts:
        raise ValueError("No audio callbacks received")
    return np.frombuffer(b"".join(parts), dtype="<i2"), elapsed, first_chunk


def main():
    sdk = Path(os.environ["MAGPIE_SDK"]).resolve()
    work = DATA / "tasks/magpie"
    work.mkdir(parents=True, exist_ok=True)
    cache = DATA / "models/magpie"
    stack = cache / "nemo-speech/models/nvidia"
    model = stack / "magpie_tts_multilingual_357m" / MAGPIE
    weights = model / "magpie_tts_multilingual_357m.v2607.f16.gguf"
    tokenizer = model / "tokenizer"
    codec = (
        stack
        / "nemo-nano-codec-22khz-1.89kbps-21.5fps"
        / CODEC
        / "nemo_nano_codec_22khz_1.89kbps_21.5fps.decoder.f16.gguf"
    )
    grammars = cache / "tn_configs"
    if not all(path.exists() for path in [weights, codec, tokenizer, grammars]):
        raise RuntimeError(
            "Install the pinned model stack and normalization grammars first"
        )
    subprocess.run(
        [
            "cc",
            "-O2",
            "-shared",
            "-fPIC",
            str(ROOT / "scripts/native/magpie.c"),
            "-o",
            str(work / "magpie.so"),
            "-I",
            str(sdk / "include"),
            "-L",
            str(sdk / "lib"),
            "-Wl,-rpath," + str(sdk / "lib"),
            "-lnemo_speech_tts",
        ],
        check=True,
    )
    lib = ct.CDLL(str(work / "magpie.so"))
    lib.magpie_error.restype = ct.c_char_p
    lib.magpie_open.argtypes = [ct.c_char_p] * 4
    lib.magpie_speak.argtypes = [ct.c_char_p, ct.c_char_p, PCM]
    (SITE / "audio").mkdir(parents=True, exist_ok=True)
    rows = []
    with tempfile.TemporaryFile(mode="w+") as gpu_log:
        monitor = subprocess.Popen(
            [
                "nvidia-smi",
                "--query-compute-apps=pid,used_gpu_memory",
                "--format=csv,noheader,nounits",
                "-lms",
                "100",
            ],
            stdout=gpu_log,
        )
        try:
            start = perf_counter()
            check(
                lib.magpie_open(
                    *(
                        os.fsencode(path)
                        for path in [weights, codec, tokenizer, grammars]
                    )
                ),
                lib,
            )
            load_seconds = perf_counter() - start
            rate = lib.magpie_rate()
            try:
                for prompt in read_json(SITE / "data/corpus.json"):
                    for lang, text in prompt["text"].items():
                        samples, elapsed, first = speak(lib, text, LOCALES[lang])
                        file = f"audio/magpie-{lang}-aria-{prompt['id']}.mp3"
                        dest = SITE / file
                        encode(samples.astype(np.float32) / 32768.0, dest, rate)
                        rows.append(
                            {
                                "engine": "magpie",
                                "prompt": prompt["id"],
                                "lang": lang,
                                "voice": "Aria",
                                "textHash": sha256(text.encode()),
                                "file": file,
                                "duration": round(len(samples) / rate, 6),
                                "seconds": round(elapsed, 6),
                                "firstChunkSeconds": round(first, 6),
                                "sha256": sha256(dest.read_bytes()),
                            }
                        )
                        write_json(SITE / "data/magpie.json", rows)
                        print(dest.name, flush=True)
            finally:
                lib.magpie_close()
        finally:
            monitor.terminate()
            monitor.wait()
        gpu_log.seek(0)
        gpu_mib = [
            int(line.split(",")[1])
            for line in gpu_log
            if line.split(",")[0].strip() == str(os.getpid())
        ]
    device = (
        subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=name,driver_version,memory.total",
                "--format=csv,noheader,nounits",
            ],
            text=True,
        )
        .strip()
        .split(", ")
    )
    elapsed = sum(row["seconds"] for row in rows)
    duration = sum(row["duration"] for row in rows)
    files = [weights, codec, *tokenizer.rglob("*"), *grammars.rglob("*")]
    selected_bytes = sum(path.stat().st_size for path in files if path.is_file())
    evidence = {
        "engine": "magpie",
        "date": datetime.datetime.now(datetime.UTC).date().isoformat(),
        "model": "nvidia/magpie_tts_multilingual_357m",
        "revision": MAGPIE,
        "modelCard": "https://huggingface.co/nvidia/magpie_tts_multilingual_357m/tree/"
        + MAGPIE,
        "codecSource": "https://huggingface.co/nvidia/nemo-nano-codec-22khz-1.89kbps-21.5fps/tree/"
        + CODEC,
        "runtime": "NeMo-Speech.cpp 0.3.0, CUDA, F16 Magpie and F16 NanoCodec",
        "runtimeSource": "https://github.com/NVIDIA/NeMo-Speech.cpp/releases/tag/v0.3.0",
        "hardware": device[0],
        "driver": device[1],
        "deviceMemoryBytes": int(device[2]) * 1024**2,
        "physicalMemoryBytes": os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE"),
        "os": f"{platform.system()} {platform.release()} {platform.machine()}",
        "voice": "Aria",
        "clips": len(rows),
        "initializationSeconds": round(load_seconds, 4),
        "rtfDurationWeighted": round(elapsed / duration, 4),
        "rtfMedianPerClip": round(
            statistics.median(r["seconds"] / r["duration"] for r in rows), 4
        ),
        "firstChunkSeconds": round(
            statistics.median(r["firstChunkSeconds"] for r in rows), 6
        ),
        "audioSeconds": round(duration, 4),
        "synthesisSeconds": round(elapsed, 4),
        "runtimeSnapshotBytes": selected_bytes,
        "totalSelectedAssetBytes": selected_bytes,
        "processPeakRssBytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        * 1024,
        "processGpuSampledPeakBytes": max(gpu_mib) * 1024**2 if gpu_mib else None,
        "clock": "Raw text to final PCM callback return, including first inference; 1 take per cell. First chunk is median time to first nonempty PCM callback. Encoding excluded.",
        "memory": "Process RSS via getrusage. Process GPU allocation sampled every 100 ms via nvidia-smi; total static bytes include full released normalization directory, native model, codec and tokenizer, excluding SDK.",
    }
    write_json(ROOT / "research/trials/magpie.json", evidence)


if __name__ == "__main__":
    main()
