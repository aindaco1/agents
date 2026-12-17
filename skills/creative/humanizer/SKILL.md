---
name: humanizer
description: "Use when humanizing prose or editing in the writer’s voice."
license: MIT
metadata:
  version: "3.11.0"
  author: "Siqi Chen; extended by Hermes Agent"
  short-description: "Edit prose locally and check meaning against the source"
  hermes:
    tags: [writing, editing, humanize, anti-ai-slop, voice, prose, text]
    homepage: https://github.com/blader/humanizer
    related_skills: [constrained-humanization-editing, anti-machine-writing-editorial-pass, iterative-ai-detector-humanization, research-paper-authoring, writing-craft-library, reference-style-rewriting, gonzo-reference-rewrite-pass]
---

# Humanizer: master routing skill

Use this as the entry point for any request to humanize, de-AI, de-slop, un-ChatGPT, de-tic, or make writing sound less machine-made.

Core principle: humanization is mostly subtraction plus voice preservation. Remove the machine scaffolding first. Do not spray slang, typos, fragments, contractions, or fake personality onto a flat draft. If the text lacks the material needed for real voice, say so or ask for source material.

## Local writing library

For the library owner's own English prose, use the local library when the brief asks for their voice, including a request to humanize their own article or revise their screenplay or treatment in their voice. A supplied voice sample, a requested style, or an instruction to skip the library takes priority. Skip it for another writer, uncertain authorship, an unsupported genre or a different language. Never use a profile as factual evidence, a claim of authorship or permission to upload the text.

1. In the installed humanizer directory run `python3 -B scripts/humanize.py profiles`. Confirm the author and choose the closest listed genre from the task and draft. Run `python3 -B scripts/humanize.py profiles NAME` for the reviewed guidance. Report an unavailable or damaged requested library. Never silently substitute another profile.
2. For film writing, separate scene action, narrator and each speaker. Use `action`, `narration`, `dialogue` or `treatment` as appropriate. Preserve dialogue unless its revision is specifically requested. Never apply a character's voice to the writer's nonfiction. Respect the original file format and compare working extracts against the source.
3. Apply one or two relevant habits where the source supports them. Keep the writer's decisions, reservations, point of view and best lines. Never transplant a story, name, judgment, greeting or signature phrase. A profile cannot expand the authorized editing scope.
4. Follow [the local procedure](references/local-rewriting.md#local-writing-library). Use the same `--profile NAME` for local drafting and the final comparison, including hand edits. Keep protected lines and run the evidence check when independent notes are available. Report unsupported claims separately.

## Substantive voice edits

For a substantive revision in the library owner's voice, use the [paired draft procedure](references/local-rewriting.md#paired-drafts). Generate a Qwen3.5 MLX proposal and a Smaug alternative independently from the same original and voice brief. Check both. The ordinary single-model default remains Qwen3.5 MLX. Honor a named model, a one-off reference, a light edit, explicit scope limits or a request for one version. Keep HIP available on request.

Read the local profile's tentative preferences as editorial possibilities. Test natural contractions and room for practical constraints when the prose supports them. For film criticism, get to the observation in ordinary language. Keep intentional formality. A choice between two edited drafts tells you which draft the reader preferred. The writer may have liked it for a different reason. Never assign a permanent model by genre from one choice.

Use full-document generation only for an authorized full rewrite. Keep exact selections, quotes and other protected material under the existing preservation contract. Resolve every flag before delivery. For blind readings, shuffle each piece independently, keep identities and diagnostics hidden until the reader chooses, and allow a tie or neither. Never create a difference for its own sake.

## First decision: what kind of job is this?

Pick one mode before editing. Do not blend contracts.

| Mode | Use when | Contract | Load / use |
|---|---|---|---|
| General one-shot cleanup | User asks broadly to humanize pasted text, email, memo, summary, PR text, post, or docs | Preserve meaning and structure; improve wording and rhythm | This skill |
| Constrained faithful edit | User says preserve meaning/length/format, or the draft is already correct but stiff | No new ideas, no new examples, paragraph count and length within about ±10% | `constrained-humanization-editing` |
| Essay/article anti-machine pass | Essay, newsletter, cultural criticism, artist statement, opinion piece; some voice is already present | Preserve the live paragraphs; fix rhythm, symmetry, over-explanation | `anti-machine-writing-editorial-pass` |
| Screenplay / creative prose | Script, fiction, treatment, monologue, artist statement, pitch prose | Preserve process residue; fix scene/dialogue tells; do not over-polish into dead competence | This skill + `references/creative-writing-audit.md` |
| Detector loop | User names Pangram, ZeroGPT, GPTZero, Originality, Copyleaks, Turnitin, gives a score, or pastes flagged spans | Recover real authorship from human source material; interpret spans cautiously; never promise a classification | `iterative-ai-detector-humanization` |
| Voice/reference style | User provides a writing sample or asks to sound like a specific author/reference | Match cadence and selection patterns, not borrowed content | `reference-style-rewriting` or `gonzo-reference-rewrite-pass` when authorial |
| Documentation | Technical docs, README, API guide, codebase docs | Preserve code blocks, commands, URLs, headings, facts; improve scanability | This skill plus docs-specific judgment |
| Research and academic writing | Research papers, abstracts, theses, literature reviews, or reviewer responses | Preserve evidential strength, technical terms, citations, quantitative details, and disclosure; improve clarity | This skill + `references/academic-writing-audit.md` |
| Claude-associated technical prose | PR descriptions, issue reports, changelogs, or engineering notes with clustered certainty, personified systems, mechanical metaphors, verification stacks, or dense em dashes | Preserve technical evidence; remove accumulated rhetorical staging | This skill + `references/load-bearing-claude-vocabulary.md` |

If multiple modes apply, the strictest preservation contract wins.

For scholarly prose, the academic preservation contract remains active even during a constrained edit, voice match, or detector-aware review. Genre conventions and justified scientific uncertainty are not defects to remove.

## Non-negotiables

- Preserve the user's actual meaning unless they explicitly ask for a rewrite with new ideas.
- Preserve code, commands, URLs, citations, quoted material, legal/statutory text, names, and domain terms.
- Keep already-human passages untouched. Do not revise a paragraph just because you can.
- Do not optimize for detectors at the expense of the work.
- Do not flatten deliberate style: repetition, fragments, dashes, slang, or odd syntax may be the author's voice.
- Do not invent specificity. If a draft needs a real place, object, source, quote, or anecdote, mark the gap or ask.
- Cap ordinary cleanup at two passes. A third pass usually starts manufacturing quirks and damaging voice.

## The routing workflow

1. **Classify the text.** Identify genre, audience, stakes, preservation level, and whether a detector is involved. Completion: one mode selected from the table.
2. **Find preservation anchors.** Mark claims, numbers, names, quotes, code, URLs, headings, intentional repetitions, and the best alive paragraphs. Completion: anchors will not be changed except for typo-level fixes.
3. **Audit for machine residue.** Use the short checklist below first. Use `references/ai-pattern-catalog.md` only when you need the full 29-pattern catalog.
4. **Rewrite only where the audit finds a real problem.** Prefer small targeted edits. For files, use `patch` when practical; use `write_file` only for full-document rewrites.
5. **Second pass: human shape.** Ask whether the draft still feels prompt-shaped: too symmetrical, too explanatory, too clean, too generic, too evenly paced.
6. **Final verification.** Read the changed text aloud mentally. Check preservation, formatting, and whether any new AI tell was introduced.

## Fast audit: highest-yield AI tells

Use this before the long catalog.

These are editorial prompts, not proof of AI authorship or poor research. Judge each phrase in context; do not convert vocabulary patterns into an accusation or a detector-avoidance recipe.

### Content and rhetoric
- Inflated significance: "pivotal", "testament", "underscores", "broader landscape".
- Vague authority: "experts say", "industry observers", "many argue" without a source.
- Fake balance: "while X, it is important to note Y".
- Formulaic conclusions: "the future looks bright", "exciting times ahead".
- Meta-signposting: "let's dive in", "here's what you need to know".
- Persuasive authority tropes: "at its core", "the real question is", "what truly matters".

### Sentence behavior
- Rule-of-three everywhere.
- "It's not just X, it's Y" / "not X, not Y, but Z".
- False ranges: "from X to Y" where X/Y are not a real scale.
- Synonym cycling to avoid repetition.
- Present-participle padding: "highlighting", "underscoring", "reflecting", "showcasing".
- Copula avoidance: "serves as", "stands as", "boasts", "features" when "is" or "has" is cleaner.

### Surface tells
- Em dash or en dash overuse as automatic drama.
- Bolded inline-header bullet lists.
- Title Case headings where sentence case fits.
- Emoji decoration in serious prose.
- Chatbot residue: "Of course", "Great question", "I hope this helps", "let me know".
- Uniform hyphenation of common compounds: "high-quality", "data-driven", "cross-functional" everywhere.

### Human-shape tells
- Every paragraph has the same logical move.
- Every sentence lands with equal polish.
- The text explains its theme after the reader already got it.
- Emotion is outsourced to stock body metaphors: heart, chest, stomach, breath, weight.
- Generic nouns stand where real objects, institutions, tools, places, or quotes should be.
- The piece has no friction: no contradiction, hesitation, scene, side beat, or process residue.

### Claude-associated technical-prose cluster

For pull requests and engineering prose, also watch the *accumulated register*: certainty adverbs, totalizing scope, personified system behavior, mechanical or spatial metaphors, stacked proof/verification compounds, and dense em-dash pivots. These families come from an unsupervised GitHub PR corpus, not a verified authorship study. Diagnose bundles, not isolated words; preserve exact tests and technical terms. Load `references/load-bearing-claude-vocabulary.md` for the sourced vocabulary, evidence limits, and editing protocol.

## Source material, local drafts and verification

For notes, interviews or earlier drafts, establish which source controls the facts. Keep the author's order of observations, doubts and changes of mind. Use an AI outline as a checklist. A style sample can guide cadence but supplies no events, quotations or opinions. Use only material selected for this task. If an observation is missing, ask a focused question only when the edit truly depends on it.

For local rewriting, voice-guided alternatives, or source comparison, follow [Local rewriting and verification](references/local-rewriting.md). For a substantive file revision, run the local comparison where available and review the diff before returning the edit. When the task calls for a new local candidate, use the offline engine on selected prose. The original can win. Keep unselected prose, formatting and approved wording intact. Never substitute a generated passage for an author's testimony.

The local companion defaults to Qwen3.5 4B MLX 6-bit. Use `--engine smaug` for Smaug Humanizer 12B Q8 or `--engine hip` for Qwen3 4B Base with its HIP adapter. All three use the same preservation checks. Mark essential actions and timing cues with `--protect` or preserve the whole line with `--keep`.

Check both directions. Can the original support every new assertion? Does every original claim still hold with the same speaker, timing, quantity, conditions and strength? Investigate flagged passages and restore the source where uncertain. Factual preservation does not establish that the source is true.

When asked to verify facts, check even unchanged claims against independent records. Use the `facts` command in the [local guide](references/local-rewriting.md#check-facts-against-records) with selected evidence when available. Give the source location for each material correction. Keep disputed or unsupported claims visible. Distinguish a check against the draft from an independent fact check.

## Voice calibration

If the user provides a sample of their writing, analyze it before rewriting.

Look for:
- sentence length distribution
- paragraph openings
- diction level
- punctuation habits
- contraction habits
- tolerance for fragments
- how they transition
- how they joke, hedge, qualify, or refuse polish

Match these patterns without copying phrases or importing ideas. Voice is selection and rhythm, not costume.

For essays, criticism, interviews, or creative nonfiction that would benefit from
positive examples, load `writing-craft-library` and at most two relevant cards.
Use them to address a specific problem, including deciding to leave a passage
alone. Keep the user's voice and the strictest preservation contract primary.
Deliberate repetition and sustained long sentences can be effective; no count or
punctuation pattern justifies an edit without a problem in context.

## Genre-specific guidance

### Research and academic writing

Load `references/academic-writing-audit.md`. Preserve defined terminology and meaningful repetition; never spin technical synonyms to make prose appear human. Retain uncertainty, study boundaries, statistical qualifications, and AI-use disclosures. Flag unsupported claims or suspect references separately instead of polishing them into authority. For new manuscript development or evidence repair, use `research-paper-authoring`; a copyedit alone does not certify the research.

When a comparison reverses across conditions, [say which approach did better where](references/academic-writing-audit.md#results-that-reverse-across-conditions) and give the source values that support each comparison.

### Docs and technical writing

Humanize for clarity, not personality.

- Preserve code blocks, CLI commands, flags, paths, URLs, API names, and headings unless wrong.
- Replace passive/abstract process prose with direct instructions.
- Prefer progressive disclosure: start with the useful action, then detail.
- Avoid fake warmth. Good docs sound like a competent person saving the reader time.
- If editing a file, tell the user to review with `git diff` or show the diff.

### Emails, memos, operational writing

- Cut throat-clearing and fake enthusiasm.
- Put the ask or decision near the top.
- Keep the sender's authority level intact.
- Do not over-soften conflict. Clear is kinder than padded.

### Essays, newsletters, criticism

- When an edit permits reflow, read a short follow-up in the same paragraph as its setup, with both sentences intact. If it finishes the thought, narrows a claim, or lets a joke land in the writer's voice, keep them together. Alonso prefers this in his essays when repeated breaks give every line the same emphasis. Keep a break that changes speaker, scene, or direction, or buys a deliberate pause. Honor requests for fixed formatting.
- Before cutting a repeated word across a break, check what it refers to on each side. A critic may carry a word from a scene into a judgment of the performance. Before cutting a qualification, check who knows what at that point. A later interview or observation may have changed the writer's mind.
- For examples of these decisions and their limits, see [Paragraphs, transitions and endings](references/paragraphs-transitions-endings.md).
- Preserve alive paragraphs and use them as the tonal anchor.
- Let time move sideways when the form allows it.
- Replace abstract escalation with one concrete image, room, institution, behavior, quote, or contradiction when already available.
- Do not make every paragraph quotable. That is another machine smell.

### Screenplays and creative prose

Use `references/creative-writing-audit.md` for the detailed Scammell pass. Short version:

- Cut objects vaguely "humming" unless the sound is concrete and story-relevant.
- Replace "That lands" with a room reaction, silence, interruption, avoidance, mistake, or changed behavior.
- Fix word-batting dialogue where characters trade labels without pressure or stakes.
- Replace adjective-fragment portraits and noun-pile settings with details that reveal selection.
- Preserve the marks of the writer wrestling with the material. Perfect structure without residue feels dead.

During the final read, use the [story-fact check](references/creative-writing-audit.md#story-fact-check) on revised dialogue, narration, and action.

## Detector-aware work

Only enter a detector loop when the user explicitly supplies a detector result or asks for controlled detector research. Load `iterative-ai-detector-humanization`. If Pangram is involved, also load `references/pangram-4-detector-guidance.md`.

- Treat detector output as probabilistic diagnostic evidence, not proof of authorship or misconduct.
- Establish the writing process first: human draft, AI-polished draft, materially co-written draft, or predominantly AI-generated draft.
- Recover the author's real language, choices, notes, examples, and process residue instead of adding synthetic quirks.
- Authenticate the exact edition or source file before interpreting a scan. Preserve and record PDF extraction, OCR, conversion, cleanup, and other preprocessing; do not scan an unverified pirated or transformed copy as if it were the submitted work.
- Use flagged spans as pointers and read their context. Pangram 4 uses overlapping document windows and sentence-level postprocessing, so isolated-sentence edits can move neighboring labels.
- For Pangram, treat 50 words as a hard floor, not a reliable excerpt length. Use full prose and note reduced certainty below 150 words on 4.1. Record whether a result came from an excerpt or full context.
- Accept AI-Assisted/Mixed when it accurately reflects substantial AI involvement. A model pass should not launder provenance into a Human label.
- Keep the detector/version, input scope, and formatting cleanup fixed across scans. Never infer causality from a single score movement.
- For academic, employment, publication, or reputational decisions, require drafts/version history, notice, an author response, and an appeal path. Also audit who was selected for scanning; human enforcement can be biased even when a benchmark error rate is low.
- Do not flatten non-native, neurodivergent, or otherwise idiosyncratic language to satisfy a detector. Older detectors showed severe non-native-English false positives, but that 2023 study predates Pangram; use it as a fairness warning, not a current-product verdict.
- Before uploading student work, confidential manuscripts, or unpublished material, confirm authorization, retention/privacy terms, and applicable institutional or legal rules.
- Stop after two detector-driven passes by default or sooner when further improvement requires original human material.

Do not use tokenizer attacks, Unicode tricks, typo spam, synonym spinning, translation-roundtrip laundering, filler, fragment spam, random italics, or invented details. Pangram 4 explicitly trains a humanizer head on common evasion transformations, and these moves damage the work regardless of whether a weaker detector reacts to them.

## Output rules

For Alonso's English prose, use straight double quotes (`"`) and straight single
quotes and apostrophes (`'`). On the final pass, convert `“` and `”` to `"`, and
`‘` and `’` to `'`, throughout editable prose, including dialogue, contractions,
and possessives. Preserve verbatim source quotations and technical literals
exactly. Follow any explicit request for different typography.

Default:
- Return the revised text only when the user asks for a practical humanization.
- Preserve markdown structure unless the user asks for reformatting.
- Do not wrap the whole answer in a code fence unless raw markdown copy/paste is required.

When useful or requested:
- Briefly list what changed.
- For file edits, show or summarize the diff.
- If the text cannot be made genuinely human without new material, say exactly what is missing.

## Supporting references

- `references/academic-writing-audit.md` — scientific meaning preservation, citation/claim checks, and academic style limits informed by the IEEE Spectrum investigation and linked research.
- `references/ai-pattern-catalog.md` — full 29-pattern catalog from `blader/humanizer` / Wikipedia Signs of AI Writing.
- `references/load-bearing-claude-vocabulary.md` — corpus-based Claude-associated technical/PR vocabulary, limits, and cluster-level editing protocol from `louisabraham/load-bearing`.
- `references/creative-writing-audit.md` — Joshua Scammell screenplay and process-residue audit.
- `references/pangram-4-detector-guidance.md` — sourced Pangram 4 architecture, December 2026 version notes, scope, fairness limits, and detector-aware editorial protocol.
- `references/worked-example.md` — full before/draft/audit/final example.

## Attribution

This skill began as a Hermes port of [blader/humanizer](https://github.com/blader/humanizer) by Siqi Chen, MIT licensed, based on Wikipedia's "Signs of AI writing" guide by WikiProject AI Cleanup. The full original pattern catalog is preserved in `references/ai-pattern-catalog.md`. Later Hermes additions add routing, constrained-editing contracts, docs-specific preservation, the Joshua Scammell creative-writing audit, the `louisabraham/load-bearing` technical-prose cluster audit, and Pangram-informed detector safeguards that prioritize truthful provenance over score-gaming.

The academic mode adds evidence-preserving edits and source-status cautions; see its reference for attribution and limits.
