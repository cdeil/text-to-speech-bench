import { axes, compareModels, desktopPicks, setupRoutes } from "./dashboard.js";
import { engines, platforms } from "./field.js";
import { recordKey, scopeLanguages, summarize, wer } from "./metrics.js";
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
export function setupComparison({ corpus, records, transcripts, resources, native, hardware, listen }) {
  setupRoutes();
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
  const ids = Object.keys(engines).filter((id) => records.some((r) => r.engine === id));
  const metrics = [...axes, { key: "equation", label: "Equation", unit: "%", digits: 1, high: true }];
  for (const metric of metrics) $("measure").add(new Option(metric.label, metric.key));
  for (const link of document.querySelectorAll("[data-listen]"))
    link.onclick = (e) => {
      e.preventDefault();
      const selected = $("scope").value;
      listen(link.dataset.listen, ["en", "de", "fr", "es"].includes(selected) ? selected : "en", "shadow");
    };
  function draw() {
    const languages = scopeLanguages($("scope").value);
    const metric = metrics.find((m) => m.key === $("measure").value);
    const rows = ids.map((id) => ({
      ...summarize(id, records, transcripts, corpus, languages, resources[id]),
      id,
      name: engines[id],
    }));
    const present = rows.filter((r) => r.complete);
    const previous = $("highlight").value;
    $("highlight").replaceChildren(...present.map((r) => new Option(r.name, r.id)));
    const best = [...present].sort((a, b) => (a.wer ?? Infinity) - (b.wer ?? Infinity))[0];
    const highlight = present.some((r) => r.id === previous) ? previous : (best?.id ?? "");
    $("highlight").value = highlight;
    desktopPicks(present, metric);
    compareModels(present, metric, highlight, (id) => {
      $("highlight").value = id;
      draw();
    });
    $("scope-count").textContent = present.length + " engines with full coverage.";
    const missing = rows.filter((r) => !r.complete).map((r) => r.name);
    $("excluded").textContent = missing.length
      ? "Partial language coverage: " + missing.join(", ") + "."
      : "";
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
