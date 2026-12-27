---
name: dustwave-flowplan-equipment-intake
description: Use when adding or correcting Dust Wave gear in Flowplan.
metadata:
  version: "1.0.0"
  author: Dust Wave
  hermes:
    tags: [flowplan, equipment, inventory]
    related_skills: [flowplan-workspace, dustwave-equipment-intake]
---

# Flowplan equipment intake

Use the shared owner defaults, identification and duplicate checks, kit grouping, photo preparation, manual checks and body template in the sibling `dustwave-equipment-intake` package. Read its `references/photos.md` when handling photos. Only those content rules apply here. Skip its Notion adapter, schema and upload instructions. Keep wish-list items out of inventory. Load `flowplan-workspace` before the first Flowplan lookup or change.

From the installed `flowplan-workspace` skill directory use `python3 scripts/flowplan.py inventory "model or ID"` to check current names, locations, types, schema and stamps. The client uses a separate FLOWPLAN_EQUIPMENT_TOKEN or private file ~/.config/dustwave/flowplan-workspace/equipment. Never use a wiki key for writes. Confirm the exact physical unit. A shared name alone cannot establish identity.

Prepare a private JSON plan outside the repositories. Generate a fresh request UUID once per operation. Use actual live values in place of the examples.

```json
{
  "request": "a00ea53c-894e-4bdc-86f9-59b32855085c",
  "schema": 1,
  "name": "Verified kit name",
  "location": "Dust Wave",
  "types": ["Camera"],
  "append": "## How we use it\n\nVerified use and setup.",
  "files": [{"path": "front.png", "caption": "Front view"}, {"path": "manual.pdf"}]
}
```

- For corrections add `"existing": {"id": "ROW_UUID", "stamp": "CURRENT_STAMP"}` and include only the intended changes. Types replace the list. Prose and media append. Use the authorized UI for replacing existing body content. Do not change schema, checkouts, relationships or historical values.
- Use supplied private files or verified manufacturer manuals with a source link. Photos may be JPEG, PNG or WebP. Limit files to 6 MiB each and 10 total within 12 MiB encoded. Keep names and paths out of logs. Omit unused fields.
- Run `python3 scripts/flowplan.py intake /private/plan.json`. Review the preview, including possible duplicates. The Dust Wave location puts a named item in the public equipment catalog. Only proceed for authorized inventory, never a test or a proposed purchase.
- Apply the reviewed bytes with `python3 scripts/flowplan.py intake /private/plan.json --apply PLAN_HASH`. A timeout calls for an identical retry with the same request and hash. On conflict inspect the row and staged files before preparing another operation. The client reads back the saved row. Check the returned link for media rendering and report any unverified details. Do not create a reservation or send a message.
