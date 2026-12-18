---
name: artel-dartdoc
description: "Use when adding or changing public Dart or Flutter API, auditing or migrating existing API documentation, when a getter and setter split a property contract, when a Dartdoc macro does not resolve, or when the generated docs read unclearly. Produces documented public API established from code, tests and callers, with an inventory, a coverage report and the host's own analyzer and dartdoc results. Never edits READMEs, guides or non-Dart documentation, never changes lint policy, and never changes public signatures or behaviour."
argument-hint: "[paths] [--mode new|audit|migrate] [--audit-only]"
---

# Document public Dart API

Adapted from ai-plugins plugins/flutter (writing-dartdoc, v0.3.0).

An orchestrator: gather the inventory and the evidence, dispatch `artel-dartdoc-writer` with them,
then show the diff and the validation. The normative rules — the documentation unit, evidence,
writing order, syntax, directives, validation and the report fields — live in
`${ARTEL_ROOT}/docs/dartdoc.md`; this skill runs them and never restates them.

**No engine holds this stage.** Documentation is judgement over source, so the work is prose in
the agent and the checks are the host's configured commands; nothing deterministic is moved back
into a script.

## Prerequisites

One call each; nothing is documented on a guess.

1. **The stage is configured** — `docs.dartdoc.enabled` is `true` in `.artel/config.json`
   (`${ARTEL_ROOT}/docs/config.md`, `docs`). Unset or `false`: say the stage is not configured for
   this project and stop.
2. **The paths exist** — every path in `docs.dartdoc.paths` (or the invocation's paths) is inside
   the repository. A missing path is named and the run stops.
3. **The writer agent is reachable** — `artel-dartdoc-writer` is registered. When it is not (agent
   definitions are cached per session), re-dispatch once through the host's general-purpose agent
   with "Read `${ARTEL_ROOT}/agents/artel-dartdoc-writer.md` and follow it as your agent
   definition." A second failure stops the run.
4. **The commands can run** — the first `docs.dartdoc.analyzeCommand` call answers. A missing tool
   is a **blocked** check, reported as blocked, never as passed; keep documenting, because the
   inventory does not need the analyzer.

## 1. Resolve the mode

- `--mode migrate` / `--mode audit` / `--mode new` fixes it.
- No flag: `new` when the invocation names a task, a branch or a change; `audit` when it asks for
  gaps or a review; `migrate` when it says migrate, rewrite or "the docs are unclear".
- `--audit-only` is `--mode audit`: nothing is edited.

## 2. Build the inventory

Walk `docs.dartdoc.paths` and collect everything `## The inventory` of the contract names,
including public members and a getter/setter pair counted once. Record generated and vendored code
separately with the reason it is excluded. The inventory is the run's coverage baseline: an
inventory member with no documentation and no recorded exclusion is a gap.

## 3. Establish the evidence

For each unit, gather what `## The contract comes from evidence` requires: the declaration and its
implementation, implemented interfaces and inherited contracts, tests and callers. Separate
verified mechanics from unresolved intent.

Ask at most **one** focused question per symbol, one `question` tool call at a time — each answer
read before the next question, and a symbol whose question an earlier answer resolved is not
asked; carry the symbol, the uncertainty and the affected contract. Every question carries a
compact diagram of the contract's shape in its question text per `${ARTEL_ROOT}/docs/opencode.md`
`**Questions.**` — the symbol, its callers and the uncertain behaviour as a small `mermaid`
class or flow sketch, or a monospace sketch. Continue with every unit whose evidence is complete.
On the non-interactive path (`${ARTEL_ROOT}/docs/autonomous-run.md`), skip the questions and
report each question as unresolved.

## 4. Dispatch the writer

Resolve the dispatch model per `${ARTEL_ROOT}/docs/agents.md` `## Models`, site `agents.dartdoc`.
When that site resolves nothing, resolve `planner.default` once and use it; both empty dispatches
inherit the caller's model.

Use the `subagent` tool with the `artel-dartdoc-writer` agent, `description: "Document public Dart
API"`, and a prompt carrying:

- the mode and the resolved paths;
- the inventory, grouped by file, with each getter/setter pair marked as one unit;
- the evidence gathered per unit and the verified mechanics;
- the open questions and their status;
- the config values: `docs.dartdoc.analyzeCommand`, `docs.dartdoc.docCommand`,
  `docs.dartdoc.requireOnPublicDeclarations`, `verify.fast`, `language.pr`;
- the instruction to follow `${ARTEL_ROOT}/docs/dartdoc.md` end to end and return the report of
  `## Report` with the diff summary.

## 5. Show the result

For `audit`, show the report and no diff — nothing was edited. For `new` and `migrate`, show the
changed files with their diff and summarise what the report says: coverage, exclusions, unresolved
questions, validation and whether the change was comment-only.

## Hard rules

- NEVER edit a file yourself: the writer edits, the skill gathers, shows and reports.
- NEVER change a public signature, a behaviour, an export or a lint configuration in a
  documentation change; propose a lint change separately.
- NEVER count a getter and its setter as two units; a setter is documented only when no getter
  exists.
- NEVER present a name, an assertion or an old comment as a guarantee: it establishes nothing.
- NEVER report a blocked check as passed, and never claim coverage the inventory does not show.
- NEVER widen `artel-docs-update` or this skill into READMEs, guides or non-Dart documentation.

## Common mistakes

| Mistake | Fix |
| --- | --- |
| Two comments, one property | Put the whole contract on the getter; the setter has none |
| Documenting from the name | Read the implementation, interfaces, tests and callers first |
| A migration that edits comments before the inventory | Inventory first, then edit |
| Adding `public_member_api_docs` mid-migration | Propose the lint change separately |
| Hiding a declaration with `@nodoc` because it has no comment | That is a coverage gap; document it or record the exclusion |
| Reporting the analyzer's success as coverage | Coverage comes from the inventory, not the analyzer |
| Turning this into a script | The stage is judgement; only the checks are commands |
