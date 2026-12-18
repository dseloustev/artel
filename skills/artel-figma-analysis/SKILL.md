---
name: artel-figma-analysis
description: "Analyze the ticket's Figma design workflow: flow graph, screen-to-code mapping, desktop/mobile differences, discrepancy handshake"
argument-hint: "[ticket-id] [figma-url]"
---

Design-analysis orchestrator for the ticket's Figma workflow. Config key: `design.figma`
(`${ARTEL_ROOT}/docs/config.md`, "design" section). Full stage contract — pipeline
placement, the runtime-optional degrade when no Figma MCP is connected, headless behavior — lives
in `${ARTEL_ROOT}/docs/autonomous-run.md` §13; this skill implements it.

## Configuration Gate

Read `design.figma` (`${ARTEL_ROOT}/docs/config.md`). Absent or `false` → report `Design
analysis disabled (design.figma: false) — skipped` and stop before resolving a ticket. `true`
enables the rest of this skill, but the stage stays runtime-optional — Phase 2 below degrades the
same way when no Figma MCP is connected.

## Ticket Resolution

Parse `$0` into `TICKET_ID`, `TICKET_NUM`, `PHASE_NUM` per `${ARTEL_ROOT}/docs/orchestrator-common.md` §2 and `${ARTEL_ROOT}/docs/ticket-parsing.md` §§1–2. If `$0` is empty, read the first non-empty line of `<specs.dir>/.active_ticket`; if no identifier is available, error with "Error: No ticket specified. Provide a ticket ID as a parameter or set it in <specs.dir>/.active_ticket" and terminate.

Design analysis is **ticket-level only** (like `generate-idea`): a `PHASE_NUM` suffix is parsed but
ignored for pathing and noted in the final report. This skill never writes
`<specs.dir>/.active_ticket`.

If `$0` itself is a `figma.com` URL, treat it as `$1` and resolve the ticket from
`<specs.dir>/.active_ticket`.

## URL Resolution

1. An explicit `$1` URL wins — analysis proceeds even when `idea.md` is missing (the
   `artel-figma-analyst` agent creates the ticket directory if needed).
2. Else `grep` `<specs.dir>/<TICKET_ID>/idea.md` for `figma.com/design` and collect every design
   URL.
3. Other `figma.com` links (`/board/`, `/slides/`, FigJam) are collected separately and passed to
   the agent as "present, not analyzed" — never analysis targets.
4. No design URL anywhere → report `No design link — skipped` and terminate. (Pipeline invocations
   treat this as the design-analysis gate auto-skipping; manual invocations see the same message.)

## Pre-flight

If `<specs.dir>/<TICKET_ID>/design-analysis.md` exists (kartoteka path: `doc=$(spec_store.py get
<specs.dir>/<TICKET_ID>/design-analysis.md) && printf '%s\n' "$doc" | spec_store.py status`; exit 3
means absent; files path: `spec_store.py status < <specs.dir>/<TICKET_ID>/design-analysis.md`):

- **Pipeline invocation** (from an orchestrator): skip — report `Design analysis exists — skipped`
  (`${ARTEL_ROOT}/docs/autonomous-run.md` §9).
- **Manual invocation:** ask via the `question` tool — `design-analysis.md already exists. Overwrite
  from Figma?` Options: `Overwrite` / `Abort`. On Abort, report the file was left untouched and
  terminate.

If the existing artifact's status is `DESIGN_BLOCKED`, the ticket is still parked: pipeline
invocation → report `DESIGN_BLOCKED` (unchanged) and stop; manual invocation → say so in the
Overwrite prompt (re-analyze only after the design is fixed).

## Execute

### Phase 1: Analysis

**Spec store.** Before dispatching, read the ticket's storage decision:
`python3 ${ARTEL_ROOT}/scripts/spec_store.py decision <TICKET_ID>`. `fresh: true` → use
its `store` and `reason`. Anything else → resolve per `${ARTEL_ROOT}/docs/spec-storage.md`
§2.1, which may ask the user — except while `.artel/run/<TICKET_ID>/run-state.json` has
`run_active: true`: then return `STORE_UNAVAILABLE: <record>` to your caller and stop. Every
dispatch prompt in this skill carries the result verbatim, as `**Spec store:** kartoteka` or
`**Spec store:** files (<reason>)`. An agent's `STORE_UNAVAILABLE` return goes back to your caller
unchanged. This skill's own reads, existence checks and writes of spec documents follow §4.1 and
§4.2 — an existence check is `spec_store.py exists <path>` (exit 0 present, 3 absent).

Resolve the dispatch's model per the dispatch procedure in `${ARTEL_ROOT}/docs/agents.md` `## Models` (site `planner.research`).

Use the `subagent` tool with:
- the `artel-figma-analyst` agent
- `description`: `"Design analysis for <TICKET_ID>"`
- `prompt`: the parsed ticket values plus:

```
You are analyzing the Figma design workflow for <TICKET_ID>.

## Context

- **Ticket ID:** <TICKET_ID>
- **Design URLs:** [list]
- **Other Figma links (record as "present, not analyzed"):** [list or "none"]
- **Overwrite:** [true when the user chose Overwrite, else false]

## Instructions

Follow your agent definition's Procedure end-to-end: context & preflight → metadata extraction →
flow graph (screenshot cross-check) → form-factor pairing → code mapping → findings classification →
write <specs.dir>/<TICKET_ID>/design-analysis.md + design/ screenshots.
Do NOT resolve Major findings yourself — return them per your Return format.
```

**Fresh dispatch, not a resume** — Phase 3 re-dispatches the `artel-figma-analyst` agent;
it re-reads its context files, and the artifact it wrote in Phase 1 is the state it finalizes.

**Stale-registry fallback:** if the agent returns `ENV_ERROR` naming ToolSearch / Figma tools as
unavailable, the session's agent registry may predate the current `figma-analyst` definition
(agent frontmatter is cached per session). Re-dispatch the same prompt once to the host's
general-purpose agent, prefixed with: "Read `${ARTEL_ROOT}/agents/artel-figma-analyst.md` and
follow it as your agent definition." Continue the phases with that agent. If the re-dispatch still
returns `ENV_ERROR`, treat it as "no Figma MCP connected" per Phase 2 below.

### Phase 2: Major-findings handshake

Branch on the agent's return:

- **`ENV_ERROR: <detail>`** → `design.figma`'s runtime-optional semantics apply
  (`${ARTEL_ROOT}/docs/config.md`, `${ARTEL_ROOT}/docs/autonomous-run.md` §13):
  skip silently — report `Design analysis skipped — no Figma MCP connected (<detail>)` — and let
  the pipeline continue. Never stop the run over this stage; never fabricate a finding in its
  place.
- **`MAJOR_FINDINGS: none`** → skip to Phase 3 with `resolutions = "none"`.
- **Findings** → present one finding per `question` tool call, one at a time in the order returned,
  reading each answer before the next question. Each question carries the finding's sketch in its
  question text unchanged — the `question` tool has no `preview` field: a `mermaid` fence stays
  a `mermaid` fence, a monospace block stays plain, an image the agent named stays beside it; a
  finding the agent returned without a sketch gets one drawn from its discrepancy first
  (`${ARTEL_ROOT}/docs/opencode.md` `**Questions.**`). Options:
  - **Apply proposed correction (Recommended)** — first option when the agent proposed one.
  - **Proceed as designed** — the mockup wins; the concern is noted, implement as drawn.
  - **Park for designer** — the design must be fixed before the ticket proceeds.

### Phase 3: Finalize

Dispatch a fresh `subagent` to the `artel-figma-analyst` agent (model per the dispatch procedure, `${ARTEL_ROOT}/docs/agents.md` `## Models`, site `planner.research`):

```
Ticket <TICKET_ID> — **Spec store:** <the decision>.

User resolutions: [numbered list matching the findings, or "none"].
Record each in §5 Major as **Resolution:** <decision>, finalize the artifact (header `status: DESIGN_ANALYZED`, or `status: DESIGN_BLOCKED` if any resolution
is Park for designer — `${ARTEL_ROOT}/docs/spec-storage.md` §3.2), and return DESIGN_ANALYSIS_COMPLETE with summary counts.
```

**Sweep the screenshots** (kartoteka path) once the agent has returned, whatever its outcome:
`python3 ${ARTEL_ROOT}/scripts/spec_store.py image sync <TICKET_ID> --author artel:figma-analysis`
(`${ARTEL_ROOT}/docs/spec-storage.md` §4.6). It moves the `design/` screenshots into
kartoteka; `design-analysis.md`'s links to them stay as written. Exit `5`, or `failed` entries,
never stop this stage: put `image-sync: <n> left local — <first error line>` (spec-storage.md
§5.6) in the report and go on — the screenshots stay local and untracked, and the next sweep
point retries them. Exit `2` with kind `unrecoverable` never stops it either, but put its whole
message, not a first line, in the report (spec-storage.md §5.6).

If any resolution was **Park for designer**: after the agent returns, report
`DESIGN_BLOCKED: <the parked findings>` to the caller and terminate — the pipeline must not
continue on a broken design. Re-run after the design is fixed (manual re-run → Overwrite).

### Completion

Report: sections analyzed; screen counts (exists as-is / needs modification / new); transition
count; Major count (with resolutions) and Minor count; screenshot count, and on the kartoteka
path the sweep's `uploaded`, `unchanged`, `failed` and `skipped` counts (each `skipped` entry with
its reason — a screenshot whose name falls outside §4.6's grammar will not render in kartoteka's
dashboard) plus its `image-sync:` line when it left any local; artifact path
`<specs.dir>/<TICKET_ID>/design-analysis.md`. Note the ignored phase suffix when applicable.

## Important Rules

- **Orchestrator** per the skill-orchestrator contract
  (`${ARTEL_ROOT}/docs/orchestrator-common.md`) — all analysis and writing belongs to the
  `artel-figma-analyst` agent; this skill only resolves context, relays the handshake, and reports.
- The handshake is chatty-head interaction: plain `question` tool calls, no `pause_reason` bracketing —
  the stage runs before any run is armed (`${ARTEL_ROOT}/docs/autonomous-run.md` §13).
- Minor findings never pause here — they reach the user through the analysis interview.
- **Paths in output: repo-relative only** — see `${ARTEL_ROOT}/docs/path-conventions.md`.
