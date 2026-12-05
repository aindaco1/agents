---
name: open-design-studio
description: Use when designing with Open Design templates or systems.
metadata:
  version: "1.0.0"
  author: Dust Wave
  hermes:
    tags: [open-design, design-systems, prototypes, presentations, motion]
    related_skills: [dustwave-design-references, interface-interaction-review, web-application-builder]
---

# Open Design Studio

Use Open Design when a brief calls for a reusable visual system, an interactive
prototype, a slide deck, or a motion study. Start with the intended audience,
the action or decision the artifact should support, and the requested delivery
format. Carry forward existing project tokens, components, content, and any
references the user chose.

## Choose the source material

Search the local catalog from this skill's directory. The first column gives
the package ID and the second gives its entry file. An exact ID sorts first.

```sh
python3 scripts/catalog.py template mobile wireframe
python3 scripts/catalog.py template simple-deck
python3 scripts/catalog.py system warm-editorial
```

Read the selected template's `SKILL.md` for its intended output, seed,
dependencies and preview entry. Open its examples for visual comparison.
Read the system's `DESIGN.md`, then follow its `manifest.json` to the compiled
tokens and relevant component examples. A greybox can use the template alone.
For a project with an established system, use the project's own tokens with the
chosen layout. Use `dustwave-design-references` when a real-world precedent
would help settle a particular choice. [Catalog setup and pinned sources](references/catalog.md)

## Make and inspect the artifact

- **Visual direction.** The Design Director and Visual Designer can turn reference
  evidence into a project `DESIGN.md`. Record which typographic, spacing, color,
  component and motion decisions apply, where they came from, and how to check
  them on the intended surface. For a reusable Open Design system, also supply
  the package manifest and matching `tokens.css` following the authoring guide.
- **Prototype.** The UI Designer or UI/UX Engineer chooses a flow and sketches
  the necessary states. The Frontend Developer can adapt a seed in the target
  project. Exercise the primary action, keyboard focus and narrow layout in a
  browser. Use `interface-interaction-review` for a disputed control. Pass an
  approved prototype to `web-application-builder` for a requested production app.
- **Slides.** The Presentation Designer selects a template for the audience and
  decision. Replace sample claims with sourced content. Test navigation and
  text fit at presentation size. If the user requested slides or a PDF in a
  particular format, export and open that file before handing it over.
- **Motion.** The Motion Designer sets the aspect ratio, duration, key beats and
  reduced-motion treatment. Inspect the first frame, transition and loop seam.
  For a requested video, render and inspect the actual encoded file.

Work in the user's project or a fresh output directory. Keep source credits and
check the selected assets' own terms before redistributing them. When working in
Open Design itself, use the project's active system and preview entry. Outside the
app, read the same files explicitly and preview the artifact with its native
viewer. Hand off the editable output, template and system IDs, deliberate
departures from the references, and the checks performed.
