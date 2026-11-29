"""Serve a loopback mobile test of the multilingual MediaPipe Pocket TTS bundle."""

import argparse
import json
import re
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

PAGE = """<!doctype html><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Pocket TTS in-app trial</title><pre id="log">Starting the speech worker…</pre>
<script type="module">
const device=new URL(location).searchParams.get('device');
async function report(stage, data={}) {
  document.querySelector('#log').textContent=stage;
  await fetch('/results/'+device,{method:'POST',body:JSON.stringify({stage,...data})});
}
await report('page',{ua:navigator.userAgent});
const worker=new Worker('/worker.js',{type:'module'});
worker.onmessage=({data})=>report(data.stage,data);
worker.onerror=e=>report('worker-error',{message:e.message});
worker.postMessage('TRIAL_MODE');
</script>"""

WORKER = """const requests=[
 ['en','marius','Find the brass key beside the blue door.'],
 ['de','juergen','Hinter dem roten Vorhang liegt ein kleiner Würfel.'],
 ['fr','estelle','La petite boussole indique le nord.'],
 ['es','lola','La campana suena cuando sale el sol.']
];
self.onmessage=async({data:mode})=>{
  const started=performance.now();
  const report=(stage,data={})=>postMessage({stage,fromStartMs:Math.round(performance.now()-started),...data});
  try {
    const {FilesetResolver,TextToSpeech}=await import('/sdk/audio_bundle.mjs');
    report('sdk');
    if(mode==='wasm'){
      for(const name of ['audio_wasm_internal.wasm','audio_wasm_module_internal.wasm']){
        const response=await fetch('/sdk/wasm/'+name);
        const bytes=await response.arrayBuffer();
        try{await WebAssembly.compile(bytes);report('binary',{name,ok:true});}
        catch(error){report('binary',{name,ok:false,message:String(error)});}
      }
      report('done');return;
    }
    const url='/model.litertlm';
    let buf;
    if(mode==='direct'){
      report('fetch');
      const response=await fetch(url);
      if(!response.ok)throw Error('Model HTTP '+response.status);
      buf=new Uint8Array(await response.arrayBuffer());
    } else {
      const cache=await caches.open('ttsbench-pocket-mobile-v1');
      if(!await cache.match(url)){
        report('fetch');
        const response=await fetch(url);
        if(!response.ok)throw Error('Model HTTP '+response.status);
        await cache.put(url,response);
      }
      report('stored');
      buf=new Uint8Array(await (await cache.match(url)).arrayBuffer());
    }
    if(buf.length!==760061960)throw Error('Wrong model length');
    report('buffer',{bytes:buf.length});
    const fileset=await FilesetResolver.forAudioTasks(location.origin+'/sdk/wasm',true);
    const tts=await TextToSpeech.createFromOptions(fileset,{baseOptions:{modelAssetBuffer:buf,delegate:'CPU'}});
    const voices=await tts.listVoices();
    report('ready',{voiceCount:voices.length});
    for(const [lang,voice,text] of requests){
      if('TRIAL_LANGUAGE'!=='all' && lang!=='TRIAL_LANGUAGE')continue;
      const start=performance.now();let samples=0,power=0,rate=0,firstMs;
      const stream=await tts.synthesizeStream(text,{voiceId:voice});
      for await(const chunk of stream){
        if(!chunk.samples.length)continue;
        firstMs??=Math.round(performance.now()-start);
        samples+=chunk.samples.length;rate=chunk.sampleRateHz;
        for(const s of chunk.samples)power+=s*s;
      }
      stream.close();
      report('clip',{lang,voice,text,firstMs,totalMs:Math.round(performance.now()-start),
                    samples,rate,rms:Math.sqrt(power/samples)});
    }
    tts.close();
    report('done');
  } catch(error) {report('error',{message:String(error)});}
};"""


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        if path in ("/probe", "/worker.js"):
            page = (
                PAGE.replace("TRIAL_MODE", args.mode)
                if path == "/probe"
                else WORKER.replace("TRIAL_LANGUAGE", args.language)
            )
            data = page.encode()
            self.send_response(200)
            self.send_header(
                "Content-Type", "text/html" if path == "/probe" else "text/javascript"
            )
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if path == "/model.litertlm":
            source = args.model
        elif path.startswith("/sdk/"):
            source = (args.sdk / path.removeprefix("/sdk/")).resolve()
            if not source.is_relative_to(args.sdk.resolve()):
                return self.send_error(404)
        else:
            return self.send_error(404)
        if not source.is_file():
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", self.guess_type(str(source)))
        self.send_header("Content-Length", str(source.stat().st_size))
        self.end_headers()
        with source.open("rb") as stream:
            self.copyfile(stream, self.wfile)

    def do_POST(self):
        match = re.fullmatch(r"/results/([a-z0-9-]+)", self.path)
        length = int(self.headers.get("Content-Length", "0"))
        if not match or not 0 < length < 4096:
            return self.send_error(400)
        with (args.output / (match[1] + ".jsonl")).open("a") as stream:
            stream.write(json.dumps(json.loads(self.rfile.read(length))) + "\n")
        self.send_response(204)
        self.end_headers()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--sdk", type=Path, required=True)
    parser.add_argument(
        "--mode", choices=["cached", "direct", "wasm"], default="cached"
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--language", choices=["all", "en", "de", "fr", "es"], default="all"
    )
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    ThreadingHTTPServer(
        ("127.0.0.1", 5391), partial(Handler, directory=args.output)
    ).serve_forever()
