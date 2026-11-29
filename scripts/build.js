import { cp, mkdir, readFile, readdir, rm, writeFile } from "node:fs/promises";
import { createHash } from "node:crypto";
import { fileURLToPath } from "node:url";
import path from "node:path";

const root = fileURLToPath(new URL("../", import.meta.url));
const site = path.join(root, "site");
const dist = path.join(root, "dist");
const readJSON = async (name) =>
  JSON.parse(await readFile(path.join(site, "data", name + ".json"), "utf8"));
const hash = (data) => createHash("sha256").update(data).digest("hex");

export async function recordings() {
  const corpus = await readJSON("corpus");
  const textById = new Map(corpus.map((p) => [p.id, p.text]));
  const files = await readdir(path.join(site, "data"));
  const engines = [];
  for (const file of files.filter((f) => f.endsWith(".json")).sort()) {
    const id = file.slice(0, -5),
      data = await readJSON(id);
    if (Array.isArray(data) && data[0]?.engine && data[0]?.file) engines.push(id);
  }
  const clips = [],
    seen = new Set(),
    paths = new Set();
  for (const engine of engines) {
    for (const row of await readJSON(engine)) {
      const key = [engine, row.lang, row.voice, row.prompt].join("/");
      const script = textById.get(row.prompt)?.[row.lang];
      if (
        !script ||
        row.textHash !== hash(script) ||
        row.engine !== engine ||
        seen.has(key) ||
        paths.has(row.file) ||
        !/^audio\/[a-z0-9_-]+\.mp3$/.test(row.file) ||
        !(row.duration > 0 && row.seconds > 0)
      )
        throw new Error("Invalid recording metadata: " + key);
      const bytes = await readFile(path.join(site, row.file));
      if (row.sha256 !== hash(bytes)) throw new Error("MP3 checksum mismatch: " + key);
      seen.add(key);
      paths.add(row.file);
      clips.push(row);
    }
  }
  const inputs = await readJSON("kitten-inputs");
  for (const r of inputs.records) {
    if (
      !seen.has(["kitten", r.lang, r.voice, r.prompt].join("/")) ||
      r.textHash !== hash(textById.get(r.prompt)[r.lang]) ||
      !r.chunks.length
    )
      throw new Error("Stale live inputs for " + r.prompt);
  }
  const delivered = await readdir(path.join(site, "audio"));
  if (delivered.some((file) => !paths.has("audio/" + file)))
    throw new Error("Unmanifested file in site/audio");
  const audit = await readJSON("asr");
  const keys = new Set(
    audit.records.map((r) => [r.engine, r.lang, r.voice, r.prompt, r.audioSha256].join("/")),
  );
  if (
    keys.size !== clips.length ||
    audit.records.length !== clips.length ||
    clips.some((r) => !keys.has([r.engine, r.lang, r.voice, r.prompt, r.sha256].join("/")))
  )
    throw new Error("Transcripts must match every delivered recording and its language");
  return clips;
}

const articles = {
  research: "landscape",
  edge: "edge-trials",
  workstation: "workstation-trials",
  native: "native-trials",
  credits: "credits",
  audit: "listening-audit",
  prompts: "prompts",
};
function publicLinks(html) {
  return html
    .replaceAll('href="../site/', 'href="./')
    .replaceAll('href="../LICENSE"', 'href="./licenses/project.txt"')
    .replaceAll('href="../scripts/', 'href="./source/')
    .replace(/href="(?:\.\/)?([\w-]+)\.md"/g, (link, name) => {
      const page = Object.keys(articles).find((k) => articles[k] === name);
      return page ? 'href="./' + page + '.html"' : link;
    });
}
async function build() {
  const clips = await recordings();
  await rm(dist, { recursive: true, force: true });
  await cp(site, dist, { recursive: true });
  await mkdir(path.join(dist, "runtime"));
  await mkdir(path.join(dist, "fonts"));
  await mkdir(path.join(dist, "source"));
  for (const file of ["ort.wasm.min.mjs", "ort-wasm-simd-threaded.mjs", "ort-wasm-simd-threaded.wasm"])
    await cp(path.join(root, "node_modules/onnxruntime-web/dist", file), path.join(dist, "runtime", file));
  for (const [pkg, file, name] of [
    ["@fontsource-variable/dm-sans", "files/dm-sans-latin-wght-normal.woff2", "fonts/dm-sans.woff2"],
    ["@fontsource/instrument-serif", "files/instrument-serif-latin-400-normal.woff2", "fonts/serif.woff2"],
    [
      "@fontsource/instrument-serif",
      "files/instrument-serif-latin-400-italic.woff2",
      "fonts/serif-italic.woff2",
    ],
    ["@fontsource/instrument-serif", "LICENSE", "licenses/instrument-serif.txt"],
    ["@fontsource-variable/dm-sans", "LICENSE", "licenses/dm-sans.txt"],
  ])
    await cp(path.join(root, "node_modules", pkg, file), path.join(dist, name));
  await cp(path.join(root, "LICENSE"), path.join(dist, "licenses/project.txt"));
  const scripts = await readdir(path.join(root, "scripts"));
  for (const file of scripts.filter((s) => s.endsWith(".py") || s === "native"))
    await cp(path.join(root, "scripts", file), path.join(dist, "source", file), {
      recursive: true,
      filter: (src) => path.basename(src) !== "__pycache__" && !src.endsWith(".pyc"),
    });
  const trials = path.join(root, "research", "trials");
  await cp(trials, path.join(dist, "trials"), { recursive: true });
  const resources = {};
  for (const file of (await readdir(trials)).filter((f) => f.endsWith(".json"))) {
    const run = JSON.parse(await readFile(path.join(trials, file), "utf8"));
    const entries = Array.isArray(run.trials) ? run.trials : [run];
    for (const r of entries) {
      if (!r.engine) continue;
      const rss = r.peakRssBytes ?? r.processPeakRssBytes;
      if (rss)
        resources[r.engine] = {
          rss,
          host: r.hardware?.includes("NVIDIA") ? "cuda" : "mac",
          bytes: r.assetBytes ?? r.totalSelectedAssetBytes ?? r.runtimeSnapshotBytes,
        };
    }
  }
  await writeFile(path.join(dist, "data/resources.json"), JSON.stringify(resources));
  await writeFile(path.join(dist, "data/recordings.json"), JSON.stringify(clips));
  for (const [slug, file] of Object.entries(articles)) {
    const md = await readFile(path.join(root, "research", file + ".md"), "utf8");
    const title = md.split("\n")[0].replace(/^# /, "");
    const body = publicLinks(Bun.markdown.html(md));
    const html =
      '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' +
      title +
      ' · Text-to-speech bench</title><link rel="stylesheet" href="./style.css"><header class="mast"><div class="shell bar"><a class="wordmark" href="./">Text-to-speech bench</a><nav aria-label="Main"><a href="./#listen">Listen</a><a href="./research.html">Research</a><a href="./#compare">Compare</a></nav><a class="source-link" href="https://github.com/cdeil/text-to-speech-bench" aria-label="Text-to-speech bench on GitHub">GitHub <span aria-hidden="true">↗</span></a></div></header><main class="shell article">' +
      body +
      '</main><footer><div class="shell foot"><a href="./">Listening room</a><a href="./audit.html">Listening audit</a><a href="./credits.html">Sources &amp; credits</a></div></footer>' +
      "</html>";
    await writeFile(path.join(dist, slug + ".html"), html);
  }
  await writeFile(path.join(dist, ".nojekyll"), "");
  console.log(
    "Built " + clips.length + " verified recordings and " + Object.keys(articles).length + " articles.",
  );
}
if (import.meta.main) await build();
