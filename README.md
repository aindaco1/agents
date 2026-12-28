# Agents roster

This repository is the canonical authoring source for a roster of specialist agents used by Hermes and mirrored into Codex-compatible skills. The generated [catalog](roster.json) lists the current profiles and count.

## Source of truth

Each profile directory is keyed by its slug and contains:

- `SOUL.md` — runtime persona and operating instructions
- `IDENTITY.md` and `IDENTITY_SUMMARY.md` — full and compact identity references
- `MEMORY.md` and `USER.md` — starter durable-memory and user-context guidance
- `roster_entry.json` — routing, model, invocation, handoff, and display metadata
- optional avatar and reference assets

The root `roster.json` is a generated aggregate catalog; do not edit its agent entries directly. `_MODEL_RECOMMENDATIONS.md` documents the current Hermes model stack and live OpenRouter free-model catalog.

After editing one or more profile entries, regenerate the aggregate and verify that it has no drift:

```bash
python3 scripts/sync_roster_aggregate.py
python3 scripts/sync_roster_aggregate.py --check
```

Hermes materializes these sources under `~/.hermes/profiles/<slug>/`. Those directories also contain runtime-only state such as `config.yaml`, sessions, databases, logs, and generated context. Do not commit runtime-only state to this repository.

## Repository to Hermes mapping

| Repository | Hermes profile |
|---|---|
| `SOUL.md` | `SOUL.md` |
| `MEMORY.md` | `memories/MEMORY.md` |
| `USER.md` | `memories/USER.md` |
| `IDENTITY.md` | `references/IDENTITY.md` |
| `IDENTITY_SUMMARY.md` | `references/IDENTITY_SUMMARY.md` |
| `roster_entry.json` | `roster_entry.json` |
| `*.webp`, `*.txt` | `assets/` |

`MEMORY.md`, `USER.md`, and `config.yaml` are seeded only when missing. Recompiling
preserves existing memory and configuration byte-for-byte, including comments and
unknown settings. Private skills, credentials, sessions, and databases are retained.
Generated persona/reference files use a publication baseline: local-only edits survive,
and simultaneous source/local changes require reconciliation. See
[safe profile publication](docs/profile-publication.md) for preview, recovery, and rollback.

## Common commands

The launchers in `~/.local/bin` call `scripts/hermes_agent_roster.py` in this checkout:

```bash
agent-list
agent-compile chief-of-staff --dry-run
agent-route --all --top 5 "Plan and delegate this release"
agent-run chief-of-staff --dry-run
agent-run chief-of-staff --alias-override codex --dry-run
```

`agent-run --dry-run` shows the resolved tier, alias, provider, model, fallbacks, and Hermes command without launching a session. Resolution uses `~/.hermes/model-map.json`, whose aliases must match `model_aliases` in `~/.hermes/config.yaml`.

To refresh roster model recommendations after Hermes aliases or OpenRouter's free catalog change:

```bash
python3 ~/.hermes/skills/autonomous-ai-agents/hermes-roster-model-sync/scripts/sync.py \
  --agents-dir "/Users/aindaco1/Library/Mobile Documents/com~apple~CloudDocs/agents" \
  --dry-run
```

Review the dry run, then repeat without `--dry-run`. Preserve role-specific notes and annotations when reviewing the resulting diff.

To preview one changed profile, then apply its exact returned `plan_hash`:

```bash
agent-compile <slug> --dry-run
agent-compile <slug> --apply <plan_hash>
```

For a legacy profile without a baseline, add `--adopt-existing` to both calls and
review the listed changes first. For an isolated staging home, add
`--hermes-home /absolute/path/to/staging-home` to both calls. Never point tests at
the live home. Transactions and manifests live locally under
`~/.hermes/roster-state/<slug>/`; the old `generated/hermes_profiles_manifest.json`
is a historical export, not the publication authority. A batch commits profiles
individually, so check receipts if a later profile fails.

## Codex skill mirrors

`scripts/sync_codex_skills.py` reads the same canonical profile entries as Hermes and mirrors them into `~/.agents/skills` while preserving hand-tuned frontmatter and unrelated third-party skills:

```bash
python3 scripts/sync_codex_skills.py --check
python3 scripts/sync_codex_skills.py --plan
python3 scripts/sync_codex_skills.py --apply <plan_hash>
```

Roster mirrors are persona/routing skills generated from `IDENTITY_SUMMARY.md`, `IDENTITY.md`, and handoff metadata. Optional `codex_interface` metadata in `roster_entry.json` is the source of truth for a profile's Codex display name, short description, and default prompt.

Optional `codex_skill_name` gives a persona a distinct Codex export without changing
its canonical role ID or Hermes profile. Marisol exports as
`$web-application-builder-marisol`; `$web-application-builder` remains the shared
implementation procedure. Both are installed independently. Export names must be
unique; aliases cannot occupy a portable procedure's name. Changing an already
published export name requires a separate migration, so old copies are never
silently orphaned or overwritten. See [publication](docs/profile-publication.md).

Agent evaluations use the [guarded pilot harness](docs/pilot-harness.md), with
private SQLite before/after snapshots and enforced runtime isolation.

## Portable procedure skills

Reusable procedures that should work unchanged in Codex and Hermes live under `skills/<category>/<name>/`. These are distinct from agent personas: profiles say who should handle a task; procedure skills say how a recurring workflow should be executed and verified.

The canonical skill format uses the frontmatter subset accepted by both runtimes:

- `name` and a trigger-first `description` no longer than 60 characters
- optional `license` and `allowed-tools`
- `metadata` for version, author, and `metadata.hermes` tags/related skills
- optional Codex UI metadata under `agents/openai.yaml`

Validate and synchronize the same source packages into both local libraries:

```bash
python3 scripts/sync_portable_skills.py --check
python3 scripts/sync_portable_skills.py --plan
python3 scripts/sync_portable_skills.py --apply <plan_hash>
```

Codex receives flat packages under `~/.agents/skills/<name>/`. Hermes receives categorized packages under `~/.hermes/skills/<category>/<name>/`. Use `--target codex` or `--target hermes` when only one runtime should be checked or updated.

Add a portable skill name to a profile's `hermes_skills` list when Hermes should prefer that procedure for the profile. Codex discovers the same package directly after synchronization. Do not copy runtime skill edits back blindly: compare them to the canonical package and import only intentional improvements.

### Flowplan in Codex Cloud

Use the local installation on the owner’s Mac. For other devices start in
**Work in → Cloud → Flowplan Intake Lite** with this repository on `main`.
This private environment sets the nonsecret variable `FLOWPLAN_ENVIRONMENT`
to `Flowplan Intake`. The repo exposes the Flowplan Architect and shared
procedures through `.agents/skills/`. The client refuses live access from
other setups. A skill cannot move an existing chat. Wiki reads stay on the Mac.

- Attach one or more card photos and ask `$flowplan-business-card Save these contacts.`
- Share a listing URL or attach a flyer and ask `$flowplan-opportunity Save this call.`

Configure separate personal **network secrets** for
`FLOWPLAN_CONTACT_NETWORK_SECRET` (Point People),
`FLOWPLAN_OPPORTUNITY_NETWORK_SECRET` (Opportunities) and
`FLOWPLAN_EQUIPMENT_NETWORK_SECRET` (equipment intake). Restrict each to
`flowplan.dustwave.xyz` and allow HTTPS access there. Keep credential values out
of Git, setup scripts, commands and chat. Use web research for public listings.
The client only contacts Flowplan. Never forward a credential to a publisher.

Check access from the repo root without saving records. The inventory query
uses a synthetic search term to avoid listing equipment.

```sh
python3 .agents/skills/flowplan-workspace/scripts/flowplan.py contact
python3 .agents/skills/flowplan-workspace/scripts/flowplan.py opportunity
python3 .agents/skills/flowplan-workspace/scripts/flowplan.py inventory __scope_check__
```

For contact and opportunity commands append `-` to preview one extracted JSON record on stdin. See the
[shared procedure](skills/operations/flowplan-workspace/SKILL.md#personal-intake)
for review and save behavior. A request for a preview stops before any save.

On an existing opportunity, the same personal credential can inspect and
[consolidate submission guidelines](skills/operations/flowplan-opportunity/SKILL.md#update-an-existing-opportunity).
Review the matched round and select only its guideline blocks. The server
retains unselected notes and requires a fresh inspection after intervening edits.

### Design inspiration

Use `$dustwave-design-references` in Codex or `/dustwave-design-references`
in Hermes to find visual precedents for a project. For example, ask for two
references for a text-heavy publication and one navigation choice from each.
The [skill](skills/creative/dustwave-design-references/SKILL.md) searches the
shared iCloud design library and returns paths to the original guides, captures,
and tokens. Set `DUSTWAVE_DESIGN_REFERENCES` when the library lives elsewhere.

### Open Design Studio

Use `$open-design-studio` in Codex or `/open-design-studio` in Hermes to turn a
brief into a visual system, prototype, deck, or motion study. For example, ask
the Presentation Designer to build an operating review with the `simple-deck`
template and your project's typography. Eight existing design and frontend
specialists link to the [procedure](skills/creative/open-design-studio/SKILL.md).
Both runtimes search the same [offline catalog](skills/creative/open-design-studio/references/catalog.md).

### Interface interaction review

Yuki Tanabe (UI Designer) and Mansur Lozano (UI/UX Engineer) use the
[shared procedure](skills/software-development/interface-interaction-review/SKILL.md)
to compare control behaviors and hand off a decision with an observable check.
Invoke `$interface-interaction-review` in Codex or `/interface-interaction-review`
in Hermes. The [worked example](skills/software-development/interface-interaction-review/references/composer.md)
follows three interaction decisions in Pablo Stanley's *The life of a composer*.

### User Delight

Use `$user-delight` in Codex or `/user-delight` in Hermes when a working
interface feels generic. Try “Give the empty state of the cue list some
personality. The playhead is at 01:24.”
The [procedure](skills/software-development/user-delight/SKILL.md) helps the
UI Designer, UI/UX Engineer, Frontend Developer and Motion Designer choose
one or two details and check them on repeat use. If the control's behavior
is still open, start with `interface-interaction-review`.

### Notion migration

Use `$notion-migrate` in Codex or `/notion-migrate` in Hermes to prepare
a private move to Flowplan or Nootion. The Notion Architect uses the
[shared procedure](skills/operations/notion-migrate/SKILL.md) to capture selected
pages and records, prepare an import ZIP, and check a Flowplan readback.
Nootion stages relationship IDs as text. Verify two-way edits, formulas,
rollups and access before switching either workspace.

For a local rehearsal with fictional data, run the following from the repository
root with Python 3.10 or later. Keep real scopes, snapshots, tokens and packages
outside the checkout. No credentials are needed for this example.

```sh
scripts=skills/operations/notion-migrate/scripts
pilot=$(mktemp -d)
python3 -B "$scripts/demo.py" "$pilot/snapshot"
python3 -B "$scripts/prepare.py" "$pilot/snapshot" "$pilot/flow" --target flowplan
python3 -B "$scripts/prepare.py" "$pilot/snapshot" "$pilot/noot" --target nootion
```

The example has 147 rows, 293 resolved references and one deliberately missing
target. Review each local `ledger.json` before any import. For live data, use
the [capture guide](skills/operations/notion-migrate/references/capture.md).

### Dust Wave equipment intake

Use `$dustwave-equipment-intake` in Codex or `/dustwave-equipment-intake` in
Hermes to add photographed equipment to Dust Wave's existing Notion inventory.
The [shared procedure](skills/operations/dustwave-equipment-intake/SKILL.md)
handles separate assets, kit quantities, faithful photo crops, direct media
uploads, and requested manual attachments. Location defaults to Dust Wave;
tags and location stay out of the page body. See the
[package README](skills/operations/dustwave-equipment-intake/README.md) for
focused preview/apply publication commands and connection requirements.

### Film subtitle editing

Use `$film-subtitle-editing` in Codex or `/film-subtitle-editing` in Hermes to subtitle dialogue, songs and on-screen writing for a particular cut. The [shared procedure](skills/creative/film-subtitle-editing/SKILL.md) covers speaker changes, credits over dialogue, early or stray lines, and wording checks against the film. Its SRT tools check locked timings and speaker markers, simultaneous top credits and bottom dialogue, and timecoded picture observations.

### Rough sketch vectorization

`rough-sketch-vectorization` preserves a supplied sketch's uneven contours,
varied shapes, and broken hatching as actual vector paths. It includes a portable
Potrace helper, editable-label overlay support, and the accepted chile example.
The Vector Reconstruction Designer selects it when a sketch should remain rough;
`vector-artwork-reconstruction` remains the procedure for constructed graphics.

Invoke `$rough-sketch-vectorization` in Codex or `/rough-sketch-vectorization`
in Hermes, or launch `agent-run vector-reconstruction-designer`. Author the
shared package under `skills/creative/rough-sketch-vectorization/` and publish it
with the portable skill preview/apply commands above.

### Reviewer roles and wiki research

For editorial, funding, strategy or campaign critique, use `$reviewer-panel`
in Codex or `/reviewer-panel` in Hermes. Its [directory of 20 reviewer roles](skills/research/reviewer-panel/references/reviewers.md)
maps each lens to an existing specialist. For example,
`agent-route --all "acquisitions-editor"` selects the Content Strategist, and a direct request to
the Grant Writer can use the funding-review lens. A panel returns the evidence
behind each judgment and the decision that a disagreement changes.

Use `$wiki-research` or `/wiki-research` to trace a position through an existing
research wiki, compare a draft with earlier claims, or brief recent reading.
The Research Analyst owns the [wiki procedure](skills/research/wiki-research/SKILL.md).

### Marketing campaigns and evidence

Try “Plan email and social for our screening. Check every draft against the
ticket page.” The Marketing Generalist coordinates the [campaign brief](skills/creative/campaign-brief/SKILL.md).
For a single launch email, start with the Email Marketer.

| Task | Codex | Hermes |
|---|---|---|
| Coordinate a campaign and check its assets | `$campaign-brief` | `/campaign-brief` |
| Count themes in real customer records | `$customer-feedback-audit` | `/customer-feedback-audit` |
| Compare public ad promises with landing pages | `$competitor-ad-review` | `/competitor-ad-review` |

See the [screening example](skills/creative/campaign-brief/references/screening.md)
and [source and routing decisions](docs/marketing-roster.md).

### Buyer panel simulation

Use `$buyer-panel-simulation` in Codex or `/buyer-panel-simulation` in Hermes to compare offers, pricing or sales outreach for the same buyer cases. The Market Researcher uses the [procedure](skills/research/buyer-panel-simulation/SKILL.md) to surface objections and design a human check. The [group-screening study](skills/research/buyer-panel-simulation/examples/group-screening.json) runs with an optional local MLX chat model. The [research and roadmap](skills/research/buyer-panel-simulation/references/research-and-roadmap.md) compares Simile's papers with open-source alternatives.

### Research paper authoring

`research-paper-authoring` is the shared manuscript procedure for Academic Writer
and Academic Researcher, covering empirical, theoretical, qualitative, humanities,
and review papers. It verifies citations and claim support, records provenance,
reviews figures, and applies the existing `humanizer` in academic mode. The
[source notes](skills/research/research-paper-authoring/references/source-notes.md)
document the IEEE Spectrum investigation, linked research, critiques, and access
limits. The humanizer's academic mode preserves scientific uncertainty, technical
terms, citations, quantities, and AI disclosures.

```bash
python3 scripts/sync_portable_skills.py --skill research-paper-authoring --skill humanizer --plan
python3 scripts/sync_portable_skills.py --skill research-paper-authoring --skill humanizer --apply <plan_hash>
python3 scripts/sync_portable_skills.py --skill research-paper-authoring --skill humanizer --check
```

Invoke with `$research-paper-authoring` in Codex or `/research-paper-authoring`
in Hermes. The distinct name preserves the separately installed, ML-focused
Hermes `research-paper-writing` package. This adds a procedure, so the roster's
persona count is unchanged.

### HumanLayer adaptations

Six procedures from [HumanLayer's skills](https://github.com/humanlayer/skills) are
adapted for both runtimes: `show-me`, `visual-pr`,
`improve-agent-instructions` (upstream `improve-claude-md`),
`narrow-react-prop-types`, `build-iterated-agentic-loop`, and `design-control-loop`.
They live under `skills/software-development/` and use the same portable sync
command. Invoke with `$skill-name` in Codex or `/skill-name` in Hermes.

See [source revision, adaptation notes, and focused sync commands](docs/humanlayer-skills.md).
The automation workflows are reference templates; installing these skills does
not enable schedules, create PRs, or start provider runs.

## Jev semantic evaluation

The shared `jev-evaluation` procedure is an opt-in, advisory evaluator, not a
replacement for the main agent, deterministic tests, or release approval. It
reuses the hash-locked Platform Cloudflare adapter and defaults to a zero-network
preview. No ordinary test or routing command calls Jev.

Read [the audit and measured comparison](docs/jev/README.md) and
[setup/benchmark commands](skills/software-development/jev-evaluation/references/running.md).
Sync only this package with:

```bash
python3 scripts/sync_portable_skills.py --skill jev-evaluation --plan
python3 scripts/sync_portable_skills.py --skill jev-evaluation --apply <plan_hash>
python3 scripts/sync_portable_skills.py --skill jev-evaluation --check
```

This synchronizes the default Hermes and Codex skill libraries. It does not
compile or overwrite other Hermes profiles. Persona-source changes take effect
when their runtime profiles are deliberately reconciled and compiled later.

## Local writing and factual review

The [humanizer](skills/creative/humanizer/SKILL.md) and its four companion procedures share [one offline editing workflow](skills/creative/humanizer/references/local-rewriting.md). The single-draft command defaults to Qwen3.5 MLX. For substantive edits in the writer's own voice, `pair` compares that draft with an independent Smaug alternative. Each draft goes through the same meaning checks. Supplied evidence is checked separately. Use the full-document option only when the brief allows restructuring.

The [runtime inventory](skills/creative/humanizer/references/runtime.json) describes the configured Mac. Model weights, environments, personal writing, reading preferences, generated drafts and answer keys stay outside this repository. The portable publisher installs the procedures and scripts in Codex and Hermes. It leaves personal data and model installations in place.

## Verification

Run the roster tests with:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests
```

Jev's additional offline replay/transport checks require the pinned Platform
checkout described in the setup guide (no Cloudflare credentials or network):

```bash
DUSTWAVE_PLATFORM_DIR="/absolute/path/to/platform" node --test tests/jev.test.mjs
```

Before publishing, also run `python3 scripts/sync_roster_aggregate.py --check`, validate JSON, inspect `git diff --check`, review the complete diff, fetch `origin`, and confirm the branch is still based on current `origin/main`.

## Publication ownership and development workflow

Both publishers default to a read-only JSON preview. Apply the exact `plan_hash`
with the same selection flags. `--check` remains a read-only content comparison.
Existing modified copies require explicit `--adopt-existing` during their initial
baseline; later conflicting local/source edits stop publication. Each package has
private local transaction backups; no unrelated destination files are deleted.

`skills/ownership.json` declares maintained and retired canonical procedures.
Maintained procedures are published to both runtimes and pinned/locked in Hermes
using its existing usage-sidecar lock protocol. Retired procedures are not
recreated; existing copies and archives are retained for explicit disposition.
A lock controls Hermes tools; it is not a separate operating-system identity.

`development-task` and `review-development-lessons` are the common development
and review procedures. See [the task/review contract](docs/development-workflow.md).
Full-roster routing is now the default; `--first-50` selects the legacy subset.

For a bounded skills-isolation pilot, use
`scripts/isolate_hermes_skills.py <slug>` to preview and repeat with
`--apply <plan_hash>`. The tool only migrates the known global skills symlink.
It publishes a content-addressed local shared snapshot and switches the profile
to its own writable `skills.local` directory, preserving all original shared
content. Only `skills.external_dirs` changes in config. The `.no-bundled-skills`
marker prevents ordinary bundled reseeding; Hermes may retain essential built-ins.
Use `--restore` for interrupted migration or rollback; newer settings cause a
conflict and private learned skills remain recoverable. Publish only to idle
profiles. Unselected profiles retain their existing library wiring.

Shared snapshots are pinned until explicitly refreshed. To refresh a pilot,
review/restore its previous migration and reconcile retained `skills.local` first;
the tool refuses to discard a populated private library. Do not bypass that check.
