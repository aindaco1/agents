# Subtitles from a soundtrack

## Build the track for this cut

Inspect the streams and sample the picture using the [audio and sync guide](audio-and-sync.md). An empty subtitle stream list still leaves open the possibility of burned-in translations. If there is a legible translation, check its coverage and timing against the scene.

For a non-English-only brief, identify the spoken language by passage. Recordings heard in a scene may switch to English while the characters still speak another language over them. For a narration-only brief, follow the narrator. Check meaningful letters, signs and title cards against the picture and style their translations distinctly when the brief includes them.

Retain source words, speaker turns and times on the original film clock before translating. When using speech recognition, pair a speech-focused pass with a listen or independent pass across continuous scene audio. The latter can recover a quiet reply or the start of a line clipped by a detector. Restore absolute times after trimming or concatenating clips. Use the surrounding exchange to settle who is speaking, how names are used, and where one sentence ends. For competing readings of a dialect, compare the original mix with a longer clip and, if useful, a clearer channel or a dialogue-isolated copy.

## Separate speakers

Listen from the preceding turn through the following reply. Use the original words, a change in voice, the addressee, and a visible mouth or reaction to identify who speaks. A reverse shot can still carry the first speaker’s voice. A character can ask a rhetorical question and answer it. A recognizer can merge two people or split one person at a pause.

- For successive turns, time separate cues to each voice where reading time permits. Let the question end and let a silent reaction play before showing the answer. With rapid or overlapping voices, use two lines starting with `- `, in the order heard. Keep a wrapped sentence by one speaker free of speaker dashes.
- For three or more turns, give the third turn another cue. With locked slots, keep the prescribed times and turn order. Flag a slot that cannot hold the confirmed voices legibly. A one-line cue such as `Are you coming? -After lunch.` needs a speaker check even when the line is short.
- In a sweep, read consecutive cues together. Look for a reply attached to the end of the preceding speaker’s text, stray or unspaced dashes, greetings answered across a cut and narration interrupted by an on-screen voice. Review unmarked exchanges as well as marked ones. Speaker segmentation and source-language word times can locate a switch. Confirm the speaker and wording against the scene before editing.

## Song lyrics in SRT

When the track includes identifiable sung words, use italics and the single music note `♪` at both ends of the sung passage in each cue. Repeat the markers in each successive lyric cue so a viewer joining mid-song can recognize it. For a lyric that wraps within one cue, put the notes only at the outer ends and keep both lines italicized.

```srt
1
00:00:01,000 --> 00:00:04,000
<i>♪ The tide will turn</i>
<i>and carry us home. ♪</i>

2
00:00:04,200 --> 00:00:07,200
- <i>♪ Carry us home. ♪</i>
- Can you turn that down?
```

In a mixed cue, keep the speaker dashes in their usual positions and style only the sung words. Reserve the lyric markers for words actually sung, including their translation. Keep song titles, descriptions of music, and summaries of an unclear verse in their usual style. If the words are uncertain, check the soundtrack and flag the time. When checking the export, confirm the notes display, italics cover wrapped lyrics, and the next spoken line returns to its intended style.

Spot lyrics to the sung phrase in this performance. Listen for its first syllable, the end of its held note, the instrumental break and the next refrain. A studio recording or printed verse can establish the words while the film cuts, repeats or masks a phrase. Check each return separately, including under dialogue and in the end credits. Keep a clearly spoken line over the song on its own timing. After an unrelated repair, compare any previously approved song timing with the delivered track.

## Check what the SRT leaves blank

Compare the **exported track** to speech activity from the same audio and time origin. Use independent evidence, such as a voice activity detector run on the original soundtrack. Activity derived only from accepted transcript segments inherits the same omissions. For a full generation pass, include the opening, gaps between cues and the end of the film.

The bundled checker accepts a UTF-8 JSON array of `[start, end]` pairs in seconds, such as `[[12.40, 14.20], [14.55, 16.10]]`. Convert sample indices using the detector's actual sample rate and add the clip origin if applicable. Run from the skill directory.

```sh
python3 scripts/check_srt.py "Film.en.forced.srt" --speech-regions speech.json
```

Review windows are ranked by uncovered speech time. Overlapping detections count once. Bursts at most one second apart within the same subtitle gap are grouped. The default threshold is 1.5 seconds of detected speech per window. Lower it with `--min-uncovered` to inspect short calls or replies. Findings are prompts for playback. English speech, music, crowds and dialogue already translated on screen can all produce legitimate blanks. A visible cue can also cover one speaker while omitting another.

Open candidate windows with enough lead-in and tail to hear the exchange. Sample some unflagged quiet passages and language changes too. If independent speech timings are unavailable, inspect the uncued intervals against the soundtrack directly. Review repeated stock phrases, long strings of syllables and generic greetings that fall over silence or credits. Re-export after edits, rerun the checks and state the scope of playback and any remaining uncertainty.

## Repair a reported omission

1. Reproduce the gap using the exact movie and the sidecar the viewer loaded. Find the previous and next verified spoken cues. For a child’s call or a one-word reply, listen inside existing cues and in pauses too short to trigger the speech detector. Listen and inspect the scene between them, allowing for silence before the missing conversation begins.
2. Recover the turns from the original audio. For a fast or overlapping exchange, compare short clips straddling the turns with a longer uninterrupted reading. Keep only supported wording and timecode the uncertainty. Keep unaffected cue text, styling and times stable while renumbering the export.
3. Replay the entire passage with the corrected SRT selected. Check every new cue and its speaker, then confirm the subtitles clear and the next existing cue still lands correctly. If the same recognition failure is likely elsewhere and the brief allows a wider pass, check similar gaps.
4. Preserve the viewer's sidecar name, including a name they changed after delivery. Compare against the previously delivered version before replacing it. Carry forward independent edits or deliver a distinct revision if they conflict. Reopen the saved file and verify the corrected cues. For requested duplicate copies, compare the bytes at each destination after writing.

## Correct an early or extra subtitle

Play from the lead-in through the next reply with the current sidecar selected. Locate the first audible word against the picture. A question, a silent reaction and a quiet answer can look like one turn in a transcript. If the answer appears twice and the voice says it once, remove the unsupported copy. If the only cue is early, move it to the voice. Keep the question and the intervening silence intact. Check the same pattern elsewhere within the requested pass, then replay the saved revision at normal speed.

Check **both sides** of the valid line. A stray can be a paraphrase, an unrelated remark, or the last few words shown again after the voice stops. Count the audible utterances. Preserve actual echoes, repeated calls, and writing carried continuously through a dialogue change. Check a seemingly empty interval for a low voice, a second language, a lyric, or readable writing before clearing it.

For a full-film sweep, compare cue entrances with the film audio throughout each reel or continuous scene. Use quiet lead-ins, adjacent near-duplicates and disagreement between speech timings and cue times to find candidates. Confirm the first sound belongs to the relevant speaker. A detector can miss a whisper or mistake music for a voice. Correct individual entrances when the following lines already land. Investigate edition drift when several independent anchors move together. Replay edited passages with the saved sidecar, including the silence around a removal.
