import { engines, platforms } from "./field.js";
import { recordKey, metrics, scopeLanguages, summarize, wer } from "./metrics.js";
const $ = (id) => document.getElementById(id);
function el(tag, text, cls) {
  const child = document.createElement(tag);
  if (text !== undefined) child.textContent = text;
  if (cls) child.className = cls;
  return child;
}
function link(text, url) {
  const a = el("a", text);
  a.href = url;
  return a;
}
function advice() {
  const target = $("target").value,
    web = target !== "app",
    fixed = $("when").value === "fixed",
    same = $("identity").value === "same";
  if (fixed)
    return [
      "qwen",
      "Record before release",
      "Qwen3-TTS",
      "Generate the lines once and approve each take. All 28 Mira clips together use 0.98 MB across four languages. Every device plays the same performance.",
    ];
  if (same && target !== "web")
    return [
      "pocket",
      target === "app" ? "Live text in native apps" : "Desktop web and native mobile",
      "Try Pocket TTS",
      "One 760 MB bundle read new text in all four languages in desktop browsers, native Swift on iPhone, and native Kotlin on Android. The mobile tests used a simulator and an emulator.",
    ];
  if (same)
    return [
      "neural",
      web ? "One model for web and mobile" : "One model for both mobile apps",
      "Try KittenTTS Pico",
      "Pico ran the same 7.95 MB language graph in all tested browsers and mobile web views. This demo uses prepared scripts. On desktop, try Pocket TTS for arbitrary text. Its web runtime failed on the tested iPhone web view.",
    ];
  return [
    "local",
    web ? "Live browser speech" : "Native speech",
    web ? "Use an installed Web Speech voice" : "Use the operating system’s TTS",
    web
      ? "Ask for a matching local voice at runtime. The browser and installed language packs determine what a learner hears."
      : "Use AVSpeechSynthesizer on Apple and TextToSpeech on Android. The app ships fewer assets. Audition the installed voices separately on each platform.",
  ];
}
function number(n, key) {
  const digits = key === "rtf" ? 3 : key === "ram" ? 2 : key === "bytes" ? 1 : 1;
  return n.toLocaleString("en", { maximumFractionDigits: digits }) + metrics[key].unit;
}
function profile(rows, selected) {
  const axes = [
    ["wer", "Word errors"],
    ["exact", "Exact lines"],
    ["rtf", "Speed"],
    ["ram", "RAM"],
    ["bytes", "Assets"],
  ];
  const data = rows.filter((r) => r.complete);
  const positions = axes.map(([key]) =>
    [...new Set(data.map((r) => r[key]).filter(Number.isFinite))].sort((a, b) =>
      metrics[key].high ? b - a : a - b,
    ),
  );
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 620 150");
  svg.setAttribute("role", "img");
  svg.setAttribute(
    "aria-label",
    "Relative rank across five metrics. Best at the top. " + (engines[selected] || "No engine highlighted"),
  );
  function shape(tag, attrs, value) {
    const n = document.createElementNS(svg.namespaceURI, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
    if (value) n.textContent = value;
    svg.append(n);
    return n;
  }
  const x = (i) => 52 + i * 128;
  axes.forEach((a, i) => {
    shape("line", { x1: x(i), x2: x(i), y1: 18, y2: 112, stroke: "#bac7b8" });
    shape("text", { x: x(i), y: 137, "text-anchor": "middle", fill: "#3c5349", "font-size": 13 }, a[1]);
  });
  const ordered = [...data].sort((a, b) => Number(a.engine === selected) - Number(b.engine === selected));
  for (const row of ordered) {
    let path = "",
      start = true;
    axes.forEach(([key], i) => {
      const index = positions[i].indexOf(row[key]);
      if (index < 0) {
        start = true;
        return;
      }
      const y = 18 + (94 * index) / Math.max(1, positions[i].length - 1);
      path += (start ? "M" : " L") + x(i) + " " + y;
      start = false;
    });
    const active = row.engine === selected;
    const line = shape("path", {
      d: path,
      fill: "none",
      stroke: active ? "#135849" : "#849987",
      opacity: active ? 1 : 0.38,
      "stroke-width": active ? 3 : 1.2,
    });
    const title = document.createElementNS(svg.namespaceURI, "title");
    title.textContent = engines[row.engine];
    line.append(title);
  }
  $("profile").replaceChildren(svg);
}
export function setupComparison({ corpus, records, transcripts, resources, native, hardware, listen }) {
  const labels = {
    iphone: "iPhone · Safari",
    "iphone-webview": "iPhone · WKWebView",
    ipad: "iPad · Safari",
    "ipad-webview": "iPad · WKWebView",
    "android-chrome": "Android · Chrome",
    "android-webview": "Android · WebView",
  };
  const deviceRows = Object.entries(labels).map(([key, label]) => {
    const trials = native.browser[key].filter((r) => r.kind === "kitten" && r.lang === "en");
    return [
      label,
      ...["load", "warm"].map((phase) => trials.find((r) => r.phase === phase).bufferMs / 1000),
    ];
  });
  const longest = Math.max(...deviceRows.flatMap((r) => r.slice(1)));
  for (const [label, cold, warm] of deviceRows) {
    const row = el("div", undefined, "device-row"),
      track = el("span", undefined, "device-bars");
    for (const value of [cold, warm]) {
      const bar = el("i");
      bar.style.width = (value / longest) * 100 + "%";
      track.append(bar);
    }
    row.append(el("span", label), track, el("span", cold.toFixed(2) + " / " + warm.toFixed(2) + " s"));
    $("device-chart").append(row);
  }
  for (const h of hardware) {
    const seconds = h.records.reduce((s, r) => s + r.seconds, 0),
      duration = h.records.reduce((s, r) => s + r.duration, 0);
    const row = el("div", undefined, "gpu-result");
    row.append(
      el("strong", h.device.replace("NVIDIA GeForce ", "")),
      el("b", (seconds / duration).toFixed(3) + "× RTF"),
      el(
        "small",
        (h.peakDeviceAllocatedBytes / 1e9).toFixed(2) +
          " GB peak GPU allocation · " +
          (h.peakProcessRssBytes / 1e9).toFixed(2) +
          " GB process RAM",
      ),
    );
    $("gpu-chart").append(row);
  }
  function choose() {
    const [engine, route, title, desc] = advice();
    $("route").textContent = route;
    $("pick").textContent = title;
    $("reason").textContent = desc;
    $("free-text").hidden = !["pocket", "neural"].includes(engine);
    const nativeOnly = engine === "local" && $("target").value === "app";
    const actions = {
      local: "Try a browser system voice ↓",
      pocket: "Hear a Pocket recording ↓",
      neural: "Run Pico locally ↓",
      qwen: "Hear a tutor ↓",
    };
    $("hear").textContent = nativeOnly ? "See native voice trials →" : actions[engine];
    $("hear").href = nativeOnly ? "./native.html" : "#listen";
    $("hear").onclick = nativeOnly
      ? null
      : (e) => {
          e.preventDefault();
          listen(engine, "en", "shadow");
        };
  }
  for (const id of ["target", "when", "identity"]) $(id).onchange = choose;
  choose();
  const ids = Object.keys(engines).filter((id) => records.some((r) => r.engine === id));
  for (const [id, m] of Object.entries(metrics)) $("measure").add(new Option(m.label, id));

  function draw() {
    const languages = scopeLanguages($("scope").value),
      key = $("measure").value;
    const previous = $("highlight").value;
    const rows = ids.map((id) => summarize(id, records, transcripts, corpus, languages, resources[id]));
    const present = rows.filter((r) => r.complete);
    $("highlight").replaceChildren(...present.map((r) => new Option(engines[r.engine], r.engine)));
    $("highlight").value = present.some((r) => r.engine === previous) ? previous : present[0]?.engine || "";
    const highlight = $("highlight").value;
    const eligible = rows.filter(
      (r) => languages.every((lang) => r.samples.some((s) => s.lang === lang)) && Number.isFinite(r[key]),
    );
    eligible.sort((a, b) => (metrics[key].high ? b[key] - a[key] : a[key] - b[key]));
    const max = Math.max(0.001, ...eligible.map((r) => r[key]));
    $("metric-note").textContent = metrics[key].note;
    $("ranking").replaceChildren(
      ...eligible.map((r) => {
        const b = el("button", undefined, "rank-row");
        b.type = "button";
        b.setAttribute("aria-pressed", String(highlight === r.engine));
        const track = el("span", undefined, "track"),
          bar = el("span");
        bar.style.width = (r[key] / max) * 100 + "%";
        track.append(bar);
        b.append(el("span", engines[r.engine]), track, el("span", number(r[key], key), "rank-value"));
        b.onclick = () => {
          $("highlight").value = r.engine;
          draw();
        };
        return b;
      }),
    );
    const missing = rows.filter((r) => !eligible.includes(r)).map((r) => engines[r.engine]);
    $("excluded").textContent = missing.length
      ? "Outside this comparison (missing coverage, measurement or matching hardware): " +
        missing.join(", ") +
        "."
      : "";
    profile(rows, highlight);
    const header = el("tr");
    header.append(el("th", "Engine"), ...corpus.map((p) => el("th", p.kind)));
    const thead = el("thead");
    thead.append(header);
    const tbody = el("tbody");
    for (const r of rows) {
      const tr = el("tr");
      tr.classList.toggle("highlight", r.engine === highlight);
      tr.append(el("th", engines[r.engine]));
      for (const p of corpus) {
        const clips = r.samples.filter((s) => s.prompt === p.id && transcripts.has(recordKey(s)));
        const td = el("td");
        if (clips.length === languages.length) {
          const audits = clips.map((s) => transcripts.get(recordKey(s)));
          const value = wer(audits);
          const worst = clips.reduce((a, b) =>
            wer([transcripts.get(recordKey(a))]) >= wer([transcripts.get(recordKey(b))]) ? a : b,
          );
          const b = el("button", Math.round(value) + "%");
          b.type = "button";
          b.dataset.band = value === 0 ? "clean" : value < 20 ? "few" : "many";
          b.title =
            engines[r.engine] +
            " · " +
            p.title +
            " · " +
            value.toFixed(1) +
            "% word error · hear " +
            worst.lang.toUpperCase();
          b.setAttribute("aria-label", b.title);
          b.onclick = () => listen(r.engine, worst.lang, p.id, worst.voice);
          td.append(b);
        } else td.textContent = "—";
        tr.append(td);
      }
      tbody.append(tr);
    }
    $("matrix").replaceChildren(thead, tbody);
  }
  for (const id of ["scope", "measure", "highlight"]) $(id).onchange = draw;
  draw();
  function deployment() {
    const filter = $("rights-filter").value;
    $("platform-rows").replaceChildren(
      ...platforms
        .filter((r) => filter === "all" || r[1] === filter)
        .map(([id, , web, ios, android, rights, url]) => {
          const tr = el("tr"),
            name = el("th");
          name.append(link(id === "local" ? "System TTS" : engines[id], url));
          tr.append(name, ...[web, ios, android, rights].map((s) => el("td", s)));
          return tr;
        }),
    );
  }
  $("rights-filter").onchange = deployment;
  deployment();
}
