# Private capture

For a pilot, make a separate scope file. This example uses fictional IDs. Use Notion data source IDs for tables and page IDs for records. The optional `only` list restricts each table independently. **Omitting it selects every accessible row in that table.** Omit whole tables outside the scope. Each table accepts only `name`, `id` and an optional nonempty `only` list. Invalid selections stop the capture before any requests. List standalone pages under `pages`. Nested pages and outgoing links do not automatically expand scope.

```json
{
  "tables": [
    {"name":"Projects","id":"11111111111111111111111111111111","only":["22222222222222222222222222222222"]},
    {"name":"Tasks","id":"33333333333333333333333333333333","only":["44444444444444444444444444444444"]}
  ],
  "pages": []
}
```

Use the current Notion connection for read-only discovery where possible. The standalone capture script needs a locally injected `NOTION_TOKEN` with read access to the selected sources and related data. An authenticated MCP connection does not imply a reusable token. If no suitable credential exists, continue with inventory, scope preparation, an existing snapshot or a fictional rehearsal. Never request a token in chat.

```sh
umask 077
mkdir -p "$P"
python3 "$S/scripts/capture.py" "$P/scope.json" "$P/snapshot"
```

The only POST is a read query. The script uses Notion API version 2026-03-11, follows query and property cursors, retrieves page Markdown, copies recognized hosted files by SHA-256 and preserves external links without crawling them. Compare expected table and property counts against the inventory. Missing access can look like empty relations. Capture is sequential and is not a transactional snapshot. Use `--resume` for an interrupted capture with the same scope. Use a fresh directory for changed scope, schema, permissions or a new final capture. On truncation or missing blocks, resolve access or split out the affected content before accepting the batch.

Snapshots and packages contain private plaintext. Keep them on trusted storage. CSV values come from untrusted records. Avoid opening raw CSV in a spreadsheet that evaluates formulas. Review links and access before sharing. The ZIP is for a supported importer. Retain the snapshot separately for repair.

## What survives

- The snapshot uses `format: 1`, `tables` with `name`, `id`, Notion property `schema` and `rows`, plus standalone `pages`. Each record carries an ID, Notion properties and Markdown. See the demo generator for an offline example. A stock Notion ZIP is not this snapshot format.
- Each row gets a stable `Notion source ID`. Keep it through reconciliation. Titles may be shortened or disambiguated for paths. An end date gets its own column where present. Timestamp fields also retain the raw source value. Check timezone and minute precision after import.
- Formulas and rollups are static snapshots that may be partial. Rebuild from definitions and compare with fresh source values. People appear as text. File properties use names and body links. Check unsupported blocks, hierarchy, internal links, covers, icons and partial file handling.
- Independently inventory views, filters, templates, permissions, guest shares, automations, comments and history. The scripts do not transfer these. Recreate needed features and test access before inviting users.

[Notion data source queries](https://developers.notion.com/reference/query-a-data-source) · [Page properties](https://developers.notion.com/reference/retrieve-a-page-property) · [Markdown](https://developers.notion.com/reference/retrieve-page-markdown)
