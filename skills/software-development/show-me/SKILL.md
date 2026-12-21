---
name: show-me
description: Use when a visual explanation clarifies a topic.
license: MIT
metadata:
  version: 1.2.1
  author: HumanLayer; adapted for Codex and Hermes
  upstream: https://github.com/humanlayer/skills/tree/ca7c8088db69e315a8b2deea43820270457f8f3c/plugins/show-me/skills/show-me
  upstream_commit: ca7c8088db69e315a8b2deea43820270457f8f3c
  hermes:
    tags:
    - visualization
    - explanation
    related_skills:
    - visual-pr
---

# Show Me

Help the user understand the current topic of conversation visually. Skip the preamble and keep prose brief. Pick the smallest view that makes the key point clear.

Label conceptual diagrams and mockups as explanations. For claims about observed
behavior, exercise the actual affected surface and inspect the capture before
citing it; identify the tested revision/environment and any simulated boundary.
An illustrative view does not establish execution success. When choosing a
visual design benefits from alternatives, offer a small scoped side-by-side set.

- When a reader wants the argument of a chapter or talk, map the central claim, the evidence that supports it and any qualification the source gives. Link branches to a page, line or timestamp. If you draw a conclusion the source does not state, start that line with `Inference —`, even in a diagram or closing takeaway. Leave direct statements and paraphrases unmarked. Omit unsupported connections.

- Show logic or an algorithm as pseudocode:

```text
on(save)
  if content is unchanged
    return cached result
  write new content
  return fresh result
```

- Show runtime control flow as a call tree:

```text
submitForm
  createSession
    persistPrompt
    launchAgent
  navigateToSession
```

- Show UI structure as a component tree, including state and module boundaries that matter:

```tsx
<SessionPage> (apps/example/src/routes/session.tsx)
  useSessionEvents()
  <SessionToolbar>
    <RunSkillButton> (packages/ui)
```

- Show file responsibility or a broad refactor as a shallow file tree:

```text
src/
├── commands/       # parses user actions
├── sessions/       # owns session state
└── transport/      # sends API requests
```

- Show component interaction, control flow, or data flow with Mermaid:

```mermaid
sequenceDiagram
    participant User
    participant UI
    participant Daemon
    User->>UI: choose command
    UI->>Daemon: send expanded prompt
    Daemon-->>UI: stream result
```

- Use `diff` when the point is what changes and the surrounding shape already exists. Match the diff shape to the topic.

For a component change:

```diff
 <SessionPage>
   useSessionEvents()
   <SessionToolbar>
+    <RunSkillButton />
   <SessionTimeline>
+    <SkillResultCard />
```

For a file-layout change:

```diff
 src/
 ├── commands/
+│   └── show-me.ts       # expands the slash command
 ├── sessions/
-└── transport.ts
+└── transport/
+    ├── client.ts
+    └── stream.ts
```

For a call-tree or call-stack change:

```diff
 submitForm
   createSession
     persistPrompt
+    expandSkillMention
     launchAgent
-  navigateToSession
+  navigateToSession
+    subscribeToEvents
```

For a state or control-flow change:

```diff
 on(save)
-  write content
+  if content is unchanged
+    return cached result
+  write new content
+  invalidate cache
```

- Show the whole block when most of it is new, when omitted context would hide ownership or order, or when the user needs a copyable target shape:

```ts
function expandSkill(command: string): string {
  const skillName = command.slice(1)
  return `use the ${skillName} skill`
}
```

- For a visual UI, layout, state comparison, or concept too dense for Mermaid, write one focused HTML file — a diagram, an infographic, or a short slide deck, whichever fits the point. Match the product's colors, type, spacing, and components; use real labels and data; support desktop and mobile. Save it in the workspace's designated output location. Preview it with the runtime's available artifact or browser tools and link the saved file. In a local desktop session, an OS opener is a fallback; do not assume a browser exists in a remote or headless Hermes session. Keep HTML self-contained unless the task already needs external assets.

### guidance

Place each visual next to the short text it supports. Keep only the calls, files, props, states, and boundaries needed to answer the user's current question or the options to resolve the current discussion point.

You may use one of these, you may use several, it is unlikely you will use all of them. Use your judgement and don't overwhelm the user.

## Runtime fit

In Codex, invoke as `$show-me`; in Hermes, invoke as `/show-me` or load it through the available skill tool. Use the tools exposed by the current runtime, without assuming Claude tool names. Mermaid or plain-text diagrams work when no visual preview is available. Label conceptual sketches; inspect source before making claims about the actual code. Keep artifact creation within the user's request.
