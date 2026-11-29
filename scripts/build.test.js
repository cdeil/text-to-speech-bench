import { test, expect } from "bun:test";
import { readFile } from "node:fs/promises";
import { recordings } from "./build.js";
test("parallel scripts have matched local A/B choices and current transcripts", async () => {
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
    expect(typeof row.transcript).toBe("string");
    audited.add(key);
  }
  expect([...byKey.keys()].every((key) => audited.has(key))).toBe(true);
});

import { equationMatch, recordKey, summarize } from "../site/metrics.js";
test("equation fidelity requires operands and operators in order", () => {
  for (const [lang, transcript] of [
    ["en", "three x plus two equals fourteen"],
    ["de", "drei x plus zwei ist gleich vierzehn"],
    ["fr", "trois x plus deux égale quatorze"],
    ["es", "tres equis más dos igual a catorce"],
  ])
    expect(equationMatch({ lang, transcript })).toBe(true);
  expect(equationMatch({ lang: "en", transcript: "3x 2 14. What is x?" })).toBe(false);
});
test("a four-language ranking cannot be awarded for an English-only clip", () => {
  const row = {
    engine: "phonon",
    lang: "en",
    prompt: "radius",
    voice: "Default",
    sha256: "abc",
    seconds: 0.2,
    duration: 1,
  };
  const audit = new Map([
    [recordKey(row), { ...row, wordEdits: 0, referenceWords: 1, transcript: "radius" }],
  ]);
  const en = summarize("phonon", [row], audit, [{ id: "radius" }], ["en"]);
  expect(en.wer).toBe(0);
  expect(en.rtf).toBe(0.2);
  const four = summarize("phonon", [row], audit, [{ id: "radius" }], ["en", "de", "fr", "es"]);
  expect(four.wer).toBeNull();
  expect(four.rtf).toBeNull();
});

test("the NVIDIA run contributes quality while Mac-only timing stays empty", () => {
  const row = {
    engine: "magpie",
    lang: "en",
    prompt: "radius",
    voice: "Aria",
    sha256: "abcd",
    seconds: 0.01,
    duration: 1,
  };
  const otherLanguage = { ...row, lang: "de" };
  expect(recordKey(row)).not.toEqual(recordKey(otherLanguage));
  const audit = new Map([
    [recordKey(row), { ...row, wordEdits: 0, referenceWords: 1, transcript: "radius" }],
  ]);
  const result = summarize("magpie", [row], audit, [{ id: "radius" }], ["en"], {
    host: "cuda",
    rss: 1e9,
    bytes: 5e6,
  });
  expect(result.exact).toBe(100);
  expect(result.ram).toBeNull();
  expect(result.rtf).toBeNull();
  expect(result.bytes).toBe(5);
});
