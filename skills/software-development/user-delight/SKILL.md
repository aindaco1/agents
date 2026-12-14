---
name: user-delight
description: Use when adding personality or delight to a working UI.
metadata:
  version: "1.0.0"
  author: Dust Wave
  hermes:
    tags: [interface-design, microcopy, microinteractions, motion, accessibility]
    related_skills: [interface-interaction-review, dustwave-design-references, open-design-studio, development-task]
---

# User Delight

Find a moment where the product can show it understands what someone just did.
Aim for one or two details a person would miss if they disappeared. A better
sentence can be the whole change. If every option adds friction, leave the
flow alone and explain why.

## Find the moment

Walk the requested path. Read nearby copy, inspect components and motion tokens,
and use any supplied design direction. Who is using this, what do they hope
happens next, and how often will they see it? Look at first use, a wait, a
precise gesture, recovery, or the point where work pays off. Ask only for
context that would change the choice.

If the control loses work or its behavior is unsettled, address that within
scope or flag it first. Use `interface-interaction-review` to settle a disputed
behavior. For a critique or design handoff, specify the trigger, feedback and
result. When implementation is requested and within your role, edit the actual
component and use the project's verification workflow.

## Choose the smallest detail that earns its place

| Start with | What to try | When to stop |
|---|---|---|
| Words | Replace “Done” with a result like “3 clips added to Rough Cut.” Use familiar terms, existing localization and details safe to show here. | If the words answer the user's question, let them stand. |
| A useful next step | In an empty cue list, offer “Add a cue at 01:24” at the current playhead. On a failed upload, identify what can be retried. | Only offer actions the product supports. Keep destructive choices literal and errors calm. |
| Feedback in place | When reordering, mark the insertion point for pointer, keyboard and touch input. Let the moved row settle into its new position. | Keep the next action available immediately. Skip flourishes on rapid, repeated work. |
| A distinctive detail | When someone assembles a first screening, turn the existing film thumbnails into a miniature program strip in running order. | Keep it recognizable on a return visit. Skip it if it adds a fetch, hides a title or competes with the next task. |

Borrow language from the people doing the work. A film crew might enjoy
“That’s a wrap” above the final shoot report. On every autosave it would wear
thin. Keep routine feedback quiet and reserve celebration for real milestones.
Skip automatic confetti, idle loops, bounce and forced pauses.
Use sound or haptics only where expected, optional and backed by visible feedback.

Match the project's motion preference. If it uses UI Craft's `MOTION_INTENSITY`,
keep 1–3 to copy, allow coordinated hover, focus and state transitions at 4–7,
and consider a signature detail at 8–10. Otherwise follow the existing interface.
Reuse the project's components and timing. Keep effects brief and interruptible.
Check for layout shifts, dropped frames and extra dependencies. With
reduced motion, show the same outcome immediately without decorative movement.
Never make an action depend on hovering, color, sound or completing an animation.

## Replay it

Compare the original and the change at normal speed, then repeat the action
quickly. Try the relevant keyboard and touch paths, reduced motion and a narrow
layout. Check focus and screen reader feedback. Announce meaningful changes
once. Avoid reading every intermediate update aloud.

For async work, simulate a slow response and a failure. Keep pending, confirmed and
failed states distinct. Show measured progress only. If a second edit follows
a save, the first response must never mark the newer edit as saved. Preserve
the user's input and an honest recovery path.

Show the before and after, the reason for the choice and any tempting extra
you skipped. Give a replayable check with the action and observable result.
Separate what you exercised from what remains proposed. Only report user
reactions you observed.

[Sources and credits](NOTICE.md)
