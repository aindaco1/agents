# Dust Wave pilot

Select one project, linked tasks and a subtask, a document, notes, a person and an expense. Include an equipment request with several items and a date range. Exercise a self-link, duplicate names, an attachment and a large project separately. Use the private source map for IDs if supplied. Recount live data before migration. Keep sensitive people and expenses private.

## Flowplan formula candidates

Create separate live formula fields. Keep imported values as controls. The following expressions passed local tests against the v0.14.3 formula evaluator. Confirm the exact field types and names in the pilot.

**Opportunities → Rolling first** depends on an exact tag in a multi-select. Reserve the vertical bar delimiter or change it if any label contains it. Test Rolling, Rolling later, mixed and empty tags.

```text
contains("|" + join(prop("Tags"), "|") + "|", "|Rolling|")
```

**Equipment Request → Checked Out** uses approval and inclusive calendar dates. This candidate assumes America/Denver, treats a lone start as one day and returns false for a missing start. The original expression did not check Returned?. Validate those choices and midnight boundaries in the deployed environment. If the sample has no end dates, add the end field before testing.

```text
prop("Approved") && !empty(prop("Check Out Date Range")) && timestamp(today("America/Denver")) >= timestamp(prop("Check Out Date Range")) && timestamp(today("America/Denver")) <= timestamp(if(empty(prop("Check Out Date Range (end)")), prop("Check Out Date Range"), prop("Check Out Date Range (end)")))
```

**Rollups.** Rebuild Equipment → Checked Out? after the request formula. Inspect Projects → Cost carefully. The original referenced an expense title, while Equipment and Shows used numeric fields. Compare examples before changing the aggregation.

**Cutover.** Recheck the opportunity writer, newsletter readers and any Film connections. Test two editors on mobile and desktop, offline reconciliation, file access, and restricted guest access to people and expenses. Keep Notion available until all exceptions have an owner and a disposition.
