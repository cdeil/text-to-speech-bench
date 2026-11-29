// All model execution happens in this worker. Requests to the model host only fetch fixed weights.
import * as ort from "./runtime/ort.wasm.min.mjs";

ort.env.wasm.numThreads = 1;
ort.env.wasm.wasmPaths = new URL("./runtime/", self.location.href).href;
let current;
let session;
let catalog;

async function getGraph(model) {
  let cache;
  try {
    cache = await caches.open("voice-bench-graphs-v1");
  } catch {
    /* Storage is optional. */
  }
  let response = await cache?.match(model.url);
  const cached = Boolean(response);
  if (!response) response = await fetch(model.url, { credentials: "omit", referrerPolicy: "no-referrer" });
  if (!response.ok) throw new Error("The language model could not be downloaded.");
  const buffer = await response.arrayBuffer();
  const sum = Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", buffer)), (b) =>
    b.toString(16).padStart(2, "0"),
  ).join("");
  if (buffer.byteLength !== model.bytes || sum !== model.sha256) {
    await cache?.delete(model.url);
    throw new Error("Model integrity check failed. Please try again.");
  }
  if (!cached) {
    try {
      await cache?.put(model.url, new Response(buffer));
    } catch {
      /* Private and low-storage modes can still run from memory. */
    }
  }
  return { buffer, cached };
}

self.onmessage = async ({ data: { lang, voice, prompt } }) => {
  try {
    catalog ??= await (await fetch("./data/kitten-inputs.json")).json();
    const record = catalog.records.find(
      (row) => row.lang === lang && row.voice === voice && row.prompt === prompt,
    );
    if (!record) throw new Error("This script has no prepared model inputs.");
    let source = "warm session";
    if (current !== lang || !session) {
      if (session) await session.release();
      session = undefined;
      current = undefined;
      self.postMessage({ status: "Loading and checking the language model…" });
      const graph = await getGraph(catalog.models[lang]);
      source = graph.cached ? "cached weights" : "fetched weights";
      session = await ort.InferenceSession.create(new Uint8Array(graph.buffer), {
        executionProviders: ["wasm"],
      });
      current = lang;
    }
    self.postMessage({ status: "Synthesising on this device…" });
    const buffers = [];
    const start = performance.now();
    for (const part of record.chunks) {
      const feeds = {
        input_ids: new ort.Tensor("int64", BigInt64Array.from(part.ids, BigInt), [1, part.ids.length]),
        style: new ort.Tensor("float32", Float32Array.from(part.style), [1, part.style.length]),
        speed: new ort.Tensor("float32", Float32Array.of(part.speed), [1]),
      };
      const out = await session.run(feeds);
      const raw = out.waveform.data;
      const durations = Array.from(out.durations.data, Number);
      const hop = Math.round(
        raw.length /
          Math.max(
            1,
            durations.reduce((a, b) => a + b, 0),
          ),
      );
      const pcm = Float32Array.from(
        raw.subarray(0, Math.max(1, raw.length - Math.max(0, durations.at(-1) - 1) * hop)),
        (v) => Math.max(-1, Math.min(1, v)),
      );
      for (let i = 0; i < Math.min(120, pcm.length >> 1); i++) {
        pcm[i] *= i / 120;
        pcm[pcm.length - i - 1] *= i / 120;
      }
      buffers.push(pcm);
      Object.values(out).forEach((t) => t.dispose());
      Object.values(feeds).forEach((t) => t.dispose());
    }
    const elapsed = performance.now() - start;
    const joined = new Float32Array(buffers.reduce((total, b) => total + b.length, 0));
    let offset = 0;
    for (const b of buffers) {
      joined.set(b, offset);
      offset += b.length;
    }
    self.postMessage({ pcm: joined, rate: catalog.rate, elapsed, source }, [joined.buffer]);
  } catch (err) {
    self.postMessage({ error: err.message || "This browser could not run the model." });
  }
};
