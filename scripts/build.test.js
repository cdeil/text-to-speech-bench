import { test, expect } from "bun:test";
import { readFile } from "node:fs/promises";
import { recordings } from "./build.js";
test("the four parallel scripts have matched local A/B choices and current transcripts", async () => {
  const clips = await recordings();
  const load = async (file) =>
    JSON.parse(await readFile(new URL("../site/data/" + file, import.meta.url), "utf8"));
  const corpus = await load("corpus.json");
  const audit = await load("asr.json");
  const inputs = await load("kitten-inputs.json");
  for (const p of corpus) {
    for (const lang of ["en", "de", "fr", "es"]) {
      expect(p.text[lang].length).toBeGreaterThan(1);
      const set = clips.filter((r) => r.lang === lang && r.prompt === p.id);
      expect(set.filter((r) => r.engine === "qwen")).toHaveLength(4);
      expect(set.filter((r) => r.engine === "kitten")).toHaveLength(2);
      for (const r of set.filter((r) => r.engine === "kitten"))
        expect(
          inputs.records.find((v) => v.voice === r.voice && v.prompt === r.prompt && v.lang === r.lang)
            ?.textHash,
        ).toBe(r.textHash);
    }
  }
  const byKey = new Map(clips.map((r) => [[r.engine, r.lang, r.voice, r.prompt].join("/"), r]));
  const audited = new Set();
  for (const row of audit.records) {
    const key = [row.engine, row.lang, row.voice, row.prompt].join("/");
    expect(row.audioSha256).toBe(byKey.get(key)?.sha256);
    expect(row.transcript.trim().length).toBeGreaterThan(0);
    audited.add(key);
  }
  expect(
    [...byKey.keys()].filter((key) => /^(qwen|kitten)\//.test(key)).every((key) => audited.has(key)),
  ).toBe(true);
});
