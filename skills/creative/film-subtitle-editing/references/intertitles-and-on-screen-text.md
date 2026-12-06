# Intertitles and on-screen text

Use the supplied cut with its original picture timestamps. Disable optional subtitle tracks while reading the image. Look for any translation already burned into the print. For a non-English-only brief, skip text the viewer can already read in English, including a legible English rendering on a bilingual card. If the existing translation covers only part of an item, check what still needs conveying.

## Find the intertitles

An intertitle is a card the film cuts to for dialogue, narration or other information. A photographed letter, shop sign or phone inside a scene is a different request. For an intertitles-only track, use the card’s function to decide scope. Check opening and closing cards, chapter headings, restoration notices and “The End.” A mixed credit card may contain a title worth translating even when the cast list is outside the brief. Record borderline decisions once. The presence of a soundtrack does not change an intertitles-only brief.

1. Survey the picture from the first frame through the end. One useful pass is a chronological contact sheet of shot changes and stable holds. A second, independent pass looks for lettering across the timeline, including the intervals left blank by the first pass. Check dissolves, decorative cards, short flashes and consecutive cards sharing a border. Coarse sampling can miss a whole card between samples. A dark-background filter can miss a tinted, pale or illustrated card. A failed OCR result still needs a look if the frame resembles a card.
2. Give each appearance an ID. In a working cue map record the cut time, first readable frame, first frame after the text disappears, source transcription and resulting English cue(s). Mark excluded or illegible candidates with a short reason. A recurring card gets another occurrence even when its wording is identical. A single card can have several English cues.
3. Read a clear full-resolution frame. Crop or enlarge the text, compare nearby frames for damage, and try source-language OCR or contrast adjustment when useful. Check the result against the original lettering. Preserve accents, names, historical currency and the distinction between a character’s speech and the narrator. For an uncertain regional word, use the surrounding images and text. Translate only the meaning the source supports. Put unresolved readings in timecoded notes.
4. Start the translation when the card becomes readable and clear it when the card leaves. Divide a long card at sentence or phrase boundaries, distributing its time by reading load. For successive cards, protect the next reveal. Condense a short card first. If a small hold into the following shot is needed for readability, check that shot for new text, dialogue, or a reaction the hold would spoil, and record the exception. Check the actual frame times around fades and splices, especially with variable frame rates.

For a closer look at a candidate, extract a full-resolution picture into the working directory. Choose a timestamp from the survey. Step through the original cut to establish the edges of the card.

```sh
ffmpeg -v error -ss 00:01:20.500 -i "Film.mkv" -map 0:v:0 -frames:v 1 frame.png
```

## Read the insert in sequence

For a request about phone messages, find the composition, sent or received view, reopened message and inbox anywhere within the requested span. A shot or prop search can find a handset even when the screen is too small for full-frame OCR. Compare candidates with the surrounding shots, including inserts during an already subtitled conversation. A shot of someone holding a phone may carry no readable message.

Step through the reveal. Inspect the original frame alongside a crop from the sharpest exposure. Use adjacent frames to read scrolling or partly obscured words. Keep track of what the audience could read **at that moment**. A clearer reprise can settle the spelling, while the first shot still determines which words belong in its cue. For typing or scrolling, split at a meaningful new phrase if displaying the completed message would give the ending away. Clear text when it is replaced, hidden or cut away.

Identify the message body, selected sender or recipient, and any meaningful status separately. Translate a contact name or inbox label when it tells the viewer who wrote. Leave decorative icons, menu chrome and unrelated list entries out unless the brief includes them. Carry the translation across adjacent shots if the same writing stays visible. Give a later, readable return its own cue when the viewer needs to read it again. A few frames of a previously translated body loading after an inbox reveal may only allow time to read the sender.

## Fit writing and speech together

Track the writing from its first readable frame until it clears or changes. Track each voice from its own first word through the end of the phrase. A credit can begin in silence, span several speakers and remain after the last reply. A spoken sentence can carry across a credit change. If a voice reads the same words verbatim, one translation can serve both. Preserve additional spoken or written meaning and the established styling for full-screen cards.

**Top writing and bottom dialogue.** For opening credits or an insert over conversation, prefer two positions when the target player renders them. In an SRT for a compatible player, prefix the writing with the literal `{\an8}` and leave speech at the default bottom center. Italicize the translated credit or insert. Keep cue starts in chronological order and prevent collisions within either position. This credit stays up through a question, a pause and a reply:

```srt
1
00:00:10,000 --> 00:00:16,000
{\an8}<i>Photography by A. Silva</i>

2
00:00:11,300 --> 00:00:12,500
Which train are you taking?

3
00:00:14,100 --> 00:00:15,500
The last one.
```

**Single-cue fallback.** SRT players vary in positioning and simultaneous-cue support. If the player stacks, drops or prints the tag, or broad player compatibility is required, divide one active cue at each visual or spoken boundary. In the example, show the italic credit alone, then the credit above the plain question, then the credit alone through the pause, then the credit above the reply, then the credit alone until it clears. Keep each voice on its own display line or in its own timed cue. Condense the writing to fit. Where the requested format permits, a positioned ASS track can carry a dense sequence. Preserve the requested SRT deliverable.

Render frames before, during and after a shared interval. Check that both translations appear at once, each clears at the right time, and neither obscures faces, burned-in subtitles or essential lettering. Play through a credit change and a speaker change at normal speed. A parser and a player's subtitle-text readout cannot verify placement on the picture.

## Verify the visual track

Reconcile every in-scope occurrence with the exported file and account for gaps between detections. Record card or insert counts separately from English cue counts. Replay repaired inserts with sound through the cut before and after, including every return shot and speaker change. For a full card track, check the picture boundaries for each card, then play representative short, long, faded and adjacent cards at normal speed. Read the subtitles at viewing size. Report a brief flash, uncertain lettering or an intentional hold with its timecode.

For a repeatable check, sample known frames independently of the SRT. The optional [visual checkpoint checker](../scripts/check_visual_cues.py) compares these observations to the actual export. Save a UTF-8 tab-separated file with this header and one observation per row. Use SRT timecodes on the movie clock. `show` expects the complete translated visual line or lines, with wrapping ignored. `hide` checks that this particular text has cleared, allowing other dialogue. `clear` checks for an empty screen subtitle and takes an empty text field.

```tsv
time	expect	text
00:00:09,960	hide	Meet me at the station.
00:00:10,040	show	Meet me at the station.
00:00:12,200	show	Meet me at the station.
00:00:14,040	hide	Meet me at the station.
```

```sh
python3 scripts/check_visual_cues.py "Film.ENGLISH.srt" visual-checks.tsv
```

For the top-credit layout, run both checkers with `--positioned-credits`. The structural checker allows a top cue to overlap a bottom cue and still checks each position for collisions. A speech-coverage pass in this mode ignores top writing. For frame checks add an optional fourth TSV column named `position` and specify `top` or `bottom` in each row. At one shared time, check `show` for both texts. In a pause, check `clear` on the bottom and `show` on the top. Check the reverse when a credit clears during speech. With the three-column table, observations apply across both positions.

Choose points inside each translated part, on either side of a cut, and on both sides of any dialogue change. A speech cue at the right time cannot establish that an unrelated message was translated. The checker tests the specified text and times. Use original-picture review to establish what the viewer can read, and playback with the exported SRT to check styling and timing. Coverage depends on the full visual survey.
