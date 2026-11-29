import { recordKey } from "./metrics.js";
import { engines, roles } from "./field.js";

import { setupComparison } from "./compare.js";

const $ = (id) => document.getElementById(id);
function node(tag, text, cls) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (cls) el.className = cls;
  return el;
}
function button(text, action, cls) {
  const b = node("button", text, cls);
  b.type = "button";
  b.onclick = action;
  return b;
}
function select(label, choices, value, change) {
  const wrap = node("label", label);
  const el = node("select");
  el.setAttribute("aria-label", label);
  for (const [id, name] of choices) el.add(new Option(name, id));
  el.value = value;
  el.onchange = () => change(el.value);
  wrap.append(el);
  return wrap;
}
async function json(path) {
  const r = await fetch(path);
  if (!r.ok) throw new Error("Unable to load " + path);
  return r.json();
}
const languages = { en: "English", de: "German", fr: "French", es: "Spanish" };
const slots = [
  { engine: "qwen", voice: "Mira" },
  { engine: "kitten", voice: "" },
];
let lang = "en",
  caseId = "radius",
  blind = false,
  active = -1,
  serial = 0,
  corpus = [],
  records = [],
  transcripts = new Map(),
  worker,
  context,
  sound,
  speech,
  audio,
  timer;
let speakingLocal = false;
let generating = false;
const synth = window.speechSynthesis;
function prompt() {
  return corpus.find((p) => p.id === caseId);
}
function rows(engine) {
  return records.filter((r) => r.engine === engine && r.lang === lang && r.prompt === caseId);
}
function clip(slot) {
  return rows(slot.engine).find((r) => r.voice === slot.voice);
}
function options(engine) {
  if (engine === "local")
    return (synth?.getVoices() || [])
      .filter((v) => v.localService && v.lang.toLowerCase().split(/[-_]/)[0] === lang)
      .map((v) => [v.voiceURI, v.name + " · " + v.lang]);
  return rows(engine === "neural" ? "kitten" : engine).map((r) => [r.voice, r.voice]);
}
function ensureVoice(slot) {
  if (!["local", "neural"].includes(slot.engine) && !rows(slot.engine).length) slot.engine = "qwen";
  const list = options(slot.engine);
  if (!list.some(([id]) => id === slot.voice)) slot.voice = list[0]?.[0] || "";
}
function status(i, msg) {
  const el = $("status-" + i);
  if (el) el.textContent = msg;
}
function reset(terminate = false) {
  serial++;
  clearTimeout(timer);
  if (audio) {
    audio.onended = audio.onerror = null;
    audio.pause();
    audio = undefined;
  }
  if (speakingLocal) {
    synth?.cancel();
    speakingLocal = false;
  }
  speech = undefined;
  if (sound) {
    sound.onended = null;
    try {
      sound.stop();
    } catch {}
    sound = undefined;
  }
  if (terminate && generating && worker) {
    worker.terminate();
    worker = undefined;
  }
  if (active >= 0) {
    const b = $("play-" + active);
    if (b) {
      b.textContent = "Play";
      b.dataset.active = "false";
    }
    status(active, "");
  }
  active = -1;
  generating = false;
}
function finish(i, id, msg) {
  if (serial !== id) return;
  reset();
  status(i, msg);
}
function render() {
  const p = prompt();
  $("script-text").textContent = p.text[lang];
  $("script-text").lang = lang;
  $("category").textContent = p.category + " / " + p.kind;
  $("listen-for").textContent = p.listenFor;
  for (const b of $("langs").children) b.setAttribute("aria-pressed", String(b.dataset.lang === lang));
  $("cases").value = caseId;
  $("blind").textContent = blind ? "Reveal voices" : "Blind A/B";
  $("blind").setAttribute("aria-pressed", String(blind));
  $("lanes").replaceChildren(
    ...slots.map((slot, i) => {
      ensureVoice(slot);
      const lane = node("section", undefined, "lane");
      const letter = i === 0 ? "A" : "B";
      lane.setAttribute("aria-label", "Sample " + letter);
      const head = node("div", undefined, "lane-heading");
      head.append(node("span", letter, "letter"), node("h3", blind ? "Hidden voice" : "Sample " + letter));
      lane.append(head);
      const voices = options(slot.engine);
      if (!blind) {
        const pair = node("div", undefined, "pair");
        const available = Object.keys(engines).filter(
          (id) => ["local", "neural"].includes(id) || rows(id).length,
        );
        pair.append(
          select(
            "Engine",
            available.map((k) => [k, engines[k]]),
            slot.engine,
            (v) => {
              reset(true);
              slot.engine = v;
              slot.voice = "";
              render();
            },
          ),
        );
        pair.append(
          select("Voice", voices.length ? voices : [["", "Unavailable"]], slot.voice, (v) => {
            reset(true);
            slot.voice = v;
            render();
          }),
        );
        lane.append(pair);
      }
      const item = clip(slot);
      const player = node("div", undefined, "player");
      const play = button("Play", () => start(i), "play");
      play.id = "play-" + i;
      play.setAttribute("aria-label", "Play or stop sample " + letter);
      play.disabled = !voices.length;
      const label = blind
        ? ""
        : item
          ? item.duration.toFixed(1) + " s · " + (item.seconds / item.duration).toFixed(2) + "× RTF"
          : slot.engine === "neural"
            ? "~8 MB model + runtime"
            : "On this device";
      head.append(play);
      player.append(node("span", label, "info"));
      lane.append(player);
      const hint = blind
        ? "Listen, then reveal the voices."
        : !voices.length
          ? "No matching local voice is available in this browser."
          : slot.engine === "neural"
            ? "First play downloads the language graph. Speech is generated in your browser."
            : slot.engine === "local"
              ? "Local voices exposed by this browser."
              : (slot.engine === "magpie" ? "Aria stock voice · RTX 4060 Ti" : roles[slot.voice]) ||
                "Recorded first take";
      const detail = node("p", hint, "lane-status");
      detail.id = "status-" + i;
      detail.setAttribute("role", "status");
      lane.append(detail);
      const heard = !blind && item && transcripts.get(recordKey(item));
      if (heard) {
        const audit = node("details", undefined, "transcript");
        audit.append(node("summary", "Whisper transcript"), node("p", heard.transcript || "(silence)"));
        audit.lastChild.lang = lang;
        lane.append(audit);
      }
      return lane;
    }),
  );
}
async function start(i) {
  if (active === i) {
    reset(true);
    render();
    return;
  }
  reset(active >= 0 && slots[active]?.engine === "neural");
  active = i;
  const id = serial;
  const slot = slots[i],
    p = prompt();
  const b = $("play-" + i);
  b.textContent = "Stop";
  b.dataset.active = "true";
  const started = performance.now();
  try {
    if (slot.engine === "local") {
      const voice = synth?.getVoices().find((v) => v.localService && v.voiceURI === slot.voice);
      if (!voice) throw new Error("This local voice is unavailable.");
      speech = new SpeechSynthesisUtterance(p.text[lang]);
      speech.lang = voice.lang;
      speech.voice = voice;
      speakingLocal = true;
      let latency;
      speech.onstart = () => {
        if (serial !== id) return;
        clearTimeout(timer);
        latency = Math.round(performance.now() - started);
        status(i, "Engine start event: " + latency + " ms.");
      };
      speech.onend = () =>
        finish(i, id, latency === undefined ? "Speech ended." : "Engine start event: " + latency + " ms.");
      speech.onerror = () => finish(i, id, "The system voice could not speak this line.");
      timer = setTimeout(() => finish(i, id, "The local voice did not start."), 12000);
      synth.speak(speech);
      return;
    }
    if (slot.engine === "neural") {
      context ??= new AudioContext();
      await context.resume();
      if (serial !== id) return;
      generating = true;
      worker ??= new Worker("./neural-worker.js", { type: "module" });
      worker.onerror = () => {
        if (serial !== id) return;
        worker?.terminate();
        worker = undefined;
        finish(i, id, "The local runtime could not start on this device.");
      };
      worker.onmessage = ({ data }) => {
        if (serial !== id) return;
        if (data.status) {
          status(i, data.status);
          return;
        }
        generating = false;
        if (data.error) {
          finish(i, id, data.error);
          return;
        }
        try {
          const buffer = context.createBuffer(1, data.pcm.length, data.rate);
          buffer.copyToChannel(data.pcm, 0);
          sound = context.createBufferSource();
          sound.buffer = buffer;
          sound.connect(context.destination);
          const metrics =
            Math.round(performance.now() - started) +
            " ms to playable buffer · " +
            (data.elapsed / 1000 / buffer.duration).toFixed(2) +
            "× inference RTF · " +
            data.source;
          sound.onended = () => finish(i, id, metrics);
          sound.start();
          status(i, metrics);
        } catch {
          finish(i, id, "The browser could not play the generated buffer.");
        }
      };
      status(i, "Starting the local runtime…");
      worker.postMessage({ lang, prompt: caseId, voice: slot.voice });
      return;
    }
    const item = clip(slot);
    if (!item) throw new Error("This recording is unavailable.");
    audio = new Audio(item.file);
    audio.onended = () =>
      finish(i, id, blind ? "Finished." : "Finished · " + item.duration.toFixed(1) + " s");
    audio.onerror = () => finish(i, id, "This audio file could not be played.");
    status(i, "Playing…");
    await audio.play();
  } catch (err) {
    finish(i, id, err.message || "Playback failed.");
  }
}
function drawSignal(data) {
  const c = $("signal"),
    ctx = c.getContext("2d");
  if (!ctx) return;
  const w = c.clientWidth,
    h = c.clientHeight,
    scale = window.devicePixelRatio || 1;
  c.width = Math.round(w * scale);
  c.height = Math.round(h * scale);
  ctx.scale(scale, scale);
  ctx.fillStyle = "#ddeea3";
  const step = w / data.peaks.length;
  data.peaks.forEach((amp, i) => {
    const ht = Math.max(1, h * 0.92 * Math.pow(amp, 0.8));
    ctx.fillRect(i * step, (h - ht) / 2, Math.max(1, step * 0.64), ht);
  });
  $("signal-duration").textContent = data.seconds.toFixed(1) + " s";
}
async function init() {
  const [texts, clips, signal, audit, resources, native, cuda, mlx] = await Promise.all([
    json("./data/corpus.json"),
    json("./data/recordings.json"),
    json("./data/signal.json"),
    json("./data/asr.json"),
    json("./data/resources.json"),
    json("./trials/native.json"),
    json("./trials/libra-cuda.json"),
    json("./trials/libra-mlx.json"),
  ]);
  corpus = texts;
  records = clips;
  $("coverage").textContent =
    clips.length +
    " synthetic first takes across " +
    new Set(clips.map((r) => r.engine)).size +
    " local engine configurations.";
  transcripts = new Map(audit.records.map((r) => [recordKey(r), r]));
  const query = new URLSearchParams(location.search);
  if (Object.hasOwn(languages, query.get("lang"))) lang = query.get("lang");
  if (corpus.some((p) => p.id === query.get("case"))) caseId = query.get("case");
  for (const [id, title] of Object.entries(languages)) {
    const b = button(title, () => {
      reset(true);
      lang = id;
      blind = false;
      $("notice").textContent = "";
      render();
    });
    b.dataset.lang = id;
    $("langs").append(b);
  }
  for (const category of new Set(corpus.map((p) => p.category))) {
    const group = node("optgroup");
    group.label = category;
    for (const p of corpus.filter((p) => p.category === category)) group.append(new Option(p.title, p.id));
    $("cases").append(group);
  }
  $("cases").onchange = (e) => {
    reset(true);
    caseId = e.target.value;
    blind = false;
    $("notice").textContent = "";
    render();
  };
  $("blind").onclick = () => {
    if (!blind && slots.some((s) => !clip(s))) {
      $("notice").textContent = "Choose two recorded voices to start a blind comparison.";
      return;
    }
    if (!blind && slots[0].engine === slots[1].engine && slots[0].voice === slots[1].voice) {
      $("notice").textContent = "Choose two different recordings to compare.";
      return;
    }
    reset(true);
    blind = !blind;
    if (blind && crypto.getRandomValues(new Uint8Array(1))[0] % 2)
      [slots[0], slots[1]] = [slots[1], slots[0]];
    $("notice").textContent = blind ? "Voice identities are hidden." : "Voice identities revealed.";
    render();
  };
  synth?.addEventListener("voiceschanged", () => {
    if (slots.some((s) => s.engine === "local") && active < 0) render();
  });
  setupComparison({
    corpus,
    records,
    transcripts,
    resources,
    native,
    hardware: [cuda, mlx],
    listen(engine, locale, script, voice) {
      reset(true);
      blind = false;
      lang = locale;
      caseId = script;
      slots[0] = { engine, voice: voice || "" };
      if (slots[1].engine === engine)
        slots[1] = { engine: engine === "qwen" ? "kitten" : "qwen", voice: "" };
      $("notice").textContent = "";
      render();
      if (voice) {
        const transcript = $("lanes").querySelector("details");
        if (transcript) transcript.open = true;
      }
      location.hash = "listen";
      $("listen").scrollIntoView({ block: "start" });
    },
  });
  render();
  drawSignal(signal);
  new ResizeObserver(() => drawSignal(signal)).observe($("signal"));
}
init().catch((err) => {
  $("notice").textContent = "The bench could not load. " + err.message;
});
