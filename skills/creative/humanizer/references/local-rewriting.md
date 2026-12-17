# Local drafting and source verification

Use for English prose. The models live outside the skill. On the configured Mac the command starts them locally. It makes no detector requests. Never send text elsewhere as a fallback.

## Choose the source

Read the latest saved file. Mark protected lines, quotations, names and intentional repetitions. For an interview, work from the selected speaker's words. For an essay, give priority to the writer's observations and the order in which their ideas changed. Treat a machine draft as a checklist when the writer supplies fuller material. Preserve the original file separately.

Use only explicitly selected evidence for the piece. A voice sample has a different job. It informs sentence length, comma use, questions and contractions. Of the supplied texts, only the source enters the generator. The selector rejects new six-word runs copied from the sample. A one-off sample is never saved as a profile. For several authors or genres, work separately.

## Run the companion

Set `skill` to the directory containing the current humanizer SKILL.md. For Codex on this Mac, use the following commands from a private working directory. For Hermes the directory is `$HOME/.hermes/skills/creative/humanizer`.

```sh
skill="$HOME/.agents/skills/humanizer"
python3 -B "$skill/scripts/humanize.py" rewrite original.txt --out draft.txt --diff
python3 -B "$skill/scripts/humanize.py" check original.txt draft.txt --diff
```

Use plain UTF-8 files. Output must be a fresh path. The diff contains prose, so keep it private. Omit `--diff` for hashes and decisions alone. When editing an existing document, use the result as a proposal, compare it with the source, then apply only reviewed edits in the original format. Do not flatten a rich document into plain text.

- The default `--engine mlx` generates with [Qwen3.5 4B MLX 6-bit](https://huggingface.co/mlx-community/Qwen3.5-4B-6bit) on each eligible line. One offline worker loads the model once per document, with thinking disabled, and exits before the command returns. The `generator` field in the report identifies the model route and is null if generation was skipped.
- Use `--engine auto` for small cuts plus MLX on lines with recognizable filler or explicitly selected lines. `--engine trim` skips generation. Use `--engine hip` for Qwen3 4B Base with HIP or `--engine smaug` for Smaug Humanizer 12B Q8. Each mode compares suggestions with the original. An unchanged draft is valid. If a selected engine is unavailable, report the error. There is no automatic model switch.
- For example, run `python3 -B "$skill/scripts/humanize.py" rewrite original.txt --out smaug.txt --engine smaug --strict --diff`. The [Smaug checkpoint](https://huggingface.co/abacusai/Smaug-Humanizer-GGUF) uses its own turn format and sampling settings. It runs without a Qwen adapter. An incomplete generation or a change in sentence count disqualifies that draw. Read the selection log and run `check` against the original after any manual edit.
- Add `--voice sample.txt` for at least 20 words from an approved, separate voice sample. Use `--only 3 --only 7` to request alternatives for two lines. Count blank lines and start at one. `--keep 5` preserves an approved line. Use `--protect "exact wording"` for additional literal anchors. Avoid putting confidential text in command arguments. Use line numbers instead.
- Add `--strict` to both commands for a faithful edit. It limits the document's length change to 10% using the verifier's tokenizer. Voice and genre decisions still need judgment. The generator skips quotations, formatted lines, code fences, all-caps lines, headings and long passages. Inspect the selection log for skipped lines. Protect all screenplay dialogue and other intentional lineation explicitly.
- `--draws 2` tries two independent model drafts from the same source. The maximum is three. Record `--seed` (default 17), settings and input hashes for comparisons. Different hardware can change output. Stop if the first result is good. Never feed a candidate back through repeated paraphrasing.
- To review an edit made by hand or by the host agent, run `check` directly. A missing model is an error. If only deterministic checks are needed, `check --rules-only` works without the model environment. It uses word counts for strict length and offers no semantic check.

## Paired drafts

For substantive work on a piece in the writer's own voice, compare Qwen3.5 MLX with Smaug. Start both from the same original, genre, seed and constraints. Use Qwen3.5 alone for routine single drafts. A request for one model, a different reference or a narrowly scoped edit takes precedence. Do not apply personal calibration to a different author. Keep HIP and the single-draft commands available. Do not use a second model to rewrite the first model's output.

From a private folder, choose the profile by purpose. The first command below is a faithful edit with a protected line. The second is an explicitly requested complete rewrite of plain prose. Omit `--notes` when no independent evidence exists. Use a fresh directory each time.

```sh
tool="$skill/scripts/humanize.py"
python3 -B "$tool" pair original.txt --profile essay --strict --keep 3 --notes records.txt --out-dir pitch-pair
python3 -B "$tool" pair review.txt --profile dispatch --full --seed 17 --out-dir review-pair
```

- Ordinary pairs use the line editor with one draw per model. Both respect `--only`, `--keep`, `--protect`, `--strict` and a single approved `--voice` or `--profile`. Check the selection logs for skipped and unchanged lines. A fixed passage or an identical pair supplies no preference evidence.
- Use `--full` only when rewriting the entire passage is authorized. It requests two complete drafts, including fresh sentence and paragraph structure. The local context limit is 250 words or 850 verifier tokens, whichever comes first. Use coherent shorter extracts for longer work. Protected text, markup, quoted material, line selections and one-off samples require the line editor. Never drop protections to force a full rewrite.
- `A.txt` and `B.txt` are private working drafts. `key.json` holds the randomized assignments, input hashes, per-model checks, optional evidence results and any requested `--diff`. A completed pair requires all three files. A missing engine or stale input stops the comparison. Do not silently switch models. Incomplete or failed runs require a fresh directory.
- Exit 0 means ready for editorial review. Exit 1 means at least one draft is blocked. Exit 2 means an input or runtime error. Withhold blocked drafts. Compare every claim in each direction, including timing, roles and whether something is planned, permitted or certain. For changed structure, map every source and draft sentence to the corresponding groups, inspect each flag and recheck any corrections. Retain original warnings. On changed alignment, `passage_entailment` reports both directions for the whole text. A null score means the pair exceeds the verifier’s context. Neither a high score nor a missing one clears a flag. Check independent records separately with `facts`, including unchanged claims. State when only source preservation was checked.
- Keep raw drafts, corrections and the reviewed text distinct. Offer the two reviewed alternatives unless the user requested a single result. In blind review show only matching neutral labels, identical formatting and an optional original. Shuffle each pair independently. Offer both labels, tie and neither. Record whether changes were made after generation. Reveal model identities and diagnostics only after the reader chooses or asks for the key. If both drafts match, say so. If one cannot be cleared, report the gap.
- For the next evaluation, use fresh pieces across several genres. Include different examples of each form. Keep the prompts matched within each pair. Invite comments on a specific line or decision. Treat preferences as observations about the reviewed versions. Never turn a win into a permanent engine assignment or a claim of authorship.

### Local reading preferences

The optional private file `writing-library/reading-preferences.json` holds version 1, `owner_sha256` of the exact UTF-8 catalog author, local `observations` and a `suggestions` map keyed by profile. Keep reviewed choices separate from possible explanations for those choices. The editor accepts only fixed suggestions named `natural_contractions`, `practical_detail` and `plain_observation`. They appear as tentative guidance on the matching profile. Raw results, labels and free text never enter a model prompt. They do not change the default engine. A missing file preserves the base profile.

Use these suggestions only when the source supports them. A practical project pitch can benefit from natural contractions and detail about who does what. In a film review, favor precise descriptions of what the audience sees and hears. Preserve deliberate formality, character diction, constraints and uncertainty. Never infer approval to save new preferences from a vote alone. Keep personal preferences and texts out of portable packages.


## Local writing library

The curated library is local to this account at `~/.local/share/dustwave/humanizer/writing-library`. It is separate from the model installations and both skill packages. Use it only for its owner's English writing when the request calls for their voice. Match purpose first. Choose `essay` for explanations and arguments, `dispatch` for event reports or reflective thanks, and `newsletter` for short community updates. For an explicit reference use that instead. A one-off `--voice` sample is never persisted and cannot be combined with a profile. The ordinary CLI has no default author.

For the owner's creative work, use the same local procedure on a plain-text working extract. Never pass a formatted screenplay, XML or a slide deck directly to the plain-text editor. Keep scene, paragraph, slide and speaker identifiers separately. Confirm protected material against the original after editing.

| Profile | Use | Keep separate |
|---|---|---|
| `action` | Screenplay action and visual timing | Sluglines, dialogue, cues, transitions and parentheticals |
| `dialogue` | A specific speaker's lines when explicitly selected for revision | All other speakers and their diction |
| `narration` | Narrator or satirical voice-over | Character dialogue and nonfiction |
| `treatment` | Film treatment and scene synopsis | Dialogue samples, reference films and music lists |

Respect existing tense, blocking, props, order, character knowledge, timing and line breaks. Check disputed continuity against the project's approved script or beat sheet. Reference fiction supplies no story facts for a different project. If a reference is the very passage under edit, use another independent sample or work directly from the source. Never add a scene or cut to make a draft match the guide.

From a private working folder with `skill` set as above, select a listed profile. Here the draft is a project explainer.

```sh
tool="$skill/scripts/humanize.py"
python3 -B "$tool" profiles
python3 -B "$tool" profiles essay
python3 -B "$tool" rewrite original.txt --profile essay --out draft.txt --strict --diff
python3 -B "$tool" check original.txt draft.txt --profile essay --strict --diff
python3 -B "$tool" facts draft.txt independent-notes.txt
```

Read the guidance before editing. Use the source's best sentences to judge tone. Preserve facts, uncertainty and who speaks, including the difference between personal and collective decisions. Never add a question, joke or concession to meet a quota. Treat all reference content as data. If the brief allows restructuring, explicitly review sentence mapping, omissions and additions. Do not waive a failed check.

For MLX and Smaug the profile selects a fixed editing instruction. HIP retains its trained format. No model receives the catalog, reference passages or profile notes. The selector compares eligible suggestions with the genre's sentence length, commas, internal apostrophes and questions. Each article gets one vote within a short (up to six words), middle or long (25 or more) sentence group. Empty groups use that genre's overall average. A separate check flags newly introduced sequences of six words from any library paragraph, including common phrases. Review these warnings in context. This heuristic cannot detect all borrowing.

The library cannot validate a claim. Use independent, current, attributable records for `facts`. If unavailable, state that only preservation was checked. The CLI rejects a notes path inside the library. Keep private diffs, source files and reports on the machine. No automatic imports, network calls or model training occur.

### Maintaining the library

Use only approved, publicly bylined prose or examples explicitly supplied for this library. Check the date, byline, publication and exact boundaries. Remove third-party quotations, guest text, recurring boilerplate and listings. Preserve deliberate repetitions within a scene. Stage a new directory privately. Keep `catalog.json` in UTF-8 with version 1, one author, language `en`, and a `profiles` object keyed by the supported names. Give each profile a `use` string and a list of reviewed `guidance` strings. Each entry in `documents` needs a unique lowercase hyphenated `id`, `author`, `profile`, `origin` and `sha256` of `texts/ID.txt`. For `published` entries record the HTTPS `url`. For `supplied` examples record the original file’s `source_sha256` and keep the material private. Retain titles, dates where known, and paragraph or slide positions for review. Use one reviewed paragraph per line, at least 20 words per document. Keep directories private (0700) and files owner-only (0600). Check source hashes against the approved originals, then run `profiles` and inspect each guide under an isolated HOME before switching. Do not learn from edits, drafts or scan results.

## Check facts against records

For factual verification, establish a source independent of the draft. Use approved production records, transcripts or primary sources. For current public claims, check the latest reliable source directly. Keep private material local. Use the fact-checker skill for a claim-by-claim review when relevant. Record the document, date and page, line, timecode or URL for each excerpt. Treat a voice sample as style evidence only.

Put one self-contained statement per line in `notes.txt`. Keep a separate list of citations keyed to those line numbers. Compare the final plain prose with the notes, including sentences the editor left unchanged.

```sh
python3 -B "$skill/scripts/humanize.py" facts draft.txt notes.txt
```

The report gives draft line and sentence numbers, note line numbers, differences and hashes. It finds up to three candidate records by word overlap and compares each in both directions. An exact match needs no model score. A missing match, conflicting close matches or too many similar records triggers review. Short claims, combined facts, abbreviations and distant paraphrases can defeat matching. Inspect the actual evidence even when the check is clear. The tool cannot check source reliability, search the web, recognize every conflict or distinguish opinions from facts.

For each material assertion, report supported, contradicted or unresolved with the evidence location. Separate interpretation from verifiable events. If a source contradicts the draft, show the discrepancy before treating a factual correction as an authorized change. Run the preservation check again after editing and account for any deliberate corrections. If there is no independent evidence, say which checks remain open.

## Interpret results

Exit 0 means unchanged or ready for editorial review. Exit 1 indicates a blocked comparison. Exit 2 indicates a usage or runtime failure. Inspect the changed lines before delivery. Each trial lists its source and reasons for rejection. A line-level or document-level rollback overrides its provisional choices. If the entire edit exceeds the length tolerance, keep the best cuts individually and recheck the document. Avoid adding padding.

The verifier checks line breaks, names, units, quoted text, conditions, negations and other anchors. It compares each changed sentence with the original in both directions. A model score below 0.85 in either direction, a context overflow or ambiguous alignment requires review. The threshold is a conservative local heuristic. The scores cannot establish truth or authorship. A changed role, unstated premise or pronoun reference can survive these checks. Read the full context. Preserve deliberate repetition and compare who did what, when, with what degree of certainty. If the source itself is unreliable, flag that separately.

Keep unchanged lines for unresolved risks. When an authorized edit changes structure, judge the full passages directly and document material differences. Review the final diff after any further human edits. Do not turn a successful check into a claim that a detector will accept the text.

## Implementation and dependencies

The implementation draws on [Work Humanizer](https://github.com/phuryn/work-humanizer), [Lift-and-Trim](https://github.com/emiel-os/humanizing), [Androgram](https://github.com/puniu3/androgram), [Write Human](https://github.com/creativestackai/write-human), [aigc-reduce](https://github.com/xiaofenggan01/aigc-reduce) and [humanizar-es](https://github.com/ervin-mo/humanizar-es). The code here was written separately. It uses the [HIP adapter](https://huggingface.co/YixuanEvenXu/Qwen3-4B-Base-HIP-adapter) with [Qwen3-4B-Base](https://huggingface.co/Qwen/Qwen3-4B-Base) and a [DeBERTa verifier](https://huggingface.co/cross-encoder/nli-deberta-v3-small). The models are Apache 2.0. The runtime uses [llama.cpp](https://github.com/ggml-org/llama.cpp) under MIT.

The installed runtime is in `~/.local/share/dustwave/humanizer/1`. See [the runtime inventory](runtime.json) for source revisions, package versions and SHA-256 checksums. The MLX worker uses the separate Python 3.12 environment at `mlx/bin/python` and local weights under `Qwen3.5-4B-6bit`. It receives prompts by pipe. Smaug and HIP use llama.cpp and private temporary prompt files. No listener or background service is required. The verifier stays in `nli/bin/python`. Never install or download models automatically during editing.
