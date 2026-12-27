# Rehearsal and verification

Keep related tables in one ZIP. Use a fresh isolated workspace with no outgoing automations, guest links or public shares. Check version and import limits before uploading. Compare the ZIP checksum against the ledger. Import once using the destination's own UI when authorized. Save the destination's report privately.

## Flowplan

For the Dust Wave fork, start with the private resumable importer documented in deploy/cloudflare/MIGRATION.md in the Flowplan checkout. Use the reviewed format 1 snapshot. Inspect its plan offline, preserve the ledger and resume the same job. Check identity mappings, scoped views, ranges, media and captions, assignments and comments, then verify an unchanged replay. The wiki reader is a reduced projection and equipment intake only edits inventory. Neither authorizes an import or replaces full destination readback.

### Generic ZIP route

Use the Markdown/CSV ZIP import with `flowplan.zip`, including the HTML type hints. Verify that the target build resolves records by source ID when titles repeat. Empty relation columns may arrive as text. Rebind them to the correct database. The ledger records omitted links for later repair.

Collect the full JSON for each imported table and standalone document in a separate directory, one file per page. Use authorized app access to the full `GET /api/pages/{id}` response without slim or window options, or the matching server's `pageData` function in a local rehearsal. Do not assume MCP Markdown or a public token API returns this internal shape. Check for all records and page bodies. Use the app's offline header `X-Flowplan-Offline: 1` for read-only refreshes where supported. Never copy login cookies into the skill.

```sh
python3 "$S/scripts/verify.py" "$P/flow" "$P/readback"
```

The checker expects unique page names, table schemas, rows and their cells. It checks the local archive digest, record IDs, titles, field presence, body presence, dates, numeric values, checkboxes, selections, contact fields, directed links, target tables and attachment filenames. To check bytes too, save copies downloaded from Flowplan under their imported names in a dedicated folder and pass `--files "$P/downloaded"` to the verifier. A mismatch or invalid input gives a nonzero exit. A structural match can coexist with missing source targets. Independently compare body formatting and contents, download and hash files against the snapshot, and check workflow behavior. Avoid claiming a full match from counts alone.

**Test two-way edits separately.** ZIP import can restore both directions as independent columns. For each Notion dual property, compare the sets of record pairs in both directions and reconcile discrepancies before choosing an authoritative side. In v0.14.3 enabling two-way mode creates a new inverse field. Give it a distinct name, compare it to the imported reverse column and test add and remove from both ends. Repoint dependent views and rollups. Keep the old column through sign-off. Leave intentional one-way links alone.

[Flowplan import](https://github.com/yannicschuller/flowplan/blob/v0.14.3/lib/zip-import.ts) · [Two-way relations](https://github.com/yannicschuller/flowplan/blob/v0.14.3/lib/two-way-relations.ts)

## Nootion

Use `nootion.zip` only for staging records and comparing content. Tests with v5.0.0 imported text IDs, records, dates and sample page text. Nootion treats text and Word documents as pages. The packager assigns these attachments a neutral extension and retains their names in body links. A sample text attachment imported on the correct record with this adjustment. Typed links, file copies and automatic inverse fields are not verified through this path. The Flowplan checker is specific to Flowplan.

For native relationship handling, evaluate Nootion's direct Notion importer in a separate empty workspace with the intended access boundary. Check what that importer will read before granting access. Do not import the ZIP and native copy on top of each other. Alternatively, in the staged copy create typed fields from the ledger's target tables and map every source ID to exactly one target ID before filling links. Compare each relation as a set, verify both directions, copy files from the snapshot and compare hashes. Confirm formulas, rollups, people, hierarchy and permissions separately. Mark incomplete if unverified.

[Nootion v5.0.0](https://github.com/btronquo/Nootion/tree/v5.0.0/apps/server/src/notion)
