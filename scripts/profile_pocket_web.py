# /// script
# requires-python = ">=3.12"
# dependencies = ["playwright==1.65.2"]
# ///
"""Exercise the published DOM and actual PCM of the four-language Pocket browser demo.

Run with uv run --script scripts/profile_pocket_web.py. Chrome must be installed.
For WebKit use --browser webkit with Playwright's matching WebKit installed.
A compatible browser downloads ~782 MB; the temporary browser context is released on exit.
"""

import argparse
import functools
import json
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parents[1] / "site"
SENTENCES = {
    "en": "Follow the paper boat around the quiet bend.",
    "de": "Wir legen einen bunten Stein neben die Laterne.",
    "fr": "Le vent soulève la dernière feuille du cahier.",
    "es": "Sobre la mesa hay una taza de color verde.",
}
# Observe output at the real worker boundary and let the normal UI handle playback.
OBSERVE = """window.trial = { clips: [], samples: 0, energy: 0 };
window.Worker = class extends Worker {
  constructor(...args) {
    super(...args);
    this.addEventListener('message', ({data}) => {
      if (data.type === 'audio') {
        window.trial.samples += data.samples.length;
        for (const value of data.samples) window.trial.energy += value * value;
      } else if (data.type === 'done' && !data.stopped) {
        window.trial.clips.push({...data, samples: window.trial.samples,
            rms: Math.sqrt(window.trial.energy / window.trial.samples)});
        window.trial.samples = window.trial.energy = 0;
      }
    });
  }
};"""


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, _format, *args):
        pass


def profile(browser_name):
    handler = functools.partial(Handler, directory=SITE)
    with (
        ThreadingHTTPServer(("127.0.0.1", 0), handler) as server,
        sync_playwright() as playwright,
    ):
        threading.Thread(target=server.serve_forever, daemon=True).start()
        # A normal disk profile exercises the persistent model cache. Private contexts have different quotas.
        scratch = (
            Path(
                os.environ.get("TTS_BENCH_DATA", "~/data/text-to-speech-bench")
            ).expanduser()
            / "tasks/pocket-web"
        )
        scratch.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix="profile-", dir=scratch) as directory:
            runtime = (
                playwright.webkit if browser_name == "webkit" else playwright.chromium
            )
            launch_options = {} if browser_name == "webkit" else {"channel": "chrome"}
            context = runtime.launch_persistent_context(
                directory, headless=True, **launch_options
            )
            try:
                return exercise(context, browser_name, server.server_port)
            finally:
                context.close()
                server.shutdown()


def exercise(context, browser_name, port):
    context.add_init_script(OBSERVE)
    requests = []
    context.on("request", lambda req: requests.append((req.method, req.url)))
    page = context.new_page()
    origin = f"http://127.0.0.1:{port}"
    page.goto(f"{origin}/pocket-live.html")
    load = page.locator("#load")
    assert all(url.startswith(origin) for _, url in requests), (
        "External transfer before opt-in"
    )
    result = {"browser": browser_name, "version": context.browser.version, "clips": []}
    if load.is_disabled():
        result["unsupported"] = page.locator("#status").inner_text()
        return result
    started = page.evaluate("performance.now()")
    load.click()
    page.wait_for_function(
        "document.querySelector('#speak').disabled === false || !document.querySelector('#load').hidden",
        timeout=240_000,
    )
    assert page.locator("#speak").is_enabled(), page.locator("#status").inner_text()
    result["loadMs"] = page.evaluate("performance.now()") - started
    for i, (lang, text) in enumerate(SENTENCES.items()):
        page.select_option("#language", lang)
        voice = page.locator("#voice").input_value()
        page.fill("#utterance", text)
        page.click("#speak")
        page.wait_for_function(
            "n => window.trial.clips.length === n || !document.querySelector('#load').hidden",
            arg=i + 1,
            timeout=120_000,
        )
        assert len(page.evaluate("window.trial.clips")) == i + 1, page.locator(
            "#status"
        ).inner_text()
        clip = page.evaluate("window.trial.clips.at(-1)")
        assert 0 < clip["first"] <= clip["elapsed"] and clip["rms"] > 0.0001
        assert abs(clip["duration"] * 24_000 - clip["samples"]) < 1
        result["clips"].append({"lang": lang, "voice": voice, "text": text, **clip})
    assert all(method == "GET" for method, _ in requests), "Unexpected outgoing request"
    page.click("#unload")
    page.wait_for_function(
        "document.querySelector('#load').textContent === 'Load saved model'"
    )
    before_reload = sum("pocket_tts_int8.litertlm" in url for _, url in requests)
    page.click("#load")
    page.wait_for_function("!document.querySelector('#speak').disabled", timeout=90_000)
    assert before_reload == sum(
        "pocket_tts_int8.litertlm" in url for _, url in requests
    ), "Saved model was downloaded again"
    page.click("#unload")
    page.click("#forget")
    page.wait_for_function("document.querySelector('#forget').hidden")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", choices=("chrome", "webkit"), default="chrome")
    print(
        json.dumps(profile(parser.parse_args().browser), ensure_ascii=False, indent=2)
    )
