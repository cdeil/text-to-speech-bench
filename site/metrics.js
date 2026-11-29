export function recordKey(row) {
  return [row.engine, row.lang, row.voice, row.prompt, row.sha256 ?? row.audioSha256].join("/");
}
export const locales = ["en", "de", "fr", "es"];
const references = { qwen: ["Mira", "Mira", "Mira", "Mira"], kitten: ["Edith", "Anna", "Amelie", "Sofia"] };
export function scopeLanguages(scope) {
  return scope === "all" ? locales : scope === "core" ? ["en", "de"] : [scope];
}
export function matchedRows(rows, languages) {
  return languages.flatMap((lang) => {
    const local = rows.filter((r) => r.lang === lang);
    const selected =
      references[rows[0]?.engine]?.[locales.indexOf(lang)] ??
      [...new Set(local.map((r) => r.voice))].sort()[0];
    return local.filter((r) => r.voice === selected);
  });
}
// Accept the printed expression and common transcriptions in each benchmark language.
// Requiring the operands on either side prevents the final question from supplying "is".
const equation = {
  en: /(?:3|three)\s*(?:x|ex|times\s+x)\s*(?:\+|plus)\s*(?:2|two)\s*(?:=|equals?|is(?:\s+equal\s+to)?)\s*(?:14|fourteen)\b/u,
  de: /(?:3|drei)\s*(?:x|iks|mal\s+x)\s*(?:\+|plus)\s*(?:2|zwei)\s*(?:=|gleich|ist(?:\s+gleich)?|ergibt)\s*(?:14|vierzehn)\b/u,
  fr: /(?:3|trois)\s*(?:x|ix|fois\s+x)\s*(?:\+|plus)\s*(?:2|deux)\s*(?:=|égal(?:e)?(?:\s+à)?|est\s+égal(?:e)?\s+à)\s*(?:14|quatorze)\b/u,
  es: /(?:3|tres)\s*(?:x|equis|por\s+x)\s*(?:\+|más)\s*(?:2|dos)\s*(?:=|es\s+igual\s+a|igual(?:\s+a)?)\s*(?:14|catorce)\b/u,
};
export function equationMatch(row) {
  return equation[row.lang].test(
    row.transcript
      .toLowerCase()
      .normalize("NFC")
      .replace(/[.,:;!?¡¿]/gu, " "),
  );
}
export function wer(audits) {
  const words = audits.reduce((n, r) => n + r.referenceWords, 0);
  return words ? (100 * audits.reduce((n, r) => n + r.wordEdits, 0)) / words : null;
}
export function summarize(engine, rows, audits, corpus, languages, resource = {}) {
  const samples = matchedRows(
    rows.filter((r) => r.engine === engine),
    languages,
  );
  const expected = corpus.length * languages.length;
  const matched = samples.map((r) => audits.get(recordKey(r))).filter(Boolean);
  const equations = matched.filter((r) => r.prompt === "equation");
  const complete = samples.length === expected;
  const audited = complete && matched.length === expected;
  return {
    engine,
    samples,
    complete,
    expected,
    matched,
    resource,
    wer: audited ? wer(matched) : null,
    exact: audited ? (100 * matched.filter((r) => r.wordEdits === 0).length) / expected : null,
    equation:
      equations.length === languages.length
        ? (100 * equations.filter(equationMatch).length) / equations.length
        : null,
    rtf:
      complete && resource.host !== "cuda"
        ? samples.reduce((n, r) => n + r.seconds, 0) / samples.reduce((n, r) => n + r.duration, 0)
        : null,
    ram: resource.rss && resource.host !== "cuda" ? resource.rss / 1e9 : null,
    bytes: resource.bytes ? resource.bytes / 1e6 : null,
  };
}
export const metrics = {
  wer: {
    label: "Word error rate ↓",
    unit: "%",
    note: "Edits per 100 reference words, pooled over seven scripts and one voice per language. Shorter bars mean fewer transcript differences.",
  },
  exact: {
    label: "Exact transcripts ↑",
    unit: "%",
    high: true,
    note: "Percentage of complete lines with zero word edits. Longer bars mean more verbatim transcripts.",
  },
  equation: {
    label: "Equation recovered ↑",
    unit: "%",
    high: true,
    note: "Share of selected languages where Whisper returned 3x + 2 = 14 in order, as symbols or recognized spoken equivalents. One algebra line per language. Open the algebra cell to check.",
  },
  rtf: {
    label: "Synthesis time ↓",
    unit: "× RTF",
    note: "Total synthesis seconds divided by audio seconds. Below 1× is faster than playback. Mac M5 Pro first takes include overlapping workloads. Use the matched hardware profile for a controlled comparison.",
  },
  ram: {
    label: "Peak process RAM ↓",
    unit: " GB",
    note: "Peak resident memory of the Mac rendering process, decimal GB. GPU allocations and the OS may use additional memory. This is a run-level measurement, not the memory required on a phone.",
  },
  bytes: {
    label: "Downloaded model assets ↓",
    unit: " MB",
    note: "Selected local render assets, decimal MB. Locale coverage, format and bundled decoders differ. The deployment table lists client download sizes where known.",
  },
};
