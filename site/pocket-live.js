// The page and its module worker share pinned asset URLs. Only the worker imports MediaPipe.
const REVISION = "00c866f2397788f514ab6bbcb931be22afc3b58f";
const MODEL = `https://huggingface.co/litert-community/pocket-tts/resolve/${REVISION}/pocket_tts_int8.litertlm`;
const SDK = "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-audio@1.2.3";
const SIZE = 760061960;
const CACHE = `voice-bench-pocket-${REVISION}`;
const LOCALES = {
  en: { tag: "en-US", voice: "marius", text: "Find the brass key beside the blue door." },
  de: {
    tag: "de-DE",
    voice: "juergen",
    text: "Hinter dem roten Vorhang liegt ein kleiner Würfel.",
  },
  fr: { tag: "fr-FR", voice: "estelle", text: "La petite boussole indique le nord." },
  es: { tag: "es-ES", voice: "lola", text: "La campana suena cuando sale el sol." },
};

async function fetchModel(keep, notify) {
  let cache;
  try {
    cache = await globalThis.caches?.open(CACHE);
  } catch {
    /* Storage is optional. */
  }
  const cached = await cache?.match(MODEL);
  if (cached) {
    const bytes = new Uint8Array(await cached.arrayBuffer());
    if (bytes.length === SIZE) return { bytes, saved: true };
    await cache.delete(MODEL);
  }
  const response = await fetch(MODEL, { credentials: "omit" });
  if (!response.ok || !response.body) throw new Error(`Model download failed (HTTP ${response.status}).`);
  // Pass the native response to Cache Storage; private windows can have a smaller quota.
  // If persistence fails, the same fetch can still run in memory without a second transfer.
  const storage = await navigator.storage?.estimate?.().catch(() => undefined);
  const sufficientSpace = !storage?.quota || storage.quota - (storage.usage || 0) >= SIZE;
  const saving =
    keep && cache && sufficientSpace
      ? cache.put(MODEL, response.clone()).then(
          () => true,
          () => false,
        )
      : false;
  const bytes = new Uint8Array(SIZE);
  const reader = response.body.getReader();
  let received = 0,
    last = -1;
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    if (received + value.length > SIZE) throw new Error("Unexpected model size.");
    bytes.set(value, received);
    received += value.length;
    const percent = Math.floor((100 * received) / SIZE);
    if (percent !== last) notify(percent);
    last = percent;
  }
  const saved = await saving;
  if (received !== SIZE) {
    if (saved) await cache.delete(MODEL);
    throw new Error("Incomplete model download.");
  }
  return { bytes, saved };
}

function startWorker() {
  let engine, stream, stopped;
  self.onmessage = async ({ data }) => {
    if (data.action === "stop") {
      stopped = true;
      stream?.cancel();
      return;
    }
    try {
      if (data.action === "load") {
        const { FilesetResolver, TextToSpeech } = await import(`${SDK}/audio_bundle.mjs`);
        const wasm = await FilesetResolver.forAudioTasks(`${SDK}/wasm`, true);
        const { bytes, saved } = await fetchModel(data.keep, (percent) =>
          self.postMessage({ type: "progress", percent }),
        );
        self.postMessage({ type: "starting" });
        engine = await TextToSpeech.createFromOptions(wasm, {
          baseOptions: { modelAssetBuffer: bytes, delegate: "CPU" },
        });
        self.postMessage({ type: "ready", voices: await engine.listVoices(), saved });
      } else if (data.action === "speak") {
        stopped = false;
        const start = performance.now();
        let first,
          count = 0,
          rate = 0;
        stream = await engine.synthesizeStream(data.text, { voiceId: data.voice });
        try {
          for await (const chunk of stream) {
            if (stopped) break;
            if (!chunk.samples.length) continue;
            first ??= performance.now() - start;
            count += chunk.samples.length;
            rate = chunk.sampleRateHz;
            // Copy just this chunk: the upstream view can point into the shared WASM heap.
            const samples = chunk.samples.slice();
            self.postMessage({ type: "audio", samples, rate }, [samples.buffer]);
          }
        } finally {
          stream.close();
          stream = null;
        }
        if (!count && !stopped) throw new Error("The model returned empty audio.");
        self.postMessage({
          type: "done",
          stopped,
          first,
          elapsed: performance.now() - start,
          duration: count / rate,
        });
      }
    } catch (error) {
      if (data.action === "speak" && stopped) self.postMessage({ type: "done", stopped: true });
      else self.postMessage({ type: "error", message: String(error.message || error) });
    }
  };
}

function startPage() {
  const $ = (id) => document.getElementById(id);
  const sources = new Set();
  const drafts = {};
  let worker,
    context,
    voices = [],
    phase = "empty",
    playAt = 0,
    muted = false,
    activeLanguage = "en";

  function update() {
    $("load").hidden = phase !== "empty";
    $("unload").hidden = phase === "empty";
    $("unload").textContent = phase === "loading" ? "Cancel load" : "Unload model";
    $("keep").disabled = phase !== "empty";
    $("speak").disabled = phase !== "ready" || !$("utterance").value.trim() || !$("voice").value;
    $("stop").disabled = muted || (phase !== "speaking" && sources.size === 0);
    $("forget").disabled = phase !== "empty";
    $("language").disabled = $("voice").disabled = phase === "speaking";
  }
  async function showStorage() {
    try {
      const saved =
        typeof caches !== "undefined" &&
        (await caches.has(CACHE)) &&
        !!(await (await caches.open(CACHE)).match(MODEL));
      $("forget").hidden = !saved;
      $("load").textContent = saved ? "Load saved model" : "Download and load model";
      if (typeof caches === "undefined") $("keep").checked = false;
    } catch {
      $("keep").checked = false;
    }
  }
  function changeLanguage() {
    const locale = LOCALES[$("language").value];
    $("utterance").lang = locale.tag;
    $("utterance").value = drafts[$("language").value] ?? locale.text;
    const candidates = voices.length
      ? voices.filter((v) => v.locale === locale.tag).map((v) => v.voiceId)
      : [locale.voice];
    $("voice").replaceChildren(
      ...candidates.map((id) => new Option(id[0].toUpperCase() + id.slice(1), id)),
    );
    if (candidates.includes(locale.voice)) $("voice").value = locale.voice;
    update();
  }
  function stopAudio() {
    for (const source of sources) source.stop();
    sources.clear();
    playAt = 0;
  }
  function unload(note) {
    worker?.terminate();
    worker = null;
    stopAudio();
    context?.close().catch(() => {});
    context = null;
    voices = [];
    phase = "empty";
    muted = false;
    $("progress").hidden = true;
    $("status").textContent = note;
    $("timing").textContent = "";
    drafts[activeLanguage] = $("utterance").value;
    changeLanguage();
    void showStorage();
  }
  function audioChunk(samples, rate) {
    if (muted || !context) return;
    const buffer = context.createBuffer(1, samples.length, rate);
    buffer.copyToChannel(samples, 0);
    const source = context.createBufferSource();
    source.buffer = buffer;
    source.connect(context.destination);
    playAt = Math.max(context.currentTime + 0.015, playAt);
    source.start(playAt);
    playAt += buffer.duration;
    sources.add(source);
    source.onended = () => {
      sources.delete(source);
      source.disconnect();
      update();
    };
  }
  function onMessage({ data }) {
    if (data.type === "progress") {
      $("progress").hidden = false;
      $("progress").value = data.percent;
      $("status").textContent = `Downloading model · ${data.percent}%`;
    } else if (data.type === "starting") {
      $("progress").hidden = true;
      $("status").textContent = "Starting the local speech engine…";
    } else if (data.type === "ready") {
      voices = data.voices;
      phase = "ready";
      $("status").textContent = data.saved
        ? "Ready on this device. Model saved for reuse."
        : $("keep").checked
          ? "Ready on this device. Storage was unavailable; the model is in memory for this visit."
          : "Ready on this device for this visit.";
      drafts[activeLanguage] = $("utterance").value;
      changeLanguage();
      void showStorage();
    } else if (data.type === "audio") {
      audioChunk(data.samples, data.rate);
    } else if (data.type === "done") {
      phase = "ready";
      $("timing").textContent =
        data.stopped || muted
          ? "Stopped."
          : `First PCM ${Math.round(data.first)} ms · full clip ${Math.round(data.elapsed)} ms · ${data.duration.toFixed(2)} s of speech`;
    } else if (data.type === "error") {
      unload(`Could not run Pocket TTS. ${data.message}`);
    }
    update();
  }
  $("language").onchange = () => {
    drafts[activeLanguage] = $("utterance").value;
    activeLanguage = $("language").value;
    changeLanguage();
  };
  $("utterance").oninput = update;
  $("load").onclick = () => {
    phase = "loading";
    $("status").textContent = "Loading runtime and checking local storage…";
    update();
    try {
      worker = new Worker(new URL(import.meta.url), { type: "module" });
      worker.onmessage = onMessage;
      worker.onerror = (error) =>
        unload(`Browser worker failed. ${error.message || "The browser may have run out of memory."}`);
      worker.postMessage({ action: "load", keep: $("keep").checked });
    } catch (error) {
      unload(`Cannot start the browser worker. ${error.message}`);
    }
  };
  $("unload").onclick = () => unload("Model unloaded.");
  $("forget").onclick = async () => {
    try {
      await caches.delete(CACHE);
      await showStorage();
      $("status").textContent = "Saved model deleted.";
    } catch (error) {
      $("status").textContent = `Could not delete the saved model. ${error.message}`;
    }
  };
  $("speak").onclick = async () => {
    stopAudio();
    phase = "speaking";
    muted = false;
    $("timing").textContent = "Generating speech…";
    update();
    const target = worker;
    try {
      context ??= new AudioContext();
      await context.resume();
      if (target !== worker) return;
      if (muted) {
        phase = "ready";
        update();
        return;
      }
      worker.postMessage({
        action: "speak",
        text: $("utterance").value.trim(),
        voice: $("voice").value,
      });
    } catch (error) {
      if (target === worker) unload(`Audio playback failed. ${error.message}`);
    }
  };
  $("stop").onclick = () => {
    muted = true;
    stopAudio();
    if (phase === "speaking") worker.postMessage({ action: "stop" });
    $("timing").textContent = "Stopped.";
    update();
  };
  changeLanguage();
  // (func (param v128 v128) (result v128) (i8x16.relaxed_swizzle (local.get 0) (local.get 1)))
  const simdProbe = Uint8Array.from(atob("AGFzbQEAAAABBwFgAnt7AXsDAgEACgsBCQAgACAB/YACCw=="), (byte) =>
    byte.charCodeAt(0),
  );
  if (typeof Worker === "undefined" || !globalThis.WebAssembly?.validate(simdProbe)) {
    $("load").disabled = true;
    $("fallback").hidden = false;
    $("keep").disabled = true;
    $("status").textContent =
      "This browser lacks the worker or WebAssembly relaxed SIMD support that MediaPipe 1.2.3 requires. The listening bench has recordings for these languages.";
  }
  void showStorage();
}

if (typeof document === "undefined") startWorker();
else startPage();
