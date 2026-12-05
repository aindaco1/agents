---
name: search-performance-review
description: Use when reviewing OpenSEO or Search Console performance.
metadata:
  version: 1.0.0
  author: Dust Wave
  hermes:
    tags: [seo, search-console, analytics]
    related_skills: [public-web-capture]
---

# Search performance review

Start with one decision, the verified Search Console property, and exact public page URLs. The SEO Specialist owns search intent, indexing and the recommended edit. The Data Analyst owns the comparison, denominators and coverage. Both use this procedure.

1. Inspect the public pages and the consumer’s existing SEO checks. For Store or Pool, run the generated-site SEO audit after a build and use the existing Platform robots and hreflang checks. Record the declared canonical, reciprocal alternates and relevant visible or metadata differences. Preserve creator-authored translations and product names.
2. Use the configured local OpenSEO MCP server. Resolve the existing project with `list_projects` and check its property connection with `get_project_context`. Request `get_search_console_performance` with explicit inclusive Pacific dates for the latest 28 finalized days and the preceding 28. Allow for the reporting lag and note the last available date. For each URL use `filters: [{dimension: "page", operator: "equals", expression: "<exact URL>"}]`. Use `dimensions: ["page"]` for totals, then `["query"]` for visible query detail. Keep search type, country and device filters consistent. Record row limits and pagination when relevant. Use `inspect_urls` for Google’s selected canonical and indexing status when these affect the decision.
3. A Search Console export can supply the same comparison. Verify its property, dates, exact page filter and search type. Keep query rows separate from page totals because anonymized queries can be omitted. Calculate CTR from total clicks divided by total impressions, and leave it undefined for zero impressions. Record missing access or dates as unavailable. Keep provider estimates, observed search clicks, and settled product outcomes separately labeled.
4. Return the decision, supporting numbers or coverage gap, the owner and a recheck date. Store’s operator can supply an approved Spanish description in the canonical product record. For paid competitor research, project writes or public reports, follow the scope of the individual assignment.

Local setup uses the existing OpenSEO instance and its Google Search Console integration. Connect only to the workspace selected by the operator. Credentials belong in each runtime’s local configuration. See the [upstream Search Console guide](https://github.com/every-app/open-seo/blob/67c22388ece0ed8a7cdc0ea99120875263459a53/docs/SELF_HOSTING_GOOGLE_SEARCH_CONSOLE.md).
