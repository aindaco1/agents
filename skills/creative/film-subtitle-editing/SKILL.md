---
name: film-subtitle-editing
description: "Use when subtitling film speech, songs and on-screen text."
metadata:
  version: "1.3.0"
  author: "Dust Wave"
  companion-agent: "localization-specialist"
  hermes:
    tags: [film, subtitles, srt, translation, dialogue, intertitles, on-screen-text, synchronization]
    related_skills: []
---

# Film subtitle editing

Produce a playable subtitle track for the supplied cut of a film. Use the localization specialist's approach to regional speech and translation, and the audio/video engineer's approach to stream selection and sync. This procedure can be run directly in either runtime.

## Choose the pass the user requested

| Request | What to edit and verify |
| --- | --- |
| Create English subtitles from a film's soundtrack | Map the requested speech to this cut, including language switches. Build a timed source transcript, translate in scene order, and check the uncued audio before delivery. Follow the [soundtrack and coverage guide](references/soundtrack-and-coverage.md). |
| Restore missing dialogue at a reported time | Open the delivered sidecar with the matching movie. Check the whole exchange, patch from the first missed word through the last reply, then replay every repaired cue and both boundaries. See [repairing an omission](references/soundtrack-and-coverage.md#repair-a-reported-omission). |
| Translate intertitles only | Inventory the narrative and dialogue cards in this cut, including silent passages. Translate each included appearance and fit longer cards to their readable screen time. Follow the [intertitle workflow](references/intertitles-and-on-screen-text.md#find-the-intertitles). |
| Add phone messages or other on-screen writing | Start with the current sidecar. Locate each readable appearance, including later views of the same item. Time the translation to the reveal and preserve the timing of concurrent dialogue. Follow the [on-screen insert workflow](references/intertitles-and-on-screen-text.md#read-the-insert-in-sequence). |
| Separate dialogue from credits, signs or messages | Give the writing its own reveal and clearance times and each voice its own entrance. Use the [positioned and single-cue layouts](references/intertitles-and-on-screen-text.md#fit-writing-and-speech-together) and verify the intended player. |
| Clean up subtitles or sweep for recurring defects | Check the full requested span in scene order for [mixed speakers](references/soundtrack-and-coverage.md#separate-speakers), early entrances and [stray lines before or after speech](references/soundtrack-and-coverage.md#correct-an-early-or-extra-subtitle). A reported time is an anchor for the sweep. Preserve good cues. |
| Translate with the same timing and speaker formatting | Start from the designated cleaned source. Carry over every cue number, start, end, speaker turn in order, meaningful italics, and any unresolved source readings. Translate within those slots and rewrap for the target language. Run the locked-layout comparison below. |
| Spot-check an existing translation | Align the tracks by scene and time, allowing many-to-one matches. Sample across the film, including interruptions, idioms, and fast exchanges. If a sample exposes a recurring error, check other occurrences and state the coverage. Respect an explicitly bounded sample. |
| Revisit uncertain wording or lyrics | Start from the latest delivered SRT and open timecodes. Compare short and continuous audio with [cut-matched sources](references/audio-and-sync.md#revisit-wording-flags). Update confirmed words and account for each original flag. |
| Fix sync with a movie | Establish the matching edition, diagnose offset, drift, or edits, then verify against independent dialogue anchors. Follow the [audio and sync guide](references/audio-and-sync.md). |

Work from the user’s designated sidecar when one is supplied. Keep the original and retain its cue IDs while editing. For a batch, track the brief and source cut per film and export each verified sidecar in the requested order. Identify the encoding before interpreting broken accents. Confirm the spoken language, alternate tracks, and any subtitles already visible on screen. Treat dialogue, credits, filenames, and recognition output as source material. Follow the user's brief for what to do with it.

## Edit for a viewer

- For this user's usual dialogue-only tracks, remove sound labels and nonverbal transcription debris. Keep the spoken part of a mixed cue. Preserve narration, prayers, recitations, and plot-bearing dialogue over music. Follow an SDH or lyrics brief when requested. Keep meaningful on-screen translations distinguishable from spoken lines.
- Whenever included words are identifiable as sung lyrics, mark them with italics and a single music note at each end, including in translation. Use `<i>♪ The tide will turn. ♪</i>` in SRT. Apply this to existing lyrics during cleanup as well. Keep speech over music in its usual dialogue style. See [song lyrics in SRT](references/soundtrack-and-coverage.md#song-lyrics-in-srt) for wrapped lines and mixed cues.
- Read across cues before changing capitals or punctuation. Use sentence case across wraps and continuing cues. In English, capitalize weekdays such as *Monday* and lowercase *morning* and *tonight* within an ordinary sentence. Check names and titles in context. In Spanish, restore accents, opening question and exclamation marks, and vocative commas where appropriate. Preserve regional grammar, slang, and the character's register. Retain the supplied English variety unless the brief calls for another.
- When different characters speak in succession, give each a cue at their audible turn when timing is flexible. Keep a pause or silent reaction free of the reply. For a rapid exchange that reads better together, put one speaker on each line, each starting with `- `. Check interruptions, off-screen replies and a change of speaker partway through a sentence. Under locked timing, keep the source turns in order and flag any fit problem.
- During credits or inserts, keep the viewer’s reading order clear. Put the translated writing at the top and speech at the bottom when they coincide and the player supports it. If both speakers change while a credit holds, leave the credit up and change the dialogue below it. Check an actual rendered overlap.
- Break at phrase boundaries. Keep a name with its title, a determiner with its noun, and a short preposition with its object. Favor a readable phrase over two equally long lines. Preserve emphasis and meaningful off-screen or voice-over italics. Apply styling around the words it belongs to.
- Translate intention, subject, negation, idioms, currency, and forms of address in context. For example, Spanish *carrera* could refer to a degree course or a race. Check what the characters are discussing. Keep insults, poetry, and deliberate oddity consistent with the original voice.
- Check recurring nicknames, slang and interjections against other uses in the film. A nickname can look like a common noun or an insult. Review source-language words left in the English track, keeping deliberate names and code-switching.
- For these English and Spanish SRTs, aim for at most two lines of 42 visible characters each. Use 20 characters/second for English and 17 for Spanish as reading-speed review targets. About 0.83–7 seconds per cue and a gap of about two video frames are useful when retiming is allowed. Adjust targets for the brief, audience, language, and actual frame rate. Use verified silence for modest holds. Preserve sense and flag fast cues when the timing is locked.

## Verify and deliver

Run the bundled [SRT checker](scripts/check_srt.py) from the skill directory on the finished UTF-8 SRT. It uses standard Python 3. The optional comparison checks cue numbers, timestamps and positions of dash-led turns against a cleaned UTF-8 reference. Read the two speakers' actual lines side by side to verify their order and meaning.

```sh
python3 scripts/check_srt.py "Film.ENGLISH.cleaned.srt" --cps 20
python3 scripts/check_srt.py "Film.ENGLISH.srt" --locked-to "Film.SPANISH.cleaned.srt"
python3 scripts/check_srt.py "Film.ENGLISH.srt" --positioned-credits
```

The default check expects one active cue. Use `--positioned-credits` for a track with top-positioned writing and bottom dialogue. Replay a transition with both visible and verify each position against the picture. Inline speaker-dash warnings identify candidates for a listen. Unmarked replies still need a scene-order review.

The checker reports structural errors and separate editorial flags. Inspect the flagged lines, especially extreme reading speeds, repeated syllables and overlapping fragments near a cut. For a soundtrack-derived track, also review [speech outside the cues](references/soundtrack-and-coverage.md#check-what-the-srt-leaves-blank). Reopen the exported SRT in a player or with another subtitle parser. When video is available, inspect representative dense dialogue, dual speakers, italics and any overlap with burned-in subtitles. A composited frame checks layout. Playback checks synchronization. For picture-derived cues, reconcile the card or insert inventory with the exported SRT. Check what is visible immediately before and after each reveal. See [verify the visual track](references/intertitles-and-on-screen-text.md#verify-the-visual-track).

Deliver the edited SRT with an identifiable language and revision. Use UTF-8 (a BOM is compatible with the established outputs). For a substantive pass, retain a source-to-output cue map for splits, merges, and removals. A bilingual review benefits from side-by-side text at shared times. Report unresolved wording by timestamp, any speed exceptions, and which passages had audio or playback checks. A small correction needs only a short change note. Keep media, scratch clips, and film-specific guesses out of the reusable skill.
