"""Serve the built Kitten worker and its pinned local graphs for simulator trials."""

import argparse
import json
import re
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
PAGE = """<!doctype html><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Browser voice trial</title>
<button style="font-size:2rem;padding:2rem" id="speech">Test local Web Speech</button>
<pre id="status"></pre><script type="module">
const device = new URLSearchParams(location.search).get('device');
const corpus = await (await fetch('/data/corpus.json')).json();
const catalog = await (await fetch('/data/kitten-inputs.json')).json();
const words = corpus.find(x => x.id === 'radius').text;
const log = async row => {
  document.getElementById('status').textContent = JSON.stringify(row);
  await fetch('/results/'+device, {method:'POST', body:JSON.stringify(row)});
};
const voices = () => globalThis.speechSynthesis?.getVoices() ?? [];
await log({kind:'browser', ua:navigator.userAgent, secure:isSecureContext});
const locales = ['en','de','fr','es'];
function inventory() {
  return Object.fromEntries(locales.map(l=>[l,voices().filter(v=>v.localService && v.lang.toLowerCase().startsWith(l)).length]));
}
document.getElementById('speech').onclick = () => {
  const available = inventory();
  log({kind:'web-inventory-tap',localCounts:available});
  for (const lang of locales) {
    const voice = voices().find(v=>v.localService && v.lang.toLowerCase().startsWith(lang));
    if (!voice) continue;
    const utterance = new SpeechSynthesisUtterance(words[lang]);
    utterance.voice = voice;
    utterance.lang = voice.lang;
    utterance.volume = 0;
    const base = performance.now();
    let start;
    utterance.onstart = () => { start = performance.now(); };
    utterance.onend = () => log({kind:'web-speech',lang,voice:voice.name,
      started:start!==undefined,elapsedMs:Math.round(performance.now()-base)});
    utterance.onerror = event => log({kind:'web-error',lang,code:event.error});
    speechSynthesis.speak(utterance);
  }
};
const worker = new Worker('/neural-worker.js',{type:'module'});
function render(input) {
  return new Promise((resolve,reject)=>{
    const watch = setTimeout(()=>reject(new Error('timeout')),60000);
    worker.onerror = e => {clearTimeout(watch);reject(new Error(e.message||'worker failure'));};
    worker.onmessage = ({data}) => {
      if (data.status) return;
      clearTimeout(watch);
      if(data.error) reject(new Error(data.error)); else resolve(data);
    };
    worker.postMessage(input);
  });
}
try {
  for (const lang of locales) {
    const {voice} = catalog.records.find(x=>x.lang === lang && x.prompt==='shadow');
    for (const phase of ['load','warm']) {
      const begin=performance.now();
      const result=await render({lang,voice,prompt:'shadow'});
      let peak=0;
      for(const value of result.pcm) peak=Math.max(peak,Math.abs(value));
      await log({kind:'kitten',lang,voice,phase,source:result.source,
        bufferMs:Math.round(performance.now()-begin),inferenceMs:Math.round(result.elapsed),
        rate:result.rate,frames:result.pcm.length,peak:Number(peak.toFixed(4))});
    }
  }
} catch(e) {await log({kind:'kitten-error',reason:e.message});}
finally {worker.terminate();await log({kind:'web-inventory',localCounts:inventory()});}
</script>"""


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        route = urlsplit(self.path).path
        if route == "/probe":
            data, mime = PAGE.encode(), "text/html; charset=utf-8"
        elif route == "/data/kitten-inputs.json":
            catalog = json.loads((ROOT / "dist/data/kitten-inputs.json").read_text())
            for language, model in catalog["models"].items():
                model["url"] = f"/graph/{language}"
            data, mime = json.dumps(catalog).encode(), "application/json"
        elif re.fullmatch(r"/graph/(en|de|fr|es)", route):
            data = (args.models / f"kitten_tts_2_pico_{route[-2:]}.onnx").read_bytes()
            mime = "application/octet-stream"
        else:
            return super().do_GET()
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        match = re.fullmatch(r"/results/([a-z0-9-]+)", self.path)
        length = int(self.headers.get("Content-Length", "0"))
        if not match or not 0 < length < 4096:
            return self.send_error(400)
        record = json.loads(self.rfile.read(length))
        with (args.output / (match[1] + ".jsonl")).open("a") as stream:
            stream.write(json.dumps(record) + "\n")
        self.send_response(204)
        self.end_headers()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--port", type=int, default=5391)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    ThreadingHTTPServer(
        ("127.0.0.1", args.port),
        lambda *parameters: Handler(*parameters, directory=ROOT / "dist"),
    ).serve_forever()
