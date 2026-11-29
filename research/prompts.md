# Three prompts for a fresh TTS review

Copy any one block into a research-capable assistant. Each prompt includes the complete four-language corpus so its findings and proposed tests can be compared with the listening bench.

## 1. Cloud reference recordings

```text
Research the current state of text-to-speech APIs for educational read-aloud and short game feedback. Use today's date as the cutoff and print it. Compare OpenAI and Google Gemini in depth. Search official releases, changelogs, deprecations and genuinely new competitors from the past 30 and 90 days. Identify older baselines that still ship. Include another provider only if it changes the practical choice. Produce a decision for an English-, German-, French- and Spanish-language static listening gallery whose reference files will be generated once, outside the website.

For each candidate give its exact callable model ID, version or snapshot, endpoint, release date, lifecycle and successor. Distinguish API voices from consumer-chat voices. Distinguish a recitation engine from a conversational model prompted to read exactly. Verify supported locales, accents, voice IDs, multi-speaker support, style instructions and deterministic controls. Seek documented female- and male-presenting presets, a fictional youthful character, a middle-aged tutor, and an older storyteller. Identify whether traits reflect provider metadata, prompts or human perception. Compare a calm explanation and enthusiastic feedback. Give an exact, minimal request example using placeholders for credentials, the format returned and any named speaker settings.

Find measured first audio, generation RTF, region, concurrency and network assumptions. Calculate USD per finished minute, including text input and output-token conversion, give the effective pricing date, and show how retries or a conversation change the result. Distinguish cached playback cost from generation cost. Check service-specific terms for paid vs free API use, recording and public download, downstream redistribution or relicensing, synthetic disclosure, consent for a designed or cloned voice, watermarking and an audience that includes minors. Link exact clauses and identify unresolved points. Treat the consumer app and each enterprise/cloud API as separate services.

Return a cited model table, one recommended reference pair, a reproducible operator-run recording recipe, and a list of measurable unknowns. Use primary sources with dates and URLs, and mark each number as newly measured or publisher-reported. Research this without making paid calls. If you cannot render matched clips, provide the protocol and leave the listening scores empty. Score an unsolicited answer to a scripted question as a fidelity error.

Use this fixed public test set. Give every engine the same unmodified text within each language. Keep raw digits, punctuation and accents. An optional normalized-text track must be labeled and scored separately.

Explain a shadow
EN — Hold a pencil between a lamp and the wall. What happens to its shadow when you move the pencil towards the lamp?
DE — Halte einen Stift zwischen eine Lampe und die Wand. Was passiert mit seinem Schatten, wenn du den Stift näher an die Lampe hältst?
FR — Tiens un crayon entre une lampe et le mur. Que devient son ombre quand tu rapproches le crayon de la lampe ?
ES — Sujeta un lápiz entre una lámpara y la pared. ¿Qué le pasa a su sombra cuando acercas el lápiz a la lámpara?

Celebrate a move
EN — Nice move! You found a shortcut. Now look for a path around the blue wall.
DE — Guter Zug! Du hast eine Abkürzung gefunden. Such jetzt einen Weg um die blaue Mauer herum.
FR — Bien joué ! Tu as trouvé un raccourci. Maintenant, cherche un chemin pour contourner le mur bleu.
ES — ¡Buena jugada! Has encontrado un atajo. Ahora busca un camino que rodee el muro azul.

Read time and distance
EN — The walk starts at 8:15. The bridge is 2.5 km away.
DE — Die Wanderung beginnt um 8:15 Uhr. Die Brücke ist 2,5 km entfernt.
FR — La randonnée commence à 8 h 15. Le pont est à 2,5 km.
ES — La caminata empieza a las 8:15. El puente está a 2,5 km.

Say one word
EN — Radius.
DE — Radius.
FR — Rayon.
ES — Radio.
```

## 2. Open-weight narration on a workstation

```text
Research open-weight TTS for producing reusable lesson and game recordings locally on (a) a modern NVIDIA consumer GPU and (b) an Apple Silicon MacBook. Print the as-of date of this run. Search first-party releases and model-card revision histories over the past 30 and 90 days, then compare the strongest new releases with established baselines. Seed candidates include Qwen3-TTS, VoxCPM, Kitten TTS, ZONOS, Pocket TTS, Kokoro and Chatterbox. Explore beyond these seeds and include a promising model even when its license narrows its use. Build a shortlist for all four test languages. Identify the target variants of English, German, French and Spanish and explain evidence gaps in accent.

Evaluate stock female- and male-presenting voices, novel synthetic character design, fictional youthful/middle-aged/older presentation, and stable identities across passages and languages. Separate intrinsic speaker timbre from a calm or energetic performance of the same text. Identify verified native voices for each language and whether explicit style or pronunciation control is supported by the precise checkpoint. For reference conditioning compare a fixed, rights-cleared or generated reference against regenerating a new design on every line. Look for clipped words, hallucination, repetitions, number errors and drift on longer passages. Retain first-take results and identify any selected production take and retry count.

Return a table of exact model, immutable revision, release date, runtime/version, quantization, weight bytes, actual full installation size, required versus measured VRAM/peak unified memory, GPU/CPU type, time to first chunk, complete-clip RTF and corpus used. For numbers from vendor hardware such as H100/H200, preserve the actual GPU name. Provide reproducible CUDA and Apple recipes, seeds and output formats. Compare a low-footprint CPU route, an expressive GPU route, and an Apple Silicon route. Label unsourced metrics unknown. Compute batch time and storage for 100 minutes of narration only where measured inputs justify it, with explicit assumptions.

Check code license, weight license, tokenizer and phonemizer dependencies, speaker-pack or reference-clip rights, output terms including public audio rehosting and commercial use, and notice obligations. Link release and evidence URLs beside claims. Supply a blind native-listener sheet with separate fidelity, accent, prosody and persona scores and cite independent cross-model tests when genuinely comparable. Finish with the first three workstation trials you would run and evidence that could change the order.

Use this fixed public test set. Give every engine the same unmodified text within each language. Keep raw digits, punctuation and accents. An optional normalized-text track must be labeled and scored separately.

Explain a shadow
EN — Hold a pencil between a lamp and the wall. What happens to its shadow when you move the pencil towards the lamp?
DE — Halte einen Stift zwischen eine Lampe und die Wand. Was passiert mit seinem Schatten, wenn du den Stift näher an die Lampe hältst?
FR — Tiens un crayon entre une lampe et le mur. Que devient son ombre quand tu rapproches le crayon de la lampe ?
ES — Sujeta un lápiz entre una lámpara y la pared. ¿Qué le pasa a su sombra cuando acercas el lápiz a la lámpara?

Celebrate a move
EN — Nice move! You found a shortcut. Now look for a path around the blue wall.
DE — Guter Zug! Du hast eine Abkürzung gefunden. Such jetzt einen Weg um die blaue Mauer herum.
FR — Bien joué ! Tu as trouvé un raccourci. Maintenant, cherche un chemin pour contourner le mur bleu.
ES — ¡Buena jugada! Has encontrado un atajo. Ahora busca un camino que rodee el muro azul.

Read time and distance
EN — The walk starts at 8:15. The bridge is 2.5 km away.
DE — Die Wanderung beginnt um 8:15 Uhr. Die Brücke ist 2,5 km entfernt.
FR — La randonnée commence à 8 h 15. Le pont est à 2,5 km.
ES — La caminata empieza a las 8:15. El puente está a 2,5 km.

Say one word
EN — Radius.
DE — Radius.
FR — Rayon.
ES — Radio.
```

## 3. Live synthesis in browsers and mobile apps

```text
Investigate current ways to speak unpredictable text locally on a user's device, without a cloud synthesis endpoint. Print today's date as the evidence cutoff. Search releases, operating-system notes, browser issues and runtime/model changes from the most recent 30 and 90 days. Include new entrants beyond Web Speech, Apple AVSpeechSynthesizer, Android TextToSpeech, ML Kit GenAI, Pocket TTS, Kitten, ZONOS, sherpa-onnx, Core ML, ONNX Runtime Web, WASM, WebGPU and LiteRT. Distinguish browser OS voices, native OS voices and app-supplied neural model bundles. Include prerecorded audio as a network/storage comparison for a known script.

Build a matrix for iPhone Safari and native iOS, iPad Safari and native iPadOS, Android Chrome and native Android on both a midrange and higher-end phone, plus desktop Mac and Windows browsers. Name OS, browser, engine, hardware and verification date for every tested combination. Check exact-language and accent coverage, speaker inventory, downloaded quality tiers, offline cold restart, browser vs native exposure, async inventory, locale fallback, user gesture, permissions, cross-origin isolation, threads, cache eviction and accessibility. Say when an engine can silently use remote speech or needs a one-time provider download. Explain how a static GitHub Pages site can detect, start, cancel and time a genuinely local voice and make a model download opt-in.

Compare a calm tutor with an enthusiastic game guide and look for female/male, youthful, middle-aged and older-sounding fictional presets with provider-documented metadata. For portable bundles identify weight, code, phonemizer, reference speaker, output and redistribution terms, including whether a recording of a system voice may be published. Link the official API reference, model card or current platform license behind every consequential claim.

Use this measurement protocol: first-install transferred bytes and time, subsequent cold load, warm user-gesture to first playable buffer, start callback versus actual audible onset, full-clip wall time, generated duration and RTF, peak RAM, thermal/battery effects over a lesson and offline relaunch. Give measured hardware, repetitions, median and range or p95 where sample size supports it. Separate downloaded model bytes from runtime/voices and OS-managed assets, and static playback from synthesis. State exactly when first-download time is excluded. Return a concise compatibility table, a reproducible real-device test plan, and your preferred route for fixed versus dynamic text. Distinguish upstream demonstrations, local observations and untested ports, and leave unmeasured cells blank with a reason.

Use this fixed public test set. Give every engine the same unmodified text within each language. Keep raw digits, punctuation and accents. An optional normalized-text track must be labeled and scored separately.

Explain a shadow
EN — Hold a pencil between a lamp and the wall. What happens to its shadow when you move the pencil towards the lamp?
DE — Halte einen Stift zwischen eine Lampe und die Wand. Was passiert mit seinem Schatten, wenn du den Stift näher an die Lampe hältst?
FR — Tiens un crayon entre une lampe et le mur. Que devient son ombre quand tu rapproches le crayon de la lampe ?
ES — Sujeta un lápiz entre una lámpara y la pared. ¿Qué le pasa a su sombra cuando acercas el lápiz a la lámpara?

Celebrate a move
EN — Nice move! You found a shortcut. Now look for a path around the blue wall.
DE — Guter Zug! Du hast eine Abkürzung gefunden. Such jetzt einen Weg um die blaue Mauer herum.
FR — Bien joué ! Tu as trouvé un raccourci. Maintenant, cherche un chemin pour contourner le mur bleu.
ES — ¡Buena jugada! Has encontrado un atajo. Ahora busca un camino que rodee el muro azul.

Read time and distance
EN — The walk starts at 8:15. The bridge is 2.5 km away.
DE — Die Wanderung beginnt um 8:15 Uhr. Die Brücke ist 2,5 km entfernt.
FR — La randonnée commence à 8 h 15. Le pont est à 2,5 km.
ES — La caminata empieza a las 8:15. El puente está a 2,5 km.

Say one word
EN — Radius.
DE — Radius.
FR — Rayon.
ES — Radio.
```
