# Skills reference

Structured per-skill reference for the artel workflow (`skills/<name>/SKILL.md`). For the
end-to-end walkthrough — how the entry points, pipeline sub-skills, and gates fit together — see
the [workflow guide](workflow-guide.md). This document is the lookup table: one entry per skill,
six fixed fields.

- **Invocation** is copied verbatim from each skill's SKILL.md frontmatter hint, in slash form
  (`/artel-<skill-name> ...`). The equivalent `skill` tool call (`skill: "artel-<skill-name>"`,
  `args: "..."`) works identically for agents driving these skills programmatically — this is
  noted once, here, not per entry. Skills and commands carry the installed `artel-` prefix
  ([opencode.md](opencode.md)).
- Section citations below (`autonomous-run.md §N`) refer to [autonomous-run.md](autonomous-run.md);
  ticket-parsing citations refer to [ticket-parsing.md](ticket-parsing.md); config keys
  (`verify.commands`, `tracker.adapter`, …) are defined in [config.md](config.md); hook
  citations refer to [hooks/README.md](../hooks/README.md). Schemas, caps, enums, and glob
  lists live in those documents — they are cited, not repeated here.
- `<specs.dir>` is the configured spec-trail root (default `specs/.current`); `<TICKET_ID>` and
  `<N>`/`<PHASE_NUM>` follow ticket-parsing.md.

Entry template:

```markdown
### <skill-name>

- **Purpose:** <one sentence — what it produces, not how>
- **Invocation:** `/artel-<skill-name> <args per its frontmatter hint, verbatim>`
- **Reads:** <input artifacts / preconditions, with paths>
- **Writes:** <output artifacts + status markers, with paths>
- **Pauses:** <when it asks the user; "never" for silent pipeline skills>
- **Notes:** <standalone-vs-pipeline behaviour, skip-if-exists interaction (autonomous-run.md §9), config keys, phase awareness>
```

Paths in the **Reads** / **Writes** lines are logical: with kartoteka as the spec store they are kartoteka documents, addressed per [spec-storage.md](spec-storage.md) §3.

---

## Session router

### using-artel

- **Purpose:** Route ticket, feature, queue and knowledge requests to the matching `artel-<name>`
  skill before any other response — the plugin's analogue of `superpowers:using-superpowers`.
- **Invocation:** `/artel-using-artel` — normally never typed: the `using_artel`
  `session.hook("context")` hook ([hooks/README.md](../hooks/README.md)) injects its body
  (frontmatter stripped) plus a host status whenever `.artel/config.json` exists, and refreshes
  both after compaction.
- **Reads:** nothing itself; the hook reads `.artel/config.json` (`knowledge.adapter`,
  `knowledge.baseUrl`, `knowledge.project`, `knowledge.tokenEnv`, `specs.dir`) and `<specs.dir>/.active_ticket`, and checks whether the
  `ast-index` CLI is on PATH.
- **Writes:** nothing.
- **Pauses:** never.
- **Notes:** a routing table over every other skill, kept complete both ways by
  `tests/test_using_artel_docs.py` and capped at 10 KiB because every session pays for it.
  Carries `<SUBAGENT-STOP>` so dispatched agents ignore it. States precedence: user
  instructions > artel skills for artel's domain > generic process skills; an entry point is a
  complete process and is never wrapped in brainstorming or plan-writing skills. Lists no
  agents — every agent is reached through its skill. Not injected without a config. Routes
  code navigation — find a class, its usages or callers, the project's structure — to the
  `ast-index` plugin's `/ast-index:ast-index` (and index creation to `/ast-index:initialize`)
  only when the status line says the CLI is on PATH; the index is then the first search tool,
  before grep.

---

## Entry points

### feature-development

- **Purpose:** The one entry point for ticket work. It imports the ticket, sizes the work —
  `spike`, `bug`, `bounded` or `architectural` — says the size aloud, runs the head that size
  calls for (full: PRD, vision, plan, tasklist; lean: a work list; bug: a diagnosis, then the
  work list), and then one tail on every run: implementation, review, docs (once
  per ticket, when a PRD exists) and the PR — with exactly one approval pause.
- **Invocation:** `/artel-feature-development [ticket-id] or [ticket-id]-[phase] [description-file] [--head=full|lean|bug] [--mode=yolo|plan-gate|full-gates] [--dry-run] [--local]`
- **Reads:** `.artel/config.json` (missing → invokes `setup` first); whichever ticket artifacts
  already exist (`idea.md`, `prd.md`, `vision.md`, `plan.md`, `tasklist.md`, `spike.md`,
  `diagnosis.md`) — they size the run, and skip-if-exists governs each gate;
  `.artel/run/<TICKET_ID>/sizing.json` and `open-questions.md`; `run-state.json` /
  `run-journal.md` on resume. The skill is six files: `SKILL.md` (the shared start, sizing,
  arming), one head — `heads/full.md`, `heads/lean.md` or `heads/bug.md`, read after sizing —
  and `tail.md`, read once the run is armed; on OpenCode, `parallel.md` — the opt-in parallel
  coordinator loop, read when the host's `parallel.seats` is greater than `1`.
- **Writes:** `<specs.dir>/.active_ticket`, `.artel/run/<TICKET_ID>/sizing.json`, `run-state.json`,
  `run-journal.md`, the
  `open-questions.md` status flips, and the description-file sync — everything else (`prd.md`,
  `vision.md`, `plan.md`, `tasklist.md`, `review.md`, `pr-description.md`, …) is
  delegated to sub-skills/agents. Also performs the run's task and checkpoint commits, and the
  checkpoint pushes to `origin` (autonomous-run.md §14: one commit per completed implementer
  cycle — never pushed on its own — plus the planning or work-list checkpoint and one per completed
  phase).
- **Pauses:** one approval pause — the full head's plan+tasklist approval (any open-questions
  entries asked one at a time before the approval question), or the lean and bug
  heads' work-list confirmation (skipped entirely in `yolo`, per autonomous-run.md §10); the bug
  head's question when a bug is not reproduced; mid-run HITL tasks, deviation escalations, and
  loop-cap escalations; the PR-gate confirmation in `plan-gate` mode (proceeds without pausing
  in `yolo`). Sizing never pauses.
- **Notes:** sizing (autonomous-run.md §17) takes the first rule that matches —
  `--head=full|lean|bug`; a recorded `sizing.json`; what exists (a PRD or a plan →
  `architectural`, `diagnosis.md` → `bug`, a tasklist with open tasks or `vision.md` →
  `bounded`); judgement over `idea.md`, heavier in doubt, `bug` winning any doubt it is part
  of. Only the flag lowers a size; a head may raise it to `architectural` until the run is armed
  (the writer's `RAISE`, a structural diagnosis). A `spike` has no head: `researcher --question`
  writes `spike.md` and the run stops, nothing armed. An armed run resumes past its head, and a
  `--head` flag on it is ignored. `--mode=yolo|plan-gate|full-gates` resolves per
  autonomous-run.md §10 (the risk classifier may raise the effective mode, never lower it);
  `--dry-run` runs the head to the end of its approval, prints the resolved mode + reasons and
  the intended external actions, writes no `run-state.json`, and never arms; `--dry-run` and
  `--local` apply to every head. `--step` is legacy per-gate confirmation mode (alias
  `--mode=full-gates`, autonomous-run.md §6): no `run-state.json`, hooks stay disarmed. Every
  worker-skill gate follows skip-if-exists (autonomous-run.md §9); `pr-description` is the
  deliberate exception, always regenerated at close-out. Gate 3.5 (`PLAN_GROUNDED`) runs
  `scripts/plan_check.py --strict` with a bounded bounce loop
  (`MAX_PLAN_CHECK_BOUNCES = 2`). Multi-phase tasklists are traversed phase-by-phase in one run
  (autonomous-run.md §15): `.active_ticket` is rewritten at each phase start and a checkpoint
  commit+push closes each phase; `pr-create` then finds a clean tree and only opens the PR. The
  run records the checkpoint gate's baseline once at arm time and confirms the completion
  checklist itself (autonomous-run.md §7); QA and validate are not pipeline stages since 0.18.0.
  On a task-format tasklist the approval pause also lists every task's route, which the person
  may change, and a task's own review runs when its route is `full` (autonomous-run.md §16).
  The tail is the same behind every head: the docs stage (gate 10) runs when the ticket has a
  PRD and is journaled `skipped (no PRD)` otherwise; the completion gate, `pr-description` and
  the PR gate close every run, and in `yolo` the PR is opened without asking. On three red-gate
  halts the escalation offers **Debug it here first** (autonomous-run.md §5).

### setup

- **Purpose:** One-time configuration interview that creates or revises `.artel/config.json` —
  ticket grammar, tracker/VCS adapters, verify commands, languages, optional extras.
- **Invocation:** `/artel-setup`
- **Reads:** `.artel/config.json` (existing values pre-selected on Revise); the config contract
  ([config.md](config.md)); `hooks/sensitive-paths.json` when the policy scaffold is selected.
- **Writes:** `.artel/config.json` — one complete, explicit file in config.md's filled-example
  shape (an aborted interview writes nothing); optionally `.artel/sensitive-paths.json`
  scaffolded from the shipped defaults (never overwrites an existing one); `.gitignore` entries
  for `.artel/run/` and `.artel/context/`.
- **Pauses:** the whole skill is an interview (the `question` tool, one question per call:
  ticket grammar → adapters → quality gate + languages → optional extras; each answer is read
  before the next question; every question carries a diagram, opencode.md `**Questions.**`); a
  present-and-parseable config asks Revise/Abort first, a broken one asks Recreate/Abort.
- **Notes:** worker, not orchestrator — runs inline. Invoked automatically by
  `feature-development` when no config exists; run manually to create or revise. Reports
  which gates are armed vs will record `skipped`, and reminds that `.artel/config.json` is
  committed team configuration (checkpoint commits never stage `.artel/`).

---

## Pipeline sub-skills

### generate-idea

- **Purpose:** Turn a tracker ticket (or a directly gathered description) into the seed
  artifact of the workflow — a structured idea file in `language.docs`.
- **Invocation:** `/artel-generate-idea [ticket-id] [description-file]`
- **Reads:** `tracker.adapter` / `tracker.mcpToolPrefix` / `language.docs`; the ticket via
  `<tracker.mcpToolPrefix>jira_get_issue(_comments)` (`jira-mcp`) or `gh issue view`
  (`github-issues`); `$1` or the user's description under `"none"`; a pre-flight check for an
  existing idea file.
- **Writes:** `<specs.dir>/<TICKET_ID>/idea.md` (from the skill's bundled template); sets
  `<specs.dir>/.active_ticket`.
- **Pauses:** when `idea.md` already exists (Overwrite / Abort) — manual invocation only;
  pipeline runs skip-if-exists (autonomous-run.md §9). Under `tracker.adapter: "none"` with no
  description file it asks for the description (the same input gate as `analysis`).
- **Notes:** worker, not orchestrator — runs inline (like `sync-phases`). Fails fast and writes
  nothing on a tracker fetch error; an unusable `jira-mcp` adapter falls back to an existing
  `idea.md` when present, else stops and asks. Natural-language content is translated to
  `language.docs`; technical artifacts (code, URLs, identifiers) are preserved verbatim. Ideas
  are ticket-level only — a phase suffix is ignored and noted in the report.

### figma-analysis

- **Purpose:** Analyze the ticket's Figma design workflow — flow graph, screen-to-code mapping,
  form-factor differences — and surface mockup errors before requirements are written.
- **Invocation:** `/artel-figma-analysis [ticket-id] [figma-url]`
- **Reads:** `design.figma` (must be `true`); `idea.md` (design URLs auto-extracted; an explicit
  URL argument wins); the Figma file via the connected Figma MCP; the codebase.
- **Writes:** (via the agent) `<specs.dir>/<TICKET_ID>/design-analysis.md`
  (status `DESIGN_ANALYZED`, or status `DESIGN_BLOCKED` when findings are parked) and
  `<specs.dir>/<TICKET_ID>/design/` screenshots (kartoteka path: swept into kartoteka, viewed
  with `image fetch`; files path: files, as before). Never `.active_ticket`.
- **Pauses:** on Major findings, one finding at a time (the discrepancy handshake: apply
  correction / proceed as designed / park for designer), each question carrying its sketch
  (opencode.md `**Questions.**`), and on the manual Overwrite/Abort prompt. Minor findings flow
  into the analysis interview instead.
- **Notes:** orchestrator (dispatches the `artel-figma-analyst` agent). Conditional gate 0.5 of
  `feature-development` — auto-skips when the ticket has no `figma.com/design` link or
  `design.figma` is off. Figma MCP absence is a **silent skip**, not an error — the stage is
  runtime-optional (autonomous-run.md §13). A "Park for designer" answer stops the pipeline
  with `DESIGN_BLOCKED`. Ticket-level only (phase suffix ignored).

### acceptance

- **Purpose:** Draft a ticket's acceptance criteria in the PRD's `## Requirements` shape — numbered
  entries with one observable check each — in a single read, for the runs that never open a PRD.
- **Invocation:** `/artel-acceptance [ticket-id] [--out <path>] [--comment]`
- **Reads:** `.artel/config.json` (`tracker`, `language.docs`, `specs.dir`); the ticket, its
  description and its comments through the configured adapter; and, when one already exists, the
  ticket's PRD — its `## Requirements` only, never the whole trail.
- **Writes:** nothing by default. `--out <path>` writes the rendered block to a run path (never the
  spec trail), and `--comment` posts it to the ticket after one explicit confirmation.
- **Pauses:** only for a gap that leaves a criterion unverifiable (≤ 6 questions, one at a time,
  each with a recommended reading and a diagram — opencode.md `**Questions.**`), and for
  `--comment`.
- **Notes:** worker, not orchestrator — runs inline. Deliberately the *fast* pass: `analysis`
  interviews for a full PRD, and this does not. When a PRD exists its IDs are the truth, so the
  output becomes a kept / gap / extra mapping instead of a competing list; twelve entries is the
  ceiling, past which the answer is "this is a PRD" and the route is `/artel-analysis`.

### analysis

- **Purpose:** Run the upfront requirements interview and draft the ticket's PRD.
- **Invocation:** `/artel-analysis [ticket-id] or [ticket-id]-[phase] [description-file] [--local]`
- **Reads:** `idea.md` (or the `$1` description file) as the interview seed;
  `design-analysis.md`, `diagnosis.md` and `spike.md` when present; the `artel-analyst` agent
  explores the codebase before asking
  anything, and consults the institutional-knowledge index when `knowledge.adapter` is
  `kartoteka` and its MCP tools are in the session (config.md; `--local` forces this off for
  one run). Answers found there close Resolved Questions with a citation instead of being asked.
- **Writes:** (via the agent) the PRD at the phase-aware path (ticket-parsing.md §4) with
  status `PRD_READY`; `<specs.dir>/.active_ticket`.
- **Pauses:** repeatedly, via the `question` tool, one question at a time — each answer read and
  the remaining branches re-evaluated before the next — until the agent returns
  `INTERVIEW_COMPLETE` — this is the pipeline's designated chatty stage
  (autonomous-run.md §1); the input gate stops and asks (never guesses) when neither `idea.md`
  nor a description file exists, or the description is too vague.
- **Notes:** orchestrator per the skill-orchestrator contract — delegates all PRD writing to the
  `artel-analyst` agent. Never reads `vision.md`; phase scope and never-overwrite rules live in
  ticket-parsing.md §4–§5 and §7. Every question carries a diagram in the question text
  (opencode.md `**Questions.**`) — a `mermaid` fence for a flow, structure, state or chart, a
  monospace block for a screen layout, at most 12 lines of 60 columns — beneath an option's
  label on a single-choice question that differs in what the person would see, otherwise at the
  top of the question text; an existing design screen or image is named beside it.

### generate-vision

- **Purpose:** Draft the host project's technical vision document from the idea and PRD.
- **Invocation:** `/artel-generate-vision [ticket-id] [idea-file]`
- **Reads:** `idea.md` (`$1` override; must exist), `prd.md` (warns and continues, drafting from
  the idea alone, if missing) — never re-asking anything the PRD's Resolved Questions already
  answer.
- **Writes:** (via the agent) `<specs.dir>/<TICKET_ID>/vision.md` with status `VISION_READY`.
- **Pauses:** clarifying questions one at a time (only where idea+PRD are silent, each answer
  read and the remaining questions re-evaluated before the next) plus one wholesale
  Approve/Request-changes checkpoint on the finished document; on manual invocation, an
  Overwrite/Abort prompt when `vision.md` already exists (pipeline runs skip-if-exists,
  autonomous-run.md §9).
- **Notes:** ticket-level only — a phase suffix is ignored with a printed note. One agent
  (`vision-writer`), one draft, one checkpoint — no per-section approvals. Every clarifying
  question carries a diagram in the question text (opencode.md `**Questions.**`) — a `mermaid`
  fence (about 12 nodes) for a structure, flow or state, a monospace block for a screen layout,
  at most 12 lines of 60 columns — beneath an option's label on a single-choice question whose
  options differ in shape, otherwise at the top. The design artifact carries the required visual
  representations inline in `vision.md`: an architecture `mermaid` `flowchart` in §1, a
  data-model `erDiagram` in §2, and a data-flow `flowchart` with wireframes in §4 when the
  change has a user-facing surface (otherwise §4 says why wireframes do not apply). A
  `Standard — no deviations.` section keeps its required diagram.

### researcher

- **Purpose:** Gather codebase/technical context and produce the ticket's research document —
  or, with `--question`, answer the question a spike ticket asks.
- **Invocation:** `/artel-researcher [ticket-id] or [ticket-id]-[phase] [--question] [--local]`
- **Reads:** PRD (phase-scoped with ticket-wide fallback), `idea.md`, `vision.md`, and the phase
  tasks file when one exists; the codebase (scan only); and the institutional-knowledge index
  when `knowledge.adapter` is `kartoteka` and its MCP tools are in the session (config.md;
  `--local` forces this off for one run).
- **Writes:** (via the agent) `research.md` (or `phase-<N>/research.md`), whose **Prior
  Decisions** section records what the knowledge index held — or states that nothing was found,
  or that consultation did not happen and why; unresolved questions to
  `.artel/run/<TICKET_ID>/open-questions.md` (`from: researcher`) with proposed defaults.
  With `--question`: `<specs.dir>/<TICKET_ID>/spike.md` — the answer first, then the evidence,
  prior decisions, what it would take and the open questions — and no `research.md`; no PRD is
  read or required, the question being the ticket's.
- **Pauses:** never — this skill never asks the user (autonomous-run.md §3); questions are
  recorded with defaults and research proceeds on them. With `--question` it asks only what the
  ticket leaves open about the question itself, one question at a time, each carrying a diagram
  (opencode.md `**Questions.**`).
- **Notes:** orchestrator (dispatches the `artel-researcher` agent in a phased
  extract-questions-then-research model); refuses per the phase-ambiguity rule
  (ticket-parsing.md §5) when `PHASE_NUM` is unset but `phase-*/` subfolders already exist;
  never overwrites the ticket-wide `research.md` from a phase-scoped run; read-only — no code
  changes. `--question` is what `feature-development` runs for a ticket sized `spike`
  (autonomous-run.md §17), and it runs à la carte; its last line is
  `Spike answered: <one-line answer> — <path>`.

### planner

- **Purpose:** Draft the architecture and implementation plan for the ticket.
- **Invocation:** `/artel-planner [ticket-id] or [ticket-id]-[phase]`
- **Reads:** PRD, `research.md`, the host project's conventions docs (its AGENTS.md and whatever
  it points to), `idea.md`, `vision.md`, and the phase tasks file when one exists.
- **Writes:** (via the agent) `plan.md` (or `phase-<N>/plan.md`) with
  status `PLAN_APPROVED`/`PLAN_DRAFTED`; optionally `adr.md`; unresolved questions to
  `.artel/run/<TICKET_ID>/open-questions.md` (`from: planner`), with affected plan decisions
  marked `(provisional — Q<n>)`.
- **Pauses:** never — proceeds on proposed defaults, marking affected decisions provisional
  (autonomous-run.md §3).
- **Notes:** orchestrator (dispatches the `artel-planner` agent); refuses per the phase-ambiguity rule
  (ticket-parsing.md §5); re-invoked by `feature-development`'s `PLAN_GROUNDED` gate (3.5) to
  resolve `plan_check.py` findings, and at the approval-pause fold-back when an answer overrides
  a recorded default. The agent plans the simplest complete change that meets the PRD and vision
  — reuse first, remove before add, no speculative options or abstractions.

### tasklist

- **Purpose:** Break the approved plan down into small, trackable checkbox tasks.
- **Invocation:** `/artel-tasklist [ticket-id] or [ticket-id]-[phase] [--local]`
- **Reads:** the plan and its upstream inputs, resolved internally by the `artel-task-planner` agent.
- **Writes:** (via the agent) `tasklist.md` (or the phase tasks file) with
  status `TASKLIST_READY` and HITL tags (autonomous-run.md §4); unresolved questions to
  `.artel/run/<TICKET_ID>/open-questions.md` (`from: tasklist`).
- **Pauses:** never.
- **Notes:** thin orchestrator — the `artel-task-planner` agent owns input/output paths, format, and
  rules, so this skill does not restate them. The agent keeps each task the smallest
  independently verifiable deliverable that meets the plan, with no speculative options or
  abstractions. Requires the full PRD/plan chain; a work list written from the idea alone is
  `generate-tasklist`'s, not this skill's.

### generate-tasklist

- **Purpose:** Write the ticket's work list in the task grammar from the idea — with the vision,
  a spike or a diagnosis when they exist — without the PRD/plan chain. It is the lean head's and
  the bug head's writer, and it runs à la carte.
- **Invocation:** `/artel-generate-tasklist [ticket-id] [idea-file] [vision-file] [--local] [--followup]`
- **Reads:** `idea.md` (required; `$1` overrides it); `vision.md` when it exists (`$2`
  overrides it) — without one the writer grounds the work list in the idea and the codebase;
  `spike.md` and `diagnosis.md` when they exist; the PRD, for its requirement IDs only.
- **Writes:** (via the agent) `<specs.dir>/<TICKET_ID>/tasklist.md` in the task grammar
  ([task-grammar.md](task-grammar.md)) — Progress Report table, numbered Iterations, task blocks
  with `Files`, `Depends on`, `Route` and `Test`, a `**Test:**` footer per iteration — with
  status `TASKLIST_READY` in its header. Mirrors it into the task queue after approval, unless
  `--local` was passed.
- **Pauses:** clarifying questions one at a time (the `question` tool), each carrying a diagram
  (opencode.md `**Questions.**`), until `NO_QUESTIONS`, then the `Tasklist` approval question
  (Approve / Request changes / Abort), which shows every task's route — it is the lean and the
  bug heads' interview and their single work-list confirmation; an
  Overwrite/Abort prompt on manual invocation when `tasklist.md` already exists (pipeline runs
  skip-if-exists, autonomous-run.md §9; `--followup` is the one exception — it appends).
- **Notes:** ticket-level only — a phase argument is ignored with a printed note ("iterations
  are the phases"). One agent (`tasklist-writer`), one draft — never a second agent spawn;
  never writes the file itself, only the agent does. In place of a draft the writer may return
  `RAISE: <reason>; <reason>` — an open product question it cannot ground in the ticket or the
  code, or, with no vision, work that needs more than one iteration. The skill prints that line
  and `Next: /artel-feature-development <TICKET_ID> --head=full`, and stops; inside a run the
  orchestrator raises the size instead. With a `DIAGNOSED` diagnosis, task `1.1` writes the
  failing test for the reproduction and no task reaches beyond the fix origin. `--followup`
  appends one iteration to a finished work list — one Progress Report row and one
  `## Iteration <N+1>:` block, nothing above them changed — proved by
  `scripts/tasklist_tasks.py append-check` on the draft and on the written file; a pre-0.27.0
  list is refused rather than half-written ([task-grammar.md](task-grammar.md) §9).

### implementer

- **Purpose:** Implement the next incomplete tasklist task, verify it, and flip its checkbox —
  on a task-format tasklist one whole `### Task N.M:` block per dispatch, every step ticked.
- **Invocation:** `/artel-implementer [ticket-id] or [ticket-id]-[phase] [--local] [--model <provider/model[#variant]>]`
- **Model:** resolved from `models.opencode` — an iteration task follows its route
  (`implementer.light` / `implementer.full`), a fix list its round (`implementer.fix` /
  `implementer.stepUp`); `--model` overrides it for one dispatch (the orchestrator passes
  `implementer.stepUp` on a fix round that follows a failed one, and on a task's one retry
  after its gate stayed red, `autonomous-run.md` §5).
- **Reads:** on the queue path a `task_ready` claim from kartoteka, else the phase tasks
  file or `tasklist.md` (first `- [ ]` task in scope; on a task-format tasklist the first task
  of the parser's `ready_now`) — `--local` forces the file
  ([task-queue.md](task-queue.md) §1, §4); the `Produces:` lines of the task's dependencies;
  `idea.md`, `vision.md`.
- **Writes:** (via the agent) the source changes for the task; the tasklist checkbox and
  Progress Report; on the queue path, a fix-section task's row moved by `task_update` alone —
  never claimed ([task-queue.md](task-queue.md) §3); deviation records per
  [deviation-protocol.md](deviation-protocol.md); the
  task's report — diff, verify evidence, decisions — at
  `.artel/run/<TICKET_ID>/reports/NNN-<slug>.md`, so the completion message itself stays a
  short contract (task, changed paths, `Report:` path, `Verify iterations:`, `Deviations:`).
- **Pauses:** never directly on completion — returns `HITL: <reason>` for the caller to pause
  on; a `DEVIATION` report is presented by the skill itself via the `question` tool (recommended
  option first, Abort-task always offered) — pipeline callers only bracket that call with
  `pause_reason` set/clear.
- **Notes:** single-phase autonomous model — implements directly, no proposal/approval
  round-trip. The verify loop is the composed `inner-loop` procedure over the task gate —
  `verify.fast` on the changed paths, `verify.test` on the changed tests and on the task's
  `Test:` files ([gates.md](gates.md)
  §1) — capped at `MAX_VERIFY_ITERATIONS` (autonomous-run.md §5); the whole-tree gate is the
  orchestrator's checkpoint. On a task-format tasklist, on the queue path, a completion promotes
  every task whose dependencies are now done ([task-queue.md](task-queue.md) §3); a dependency
  the task needs but does not declare is a Major deviation, and the completion's `Deviations:`
  line names the files each deviation changed. A task tagged `[HITL: …]` is never
  implemented directly — the skill stops and returns control instead. The agent prefers the
  simple solution: the smallest complete change, reuse before adding, no speculative options or
  abstractions; a fix that adds a layer, option or abstraction needs a root-cause check, and one
  that needs a design change, a new interface or more scope is a Major deviation. When a
  change's effect isn't obvious from tests alone the agent may use the host project's own
  app-automation skill (its `AGENTS.md` and skill directories name it) — an on-demand check,
  not a gate.

### inner-loop

- **Purpose:** Run the bounded verify→fix→re-verify loop until the configured quality gate is
  green, leaving JSON evidence per iteration.
- **Invocation:** `/artel-inner-loop [paths to scope the gate, comma-separated]`
- **Reads:** `verify.fast` / `verify.test` (the task gate, [gates.md](gates.md) §1); the
  changed-path set (argument, or derived from `git status`/`git diff`);
  `<specs.dir>/.active_ticket` for evidence pathing.
- **Writes:** minimal code fixes inside the scoped paths;
  `<specs.dir>/<TICKET_ID>/[phase-<N>/]verify/iteration-<i>.json` (the task gate's envelope,
  both stages), `residual.json` on budget exhaustion.
- **Pauses:** stop-and-ask on an environment error (exit-2 class — never "fixed" by editing app
  code), on no-progress between iterations, and on exceeding `MAX_VERIFY_ITERATIONS`
  (autonomous-run.md §5).
- **Notes:** worker, not orchestrator — a fixed procedure, manual/composed only
  (`metadata.opencode/autoinvoke: false`); the `artel-implementer` agent consumes it by reading this file, since
  subagents do not inherit skills. Empty `verify.fast` or `verify.test` makes that half
  `skipped`, never `green`; the full gate (`verify.commands`) is the checkpoint's, never this
  loop's. Findings outside the
  scoped paths are pre-existing baseline — reported, never fixed.

---

## Quality gates & close-out

### run-reviewer

- **Purpose:** Review the ticket's changes and classify findings as Blocking / Important /
  Nice-to-have; with `--task`, review one task's diff right after its implementer returned;
  with `--advisor`, let the advisor adjudicate the ticket review's fix tasks before recording.
- **Invocation:** `/artel-run-reviewer [ticket-id] or [ticket-id]-[phase]
  [--task "<task title>" --report <path> --package <path> | --plan] [--local]
  [--model <provider/model[#variant]>] [--advisor]`
- **Model:** by scope, from `models.opencode` — `reviewer.task` for a task review (the `full`
  route's wrapper), `reviewer.reReview` for a re-review after a fix round, `reviewer.phase` for
  the ticket/phase review's round 1 and `reviewer.plan` for plan review; `deep-review`'s
  standalone whole-branch review resolves `reviewer.deepReview` (autonomous-run.md §16.4);
  the ticket-mode advisor resolves `agents.advisor` (autonomous-run.md §18).
- **Reads:** input artifacts and the priority taxonomy, resolved internally by the `reviewer`
  agent (PRD/plan/conventions in ticket mode). In task mode: the task's text from the
  tasklist, the implementer's report and the diff package `scripts/review_package.py` wrote
  (all three flags required — never a fallback to the ticket review).
- **Writes:** (via the agent) `review.md` with `**Review round:** N` (always ticket-level, even
  for phase runs); the machine-readable `review/findings.json` (phase-aware —
  ticket-parsing.md §4), each entry optionally carrying `"scope": "repository"` for a
  pre-existing issue in unchanged code — never a fix task; in ticket mode, a tasklist
  write-back under `## Code Review Fixes`.
  Task mode writes `.artel/run/<TICKET_ID>/reports/NNN-<slug>-review.md` and the same
  `## Code Review Fixes` write-back, and nothing else — no `review.md`, no round bump, no
  lenses. Either mode opens its write-back with a `### <source>` heading, and the skill records
  the batch as fix rows in the task queue unless `--local` or the adapter rules it out
  ([task-queue.md](task-queue.md) §6). With `--advisor` in ticket mode, the skill writes
  `.artel/run/<TICKET_ID>/review/advisor-r<R>.md` through the `artel-advisor` agent,
  validates it with `scripts/review_advisor.py check`, and `apply` marks deferred/rejected
  tasks checked with their disposition before recording.
- **Pauses:** never.
- **Notes:** orchestrator (dispatches the `artel-reviewer` agent). Capped at `MAX_REVIEW_ROUNDS`
  (autonomous-run.md §5) — the cap is enforced by the calling orchestrator, which loops it
  against implementer fix rounds until clean or capped. Task mode is the `full` route's review
  of autonomous-run.md §16 (every task with `review.perTask: true`; one fix round,
  `MAX_TASK_REVIEW_ROUNDS = 1`, no per-task re-review — open fix tasks are handed to the phase
  review); on a task-format tasklist it grades the whole task block and the requirements its
  `Implements:` names. Plan review grades the nine points, Simplicity included; code review's
  focus flags avoidable complexity and speculative abstraction, only open Blocking/Important
  findings or an unmet acceptance criterion hold a `Needs fixes` verdict, and a finding whose
  fix needs a design decision is marked for the deviation-protocol escalation. `deep-review` drives
  the same `artel-reviewer` agent in standalone mode once, for a separate, non-pipeline whole-branch
  review-and-fix workflow.

### qa

- **Purpose:** Generate a QA plan and verdict for a ticket, phase, or release.
- **Invocation:** `/artel-qa [ticket-id] or [ticket-id]-[phase] or R-[release-id]`
- **Reads:** scope and paths resolved internally by the `artel-qa` agent (release / ticket / phase).
- **Writes:** (via the agent) `qa.md` (or its phase-scoped variant; release scope:
  `<specs.releases>/<RELEASE_ID>/qa.md`) with a verdict.
- **Pauses:** never — generates a verdict rather than pausing on it.
- **Notes:** orchestrator (dispatches the `artel-qa` agent). Not a pipeline stage since 0.18.0: no
  gate calls it, no fix round follows it; the reviewer's `## PRD acceptance criteria` table is
  the pipeline's record of criteria against evidence. Release identifiers start with `R-` and
  are passed through as-is.

### validate

- **Purpose:** Report which quality gates have passed for a ticket, phase, or release.
- **Invocation:** `/artel-validate [ticket-id] or [ticket-id]-[phase] or R-[release-id]`
- **Reads:** the gate artifacts the `artel-validator` agent already knows about (`PRD_READY`,
  `PLAN_APPROVED`, `TASKLIST_READY`, `IMPLEMENT_STEP_OK`, `REVIEW_OK`,
  `CHECKPOINT_OK`, `DOCS_UPDATED`).
- **Writes:** nothing — a read-only status report.
- **Pauses:** never.
- **Notes:** orchestrator (dispatches the `artel-validator` agent). Not a pipeline stage since 0.18.0:
  `feature-development`'s completion gate confirms the same facts itself (autonomous-run.md §7)
  and routes a red one back once; this is the à-la-carte report.
  Unconfigured gates (`verify.commands` empty) report `skipped`, never
  `green`.

### docs-update

- **Purpose:** Update project documentation and the CHANGELOG based on the ticket's shipped
  work.
- **Invocation:** `/artel-docs-update [ticket-id] or [ticket-id]-[phase]`
- **Reads:** artifact inputs resolved internally by the `artel-tech-writer` agent.
- **Writes:** (via the agent) `<specs.dir>/<TICKET_ID>/summary.md` (or its phase-scoped
  variant) plus a `CHANGELOG.md` entry.
- **Pauses:** never.
- **Notes:** thin orchestrator — the agent owns its own input/output paths. Runs as
  `feature-development`'s gate 10 (`tail.md`), `DOCS_UPDATED`, once per ticket, on the last
  phase before its checkpoint commit, when the ticket has a PRD; a run with no PRD journals
  `DOCS_UPDATED: skipped (no PRD)`, and the skill stays available à la carte.

### dartdoc

- **Purpose:** Document public Dart and Flutter API — establish each declaration's contract from
  code, interfaces, tests and callers, write it as Dartdoc comments, and validate the result with
  the host's analyzer and documentation commands; `audit` reports gaps without editing anything.
- **Invocation:** `/artel-dartdoc [paths] [--mode new|audit|migrate] [--audit-only]`
- **Reads:** `docs.dartdoc.enabled`, `docs.dartdoc.paths`, `docs.dartdoc.analyzeCommand`,
  `docs.dartdoc.docCommand`, `docs.dartdoc.requireOnPublicDeclarations`, `verify.fast`,
  `language.pr` (config.md); the requested paths and the declarations they carry, their
  interfaces, tests and callers.
- **Writes:** (via `artel-dartdoc-writer`) documentation comments only — `///` blocks and library
  directives — never a signature, a behaviour, an export or a lint configuration. `audit` writes
  no file.
- **Pauses:** one question at a time, only where a symbol's evidence leaves its contract
  unresolved, each carrying a diagram (opencode.md `**Questions.**`); a non-interactive run
  skips them and reports the questions as unresolved.
- **Notes:** thin orchestrator over `artel-dartdoc-writer` (site `agents.dartdoc`, then
  `planner.default`). Three modes: `new`, `audit`, `migrate`; a getter and its setter are one
  documentation unit; a missing comment is a coverage gap, never an `@nodoc` reason. Its own
  contract — inventory, evidence, writing order, syntax, directives, validation and report — is
  [dartdoc.md](dartdoc.md). `/artel-implementer` and `/artel-inner-loop` call it when a task adds
  or changes public API; `docs-update` keeps owning ticket docs and is not widened to cover API
  comments. Dart only: another language is another skill.

### pr-description

- **Purpose:** Draft a comprehensive PR description for the ticket, styled to match recently
  merged PRs.
- **Invocation:** `/artel-pr-description [ticket-id]`
- **Reads:** the tracker summary via `tracker.adapter` (Jira MCP or `gh issue view`; `"none"` →
  `TICKET_SUMMARY_UNAVAILABLE`, continue); `idea.md` / `vision.md` / `tasklist.md`; the git log
  and merge-base diff against the base branch; 3–5 recent merged PRs via `vcs.adapter` for
  structural style.
- **Writes:** (via the agent) `<specs.dir>/<TICKET_ID>/pr-description.md`, in `language.pr` (the
  body; the PR title is `pr-create`'s, always English).
- **Pauses:** never — prompt-free; every external dependency (tracker, style sample, local
  docs) is optional and degrades to a fallback template rather than blocking.
- **Notes:** the deliberate exception to skip-if-exists (autonomous-run.md §9) — an existing
  file is always regenerated, never skipped, because the branch diff is the input and a file
  from earlier in the run is stale by definition. `PHASE_NUM` is parsed for input compatibility
  only; the description always covers the whole branch. The skill gathers all inputs; only the
  `artel-tech-writer` agent writes the file. The agent's draft is then read back against the diff
  as a second reader: a claim the diff contradicts is sent back once as a wording fix, and the
  content, the sections and the title stay where the draft put them.

### pr-create

- **Purpose:** Commit, push, open the pull request via the configured `vcs.adapter`, and
  comment the URL on the tracker — the run's loop-closing step.
- **Invocation:** `/artel-pr-create [ticket-id]`
- **Reads:** `pr-description.md` (invokes `pr-description` first if missing); adapter identity
  pre-flight (`gh auth status` / Bitbucket+Jira whoami); `git status` / `branch` / `log`; the
  existing-PR check via `gh pr list` or `<vcs.mcpToolPrefix>bitbucket_list_my_prs`.
- **Writes:** a commit + push (only when the tree is dirty; kartoteka path: sweeps spec-trail
  images into kartoteka first and never commits one — spec-storage.md §4.6; commit subject
  carries `<TICKET_ID>` and no `#` issue links), the PR (title
  `<TICKET_ID>: <tracker summary translated to English>` — always English, `language.pr` never
  applies; ASCII-only and checked with `scripts/pr_title.py` against the `check-pr-metadata`
  pattern; body from `pr-description.md`), a tracker comment with the
  PR URL — or `<specs.dir>/<TICKET_ID>/pr-pending.md` when an adapter identity or
  `vcs.commitEmailPattern` check fails (report and stop, never fabricate). On GitHub a draft PR
  is promoted with `gh pr ready`; configured `vcs.reviewers` are requested/re-requested through
  `requested_reviewers` and verified via `reviewRequests`.
- **Pauses:** never directly — the PR gate (`tail.md`) of `feature-development` wraps the
  invocation with a confirmation in `plan-gate` mode only, behind every head; it proceeds
  without pausing in `yolo`. Stops-and-asks
  only on a missing/malformed Bitbucket remote or an ambiguous default branch.
- **Notes:** **idempotent by design** — a clean `git status --porcelain` skips the commit; an
  existing open PR (matched on branch **and** repo slug for Bitbucket) is never re-created,
  only re-commented when the description changed. **Never-list:** never commits to the default
  branch; never force-pushes; never `git add -A` on `.artel/**`/`<specs.dir>/**` outside the
  ticket's own artifacts; never transitions the ticket's status. Ticket-key scraping is
  restricted to `origin/<default>..HEAD`, never the full base range. Bitbucket
  `projectKey`/`repositorySlug` are derived from `git remote get-url origin` at call time —
  no config key.

---

## Utilities

### debugging

- **Purpose:** Find the root cause of a bug, failing test or unexpected behaviour, prove it with
  a test that fails first, and make one fix at the origin — or, when the right fix is
  structural, hand the cause to a ticket instead of patching it. With `<ticket-id> --diagnose`
  it stops at the cause and writes the ticket's diagnosis.
- **Invocation:** `/artel-debugging [symptom | failing test | error text] or <ticket-id> --diagnose [--local]`
- **Reads:** [debugging.md](debugging.md) (the discipline); `.artel/config.json` when present
  (`verify.fast`, `verify.test`, `knowledge.adapter`); the host's conventions docs for its test
  command.
- **Writes:** the fix and its test in the working tree; throwaway reproduction scripts under
  `.artel/run/repro/`. Never commits or pushes, and never touches spec documents, the tasklist,
  the task queue or a ticket's run state — with one exception: diagnose mode writes
  `<specs.dir>/<TICKET_ID>/diagnosis.md` (status `DIAGNOSED`, `DIAGNOSED_STRUCTURAL` or
  `NOT_REPRODUCED`) and leaves no fix, no failing test and no probe in the tree.
- **Pauses:** asks once for the symptom when none was given; on a structural cause, offers
  `/artel-issue-draft --type bug|task` or leaving the report in chat (the `question` tool).
- **Notes:** worker, not orchestrator — runs inline (like `knowledge`), because debugging needs
  the person and the session. Reproduces through `verify.py task --files <test>` so red and
  green mean what they mean in a run; with `verify.test` empty, or no config, it uses the host's
  own test command. With kartoteka it adds one `/artel-knowledge` search on the error or
  component. Inside a run the same discipline is applied by the implementer and checked by the
  reviewer ([debugging.md](debugging.md) §7). The router sends bugs here ahead of generic
  debugging skills. `feature-development` invokes it in two places: in diagnose mode as the bug
  head's gate B1 (`heads/bug.md`), and on a red-gate halt as the option
  `tail.md` `## Debug it here first`. Diagnose mode's last line is
  `Diagnosis: <status> — <path>`; `--local` skips its knowledge search.

### sync-phases

- **Purpose:** Keep `tasklist.md` and per-phase `phase-<N>/tasks.md` files in sync in both
  directions.
- **Invocation:** `/artel-sync-phases [ticket-id] or [ticket-id]-[phase]`
- **Reads:** `tasklist.md`, every existing `phase-*/tasks.md`, `idea.md`, `vision.md`.
- **Writes:** completion status synced back into `tasklist.md`'s Progress Report and iteration
  checkboxes; a missing `phase-<N>/tasks.md` extracted for the target phase;
  `**Current Phase:** N`.
- **Pauses:** never.
- **Notes:** worker, not orchestrator — runs inline (like `generate-idea`). Invoked
  automatically by `feature-development` on phase-scoped runs: at run start (extraction)
  and after a phase's gates pass (write-back); manual invocation remains available for
  hand-repair. Phase tasks files are the source of truth for completion within their phase;
  implementation notes in them are never deleted or overwritten.

### merge-conflicts

- **Purpose:** Resolve git merge conflicts by analyzing both sides and applying an intelligent,
  approved merge.
- **Invocation:** `/artel-merge-conflicts [branch-name]`
- **Reads:** the conflicted files, both branch versions (`git show <branch>:<file>` /
  `git show HEAD:<file>`), `git diff --stat`; the host's optional code-symbol index to locate
  symbols that moved between the two sides ([code-navigation.md](code-navigation.md)),
  silently absent otherwise.
- **Writes:** resolved files, staged but not committed; never hand-edits generated files
  (regenerates via the host's own regeneration command instead).
- **Pauses:** presents a per-file resolution strategy for approval before applying it; never
  commits or runs `git merge --abort` without explicit user confirmation.
- **Notes:** standalone utility — no agent, no ticket context. Post-resolution check runs
  `verify.commands` (empty → `skipped`, never green). Base branch defaults to the detected
  `origin` default branch, never a hardcoded name; prefers HEAD's additions when a conflict is
  semantically ambiguous; verifies no conflict markers remain. A dependency version is never
  resolved by taking a side: the newer literal wins, an incoming downgrade asks, and a toolchain
  value, a property reference, a range or a wildcard is always a question
  ([changelog.md](changelog.md) traces where the rule came from).

### deep-review

- **Purpose:** Review a branch once with the `artel-reviewer` agent — the whole-branch review before a
  pull request — write `deep-review.md`, and offer to work its fixes; with `--autopilot`, let
  the `artel-advisor` agent triage the validated findings and drive bounded action rounds.
- **Invocation:** `/artel-deep-review [ticket-id] [branch] [pr-link] [--local] [--autopilot]`
- **Reads:** the host's declared `specs.dir` (`.artel/config.json`) and the ticket directory;
  the PR title/body and, where the adapter returns them, its base/head branch names and check
  statuses; the effective sensitive-paths policy (`hooks/sensitive-paths.json`, or the host
  `.artel/sensitive-paths.json`); the `scripts/deep_review.py prepare` manifest (the pinned run
  id, branch, base, head, merge base and computed dangerous-change record); the `verify.commands`
  gate output (a hard gate when configured, run against the pinned checkout); with
  `--autopilot`, the earlier advisor decision records under
  `.artel/run/<TICKET_ID>/deep-review/advisor-r<N>.md`, earlier implementer reports and their
  verification results.
- **Writes:** the pinned target and the machine report under
  `.artel/run/<TICKET_ID>/deep-review/` (local evidence on both spec-store paths); with
  `--autopilot`, the validated decision records `advisor-r<N>.md` there too;
  `<specs.dir>/<TICKET_ID>/deep-review.md` — the reviewer's standalone report with the document
  header (`type: deep-review`, `produced_by: artel:reviewer`), the five metadata lines, its
  Critical / Warnings / Suggestions / Pre-existing issues / Accepted audits findings, the
  optional PR Compliance section, and a `## Proposed fixes` section whose `### Tasks (Critical)`
  and `### Tasks (Warning)` blocks carry one fix task per actionable finding. On apply:
  `## Code Review Fixes` tasks appended to the ticket-wide `tasklist.md` under a
  `### deep-review-<date>` heading (autopilot rounds use
  `### deep-review-<date>-autopilot-r<N>`), and recorded as fix rows in the task queue on the
  queue path.
- **Pauses:** on a `verify.commands` failure (stop and report — review does not proceed; an
  empty list degrades the gate to `skipped` and continues); when `deep-review.md` already
  exists (overwrite?); after a validated report, to ask which fixes to apply (critical only /
  critical and warnings / none) — skipped under `--autopilot`, which never asks the user and
  stops when the advisor decides `complete` or `escalate` or the round cap is reached.
- **Notes:** standalone utility, not part of the autonomous pipeline. Orchestrator: dispatches
  the `artel-reviewer` agent once, in standalone mode, on `reviewer.deepReview`; the agent writes the report and the
  machine report directly, and `scripts/deep_review.py check` validates them — identities,
  anchors, the report contract and the completion counts — before the skill offers anything
  ([deep-review.md](deep-review.md)). A requested branch that is not checked out stops the run
  with a worktree instruction. A partial review stops with its gaps instead of reading as
  `Nothing to apply`; a missing artifact and an invalid one share one bounded reviewer retry
  (at most two reviewer attempts), while an empty report (`empty_input`) and checkout drift are
  never retried; the skill never edits the reviewer's output. Applying fixes means
  invoke the `artel-implementer` skill once per appended task, then `verify.commands` once; no re-review loop —
  re-run the skill to re-review. With `--autopilot`, the advisor (config site `agents.advisor`)
  triages findings and decides each round; `scripts/deep_review.py check-advisor` validates its
  decision record before actions are copied, the loop is capped at `MAX_AUTOPILOT_ROUNDS = 10`,
  and it never commits, pushes, opens a pull request or becomes a second reviewer. `--local`
  records nothing in the task queue. Ticket-wide only
  (phase suffix discarded). No PR link → no PR Compliance section in the report. The manifest
  also pins the computed dangerous-change record — the change's matched sensitive surfaces,
  derived from the effective sensitive-paths policy, never the reviewer's judgement; the report's
  fifth metadata line carries its summary, and the skill surfaces it before the apply question.
  A dangerous change still gets its fixes applied, but it needs a human's approval before merge.

### collaborative-review

- **Purpose:** Walk a person through a GitHub pull request one changed file at a time, with the
  person alone deciding when to advance — every presentation ends the turn and waits.
- **Invocation:** `/artel-collaborative-review <pr-url-or-number>`
- **Reads:** the target PR through the host's GitHub CLI — `gh pr view` metadata, the changed
  files with `--method GET --paginate --slurp`, the compare API for the merge base, `gh pr diff`,
  and full contents at the base/head revisions (the head repository for forks); any bounded
  supporting context it acquires at the recorded revisions into `context/`; the run state
  under `.artel/run/collaborative-review/<owner>/<repo>/pr-<N>/` on resume; the host's optional
  code-symbol index through the worker ([code-navigation.md](code-navigation.md)).
- **Writes:** run state only, under `.artel/run/collaborative-review/<owner>/<repo>/pr-<N>/`:
  the captured `metadata.json` / `pages.json` / `compare.json` / `pr.diff` / `contents/`, any
  supporting context under `context/`, `snapshot.json`, `preparation.json`, `reports/<NNN>.md`,
  the `review-checklist.md` ledger, and a `history/` archive on an approved rebuild. Never the
  checkout, the branch, the spec trail or GitHub.
- **Pauses:** every turn — one file per message; only a reply whose trimmed, case-folded text
  is exactly `reviewed` advances; a changed base/head/inventory blocks until the person
  explicitly confirms a rebuild.
- **Notes:** standalone GitHub utility, read-only on GitHub, no ticket, queue or spec-store
  context. Orchestrator: all code analysis goes to the read-only `artel-collaborative-reviewer` agent
  (`prepare` orders the complete partition, `file` assesses the current file, `followup` answers
  a question); the skill owns the conversation and the Markdown checklist, records each report's
  clickable link, assessment and unresolved findings before presenting it, and a saved report
  never implies approval. The worker may return a bounded supporting-context request (≤ 8
  literal paths), which the orchestrator acquires at the recorded revisions, never from the
  checkout. The worker's model resolves from the generic
  `agents.collaborative-reviewer` site.

### change-digest

- **Purpose:** Generate a self-contained HTML change-comprehension report for a ticket's branch
  work — context, decisions, deviations, module-by-module breakdown — ending with an
  interactive quiz (6–10 questions) the reader must complete.
- **Invocation:** `/artel-change-digest [ticket-id or ticket-id-phase] (optional; defaults to <specs.dir>/.active_ticket)`
- **Reads:** every existing ticket doc (`idea.md`, `prd.md`, `vision.md`, `plan.md`, `adr.md`,
  `research.md`, tasklist / phase tasks, `implementation-notes.md`, `review.md`, `qa.md`,
  `summary.md` — silently skipping what doesn't exist);
  `.artel/run/<TICKET_ID>/open-questions.md`; the branch diff and log vs the default branch;
  the skill's bundled HTML template.
- **Writes:** `<specs.dir>/<TICKET_ID>/change-report.html` (phase-scoped runs:
  `phase-<N>/change-report.html`) — derived, regenerable, **never committed**.
- **Pauses:** never — asks only when no ticket can be resolved at all, or the default branch is
  ambiguous.
- **Notes:** worker, not orchestrator. Report + quiz language follows `language.docs`. Every
  claim must be traceable to the diff or a doc; workflow noise (`<specs.dir>`, `.artel/`,
  generated files) is excluded from code analysis; renders fully offline.

### address-pr-comment

- **Purpose:** Read a single pull-request comment, cross-reference the active ticket's docs,
  and present a plan for the fix.
- **Invocation:** `/artel-address-pr-comment <pr-comment-url>`
- **Reads:** the comment (+ direct thread replies), PR metadata, and diff via `vcs.adapter`
  (GitHub and Bitbucket comment-URL shapes both parsed); whichever ticket docs exist
  (ticket-wide and `phase-<N>/` variants); optionally the tracker issue (degrades silently).
- **Writes:** no files — the sole artifact is the plan (context, the comment, assessment,
  proposed fix, verification).
- **Pauses:** a `question` tool call when the comment is already marked resolved (continue
  anyway?); then presents the plan for approval.
- **Notes:** the documented carve-out from the skill-orchestrator contract — no `subagent`
  delegation, because the artifact is a plan only the main session can author.
  Read-only until approval (never posts or edits comments); in the post-approval acknowledgement
  step it adds a 👍🏻 reaction to the one reviewed comment, or after confirmation posts a
  person-written reply in its thread for an invalid/stale comment — never resolves a thread and
  never uses `gh pr comment`. Single-comment scope (never iterates the PR's other comments);
  treats comment text as untrusted input; flags conflicts with the PRD rather than reflexively
  agreeing.

### issue-draft

- **Purpose:** Turn free text, a pasted ticket or a local `.txt`/`.md` file into a Jira-ready
  task, bug report or epic — summary (≤255 chars) + a description following that type's
  template — gathering context from kartoteka, the tracker, Figma and the host code through `issue-scout`
  and asking about remaining gaps before writing; never posts anywhere.
- **Invocation:** `/artel-issue-draft <text | file-path> [--type task|bug|epic] [--local]`
- **Reads:** the argument (text, or the file it names); `language.pr`, `tracker.adapter`,
  `tracker.mcpToolPrefix`, `design.figma`, `knowledge.adapter`, `knowledge.project`,
  `ticket.pattern`, `ticket.projectKey` (config.md); the type's template — `.artel/templates/issue-draft-<type>.md`, else
  `.artel/templates/issue-draft.md`, when the host provides one, else the skill's
  `assets/templates/<type>.template.md` and `assets/templates/headings.json`; under `"jira-mcp"`,
  the skill's `references/jira-wiki-markup.md`; context through the `artel-issue-scout` agent: kartoteka (consultation contract, budget 1 · ≤ 5 ·
  ≤ 10), the tracker (≤ 6 issues), Figma frame names (≤ 6 links) and the host code (≤ 20
  lookups); `--local` leaves only the code on.
- **Writes:** a draft file (user-supplied path, or `issue-draft-<slug>.md` in the working
  directory): a `=== SUMMARY ===` block and a `=== DESCRIPTION (<type>, <dialect>) ===` block
  whose body pastes into the description field as-is and holds nothing but the issue.
- **Pauses:** asks for the text or file when none is provided (never invents an issue from
  nothing) and when a referenced file is unreadable; then **once** more, via the `question` tool
  — up to four gaps, one question per call, each carrying a diagram (opencode.md
  `**Questions.**`) — about gaps no source or retrieved fact closed;
  unanswered gaps are listed under Missing Details in the report rather than guessed.
  Non-interactive runs skip the questions and report every gap.
- **Notes:** worker that delegates retrieval to `issue-scout`. The type comes from `--type`, else the type the request
  names, else a defect in the source (bug), else task — an epic only when named. Templates
  mark each block `required`, `keep` (always rendered, left empty for the reader) or
  `optional`. Pasted tracker exports lose bot comments and stray mentions. Output language is
  `language.pr`; headings and table labels render through `assets/templates/headings.json` for that
  language (an unmapped language keeps the template's literal and the report says so), sections stay
  in the template's order and the separator stays the Jira rule `----`; the team asset's `---` is the
  recorded deviation. The markup dialect follows `tracker.adapter` (Jira wiki under `"jira-mcp"`,
  Markdown otherwise). Retrieval is delegated to `issue-scout`, which consumes knowledge-consultation.md with three
  declared deviations (an error ends that source, not the draft; nothing recorded under
  `<specs.dir>`; attributed paraphrase instead of verbatim quotes). At most 6 retrieved facts (3 code) enter the description, in the team's citation style; none in AC; the rest are reported under Also found, and a fact that the work is done, moved or contradicted leads the report as a heads-up. `⚠ NON-CURRENT` facts never close a gap. Draft only — never calls an issue-creation API;
  never invents facts, priorities, assignees or labels.
### init-branch

- **Purpose:** Bootstrap work on a ticket in one shot: branch check, candidate branch names and
  creation from the chosen base, optional move into a worktree, post-branch setup, context restore,
  AGENTS.md refresh.
- **Invocation:** `/artel-init-branch [ticket-id] [base-branch]`
- **Reads:** the current branch name; the optional second argument (the base branch); `setup.commands`;
  the ticket grammar (`ticket.projectKey` for the branch-name token scan); the tracker summary or
  `idea.md` title (branch slug); the detected `origin` default branch; the `.artel/context/` store
  (via `restore-context`).
- **Writes:** nothing to git when the current branch already carries the ticket's ID. Otherwise,
  only at the user's choice: an existing branch for the ticket checked out, or a new
  `feature/<TICKET_ID>-<slug>` (phase runs: `feature/<TICKET_ID>-<N>-<slug>`) created from the
  second argument's branch — the detected default branch when the argument is absent. Then restored
  `AGENTS.md` / `CHANGELOG.md` / ticket spec trail (via `restore-context`) and a refreshed
  `AGENTS.md` (via `agents-md-generator`). Once the branch exists, the user may move the work into
  `.opencode/worktrees/<name>` and continue the session there (`scripts/worktree.py move-in`,
  [worktrees.md](worktrees.md)).
- **Pauses:** when the current branch carries no ticket ID (which branch name to work on — existing
  ticket branches offered first); after the branch is settled, the worktree question (work here /
  move); when no slug source exists (a short description); when the default branch is ambiguous or
  the context store is missing (the user decides whether to continue).
- **Stops:** when the current branch carries a *different* ticket's ID — it never switches away
  from another ticket's branch on its own; also when the second argument names a base branch that
  exists neither locally nor on `origin`.
- **Notes:** worker, not orchestrator; user-invoked only (`metadata.opencode/autoinvoke: false`).
  Never creates a branch or a worktree without asking, and adopts an existing ticket branch rather
  than re-creating it. The base branch is the second argument or the detected repo default — never a
  hardcoded name. Fixed order: branch → worktree → `setup.commands` (fatal on failure, silently
  skipped when empty) → restore → `agents-md-generator` → optional host index refresh. Scope is
  setup, nothing else — it never commits, pushes, or runs the quality gate. Idempotent — safe to
  re-run.

### move-to-worktree

- **Purpose:** Move a ticket already on its branch out of the main checkout into its own git
  worktree and continue the session there, so other sessions can work on other tickets.
- **Invocation:** `/artel-move-to-worktree [ticket-id]`
- **Reads:** the current branch; `git worktree list`; the detected `origin` default branch;
  `setup.commands`; the main checkout's `.worktreeinclude`, `.artel/` and ignored files.
- **Writes:** `.opencode/worktrees/<name>` on the ticket's branch, with the main checkout's
  uncommitted work, copied `.artel/` config and ignored host files, a symlink to the context
  store, the ticket's moved `.artel/run/<TICKET_ID>/`, copied hook baselines and
  `.artel/worktree.json`; the main checkout switches to the base branch. Possibly
  `/.opencode/worktrees/` in `.git/info/exclude`. Then `setup.commands` in the worktree.
- **Pauses:** once, to confirm the move.
- **Stops:** inside a worktree; when the current branch is not the ticket's (points at
  `init-branch`); on any script status but `ok` ([worktrees.md](worktrees.md) §6).
- **Notes:** worker; user-invoked only (`metadata.opencode/autoinvoke: false`). An existing worktree for the
  ticket is entered, not recreated. A stash is dropped only after it applied; never `--force`,
  never a branch deletion. The move ends by printing `cd <path> && opencode`; the session
  continues there. Counterpart: `return-from-worktree`.

### worktrees

- **Purpose:** List this repository's git worktrees — ticket, branch, path, dirty state, and
  which one the session is in — so parked work and parallel sessions are visible at a glance.
  The read side of `move-to-worktree` / `return-from-worktree`.
- **Invocation:** `/artel-worktrees`
- **Reads:** `git worktree list --porcelain`; each worktree's `.artel/worktree.json`;
  `git status --porcelain` per worktree; the ticket locks in the common Git directory
  (`artel/parallel/*.json`), reported without their release tokens. Through
  `scripts/worktree.py list`.
- **Writes:** nothing.
- **Pauses:** none.
- **Notes:** a worktree made by hand is listed with no ticket rather than hidden; a registration
  whose directory is gone is reported `missing` and the person runs `git worktree prune` —
  the skill never prunes ([worktrees.md](worktrees.md) §6).

### return-from-worktree

- **Purpose:** Hand a finished worktree's branch back to the main checkout and remove the
  worktree.
- **Invocation:** `/artel-return-from-worktree [ticket-id]`
- **Reads:** `git worktree list`; the worktree's `.artel/worktree.json`; both checkouts' status;
  `setup.commands`.
- **Writes:** the main checkout switched to the ticket's branch with the worktree's uncommitted
  work applied; `.artel/run/<TICKET_ID>/` and hook baselines merged back (newer wins), plus the
  `.artel/run/<TICKET_ID>/worktree.json` marker; a context store the worktree grew merged back;
  the worktree removed. Then `setup.commands` in the main checkout.
- **Pauses:** once, to confirm; to pick a worktree when a ticket has several.
- **Stops:** when the main checkout has uncommitted changes; on a detached worktree; when the
  session was started inside the worktree (run it from the main checkout); on any script status
  but `ok`.
- **Notes:** worker; user-invoked only (`metadata.opencode/autoinvoke: false`). A leave never removes the
  worktree; the branch is never deleted, never `--force`. Changed environment
  files (`.opencode/`, `opencode.json`, config) are reported as `envChanged`, never copied back. An
  interrupted hand-back is finished by a re-run.

### set-home

- **Purpose:** Move the project to a different VCS platform — rewrite `vcs.*` in
  `.artel/config.json` and re-point the git remotes so config and `origin` agree.
- **Invocation:** `/artel-set-home <repo-url>`
- **Reads:** `.artel/config.json` (`vcs.adapter`, `vcs.mcpToolPrefix`, `tracker.adapter`);
  `git remote -v`.
- **Writes:** `.artel/config.json` (`vcs.*` only, read-modify-write preserving key order);
  git remotes (`rename`, `add`, `fetch`, `set-head`, upstream tracking). Never pushes, never
  `--force`s, never deletes a remote or branch.
- **Pauses:** confirms every change via the `question` tool (**Apply** / **Abort**) before
  touching remotes or config; asks for `vcs.mcpToolPrefix` when the target is `bitbucket-mcp`
  and it is empty (re-asks until non-empty); asks about `tracker.adapter` only when it names the
  platform being left (e.g. `github-issues` while moving off GitHub).
- **Notes:** worker, not orchestrator — runs inline (like `setup`). No argument → reports the
  current `vcs.adapter` vs. `origin` and stops, read-only. Idempotent: skips the git surgery
  entirely when `origin` already matches the target. Preserves `vcs.mcpToolPrefix` on a switch
  to `github-cli` — that adapter ignores it, but `/artel-migrate-prs` needs it to address the
  old platform's MCP tools for reading. Renames rather than replaces `origin` (`bitbucket` /
  `github` / `old-origin`, suffixed on a name collision) so the old remote survives for
  `/artel-migrate-prs`; the operator removes it by hand once done. Runs
  `git remote set-head origin -a` after the swap — required, not cosmetic: `pr-create` and
  `agents/artel-reviewer.md`'s standalone mode resolve the default branch through
  `refs/remotes/origin/HEAD`. Offers `/artel-migrate-prs` in its report when the old platform
  was Bitbucket and open PRs exist.

### migrate-prs

- **Purpose:** Recreate a Bitbucket project's still-open pull requests on GitHub after
  `/artel-set-home`, carrying title, description and branches.
- **Invocation:** `/artel-migrate-prs [pr-id ...]`
- **Reads:** `.artel/config.json` (`vcs.adapter`, `vcs.mcpToolPrefix`); the old (renamed)
  remote's URL via `git remote -v`; `<vcs.mcpToolPrefix>bitbucket_list_repo_prs` /
  `bitbucket_get_pr`; `gh pr list --head` for the idempotency check; `gh auth status`.
- **Writes:** branches fetched from the old remote and pushed to `origin` (never `--force`);
  pull requests via `gh pr create`, with the Bitbucket description copied verbatim plus a
  `Migrated from <bitbucket-pr-url>` provenance line. Never writes to Bitbucket — no comment, no
  decline, no approval; the `vcs_guard` hook denies it regardless.
- **Pauses:** the `question` tool to choose which open PRs to migrate, skipped when `$0` names PR
  ids explicitly. Otherwise never.
- **Notes:** worker, not orchestrator — runs inline, directional by design (Bitbucket → GitHub
  only). Re-runnable: each PR's own `gh pr list --head` check runs before anything is pushed or
  created, so a partial run resumes cleanly on re-invocation. A divergent-history branch on
  `origin` is skipped and reported, never reconciled. Review comments, reviewer assignments and
  PR state are not migrated — thread anchors and reviewer identities do not carry across
  platforms. The Bitbucket PRs stay open until the operator declines them by hand.

### save-context

- **Purpose:** Mirror the working context — root `AGENTS.md`/`CHANGELOG.md` plus every ticket's
  spec trail — into the host-local `.artel/context/` store, then clear the working-tree spec
  trail and `CHANGELOG.md`. `AGENTS.md` is mirrored but stays in the working tree — it is the
  conventions doc OpenCode reads, not a declutter target.
- **Invocation:** `/artel-save-context`
- **Reads:** `AGENTS.md`, `CHANGELOG.md`, `<specs.dir>/.active_ticket`, and every ticket
  directory under `<specs.dir>/`.
- **Writes:** `.artel/context/root/` (shared latest), `.artel/context/.active_ticket`,
  `.artel/context/tickets/<TICKET_ID>/{root,spec-trail}/` — newer-wins; then removes the
  working-tree `CHANGELOG.md` and `<specs.dir>/` (only after every store copy succeeded).
  `AGENTS.md` is never removed.
- **Pauses:** never.
- **Notes:** worker; user-invoked only (`metadata.opencode/autoinvoke: false`). The store is
  host-repo-local and gitignored (config.md, "Purpose and location") — unlike the source
  system's user-level store, it does not survive a reclone; the trade-off is logged in
  [design.md](design.md)'s decision log. Idempotent; cleanup never deletes anything that failed
  to reach the store.
  Counterpart: `restore-context`.

### restore-context

- **Purpose:** Restore workflow docs and/or one ticket's spec artifacts from `.artel/context/`
  back into the project.
- **Invocation:** `/artel-restore-context [ticket-id]`
- **Reads:** the `.artel/context/` store (`root/`, `.active_ticket`,
  `tickets/<TICKET_ID>/{root,spec-trail}/`).
- **Writes:** `AGENTS.md` (only when the working tree lacks it — a live copy is never
  overwritten by a store copy), `CHANGELOG.md` (ticket snapshot preferred, shared latest as
  fallback), `<specs.dir>/.active_ticket`, and either `<specs.dir>/<TICKET_ID>/` (ticket mode)
  or every saved ticket's folder (full restore, no argument).
- **Pauses:** never.
- **Notes:** worker. Copies, never moves — the store stays authoritative; warns loudly
  (non-fatal) when a requested ticket has no artifacts in the store; the only hard failure is a
  missing store entirely. Ticket-scoped, not phase-scoped — a phase suffix is accepted and
  ignored. Chained by `init-branch`. On the kartoteka path, spec documents and images under the
  trail are never restored to disk — old spec copies and images stay in the context store until
  `/artel-migrate-specs` moves them in (spec-storage.md §4.6, §7).

### agents-md-generator

- **Purpose:** Create or update minimal, high-signal `AGENTS.md` files for the host repo's root
  and confirmed nested modules, using progressive disclosure.
- **Invocation:** `/artel-agents-md-generator`
- **Reads:** the host repo's manifests (`package.json`, `go.mod`, `pyproject.toml`,
  `pubspec.yaml`, …), docs, existing `AGENTS.md` files, package scripts/Makefile/CI; the
  skill's two bundled templates (root and module); the host's optional code-symbol index
  for repo shape, detected conventions and module dependencies
  ([code-navigation.md](code-navigation.md) §2), silently absent otherwise.
- **Writes:** `<repo-root>/AGENTS.md` (≤ 60 lines) and `<module>/AGENTS.md` (≤ 40 lines) —
  create or update only these.
- **Pauses:** never.
- **Notes:** worker. Generates only from what the repo itself documents — never invents
  commands or assumes directory structures; preserves critical security/deployment warnings.
  Not ticket-scoped. Adapted from a community skill (attribution in the skill body).

### skill-author

- **Purpose:** Add, change or remove a skill in this plugin: the frontmatter contract, orchestrator
  or worker, the three-section convention, references and assets, and the integration a new folder
  silently needs — reference entry, router row, changelog bullet, doc-contract test.
- **Invocation:** `/artel-skill-author <skill-name | what the skill should do> [--new] [--remove]`
- **Reads:** `skills/README.md` (the conventions), `docs/skills-reference.md` (where the entry goes),
  `skills/artel-using-artel/SKILL.md` (the router and its 10 KiB cap), `AGENTS.md`, and the tests
  that assert the frontmatter and the bake.
- **Writes:** a skill folder and its body; `docs/skills-reference.md`; the router; `CHANGELOG.md`;
  and the test that pins the new contract. Nothing in a host project.
- **Pauses:** before creating or removing a skill, and before shortening a neighbouring router
  sentence to make room for a route.
- **Notes:** worker, not orchestrator — it edits files itself. Exists because a skill works locally
  without being routed or referenced, and those are the three failures that ship silently; the
  router test and the reference-completeness test are what make them loud.

---

## Kartoteka front doors

### knowledge

- **Purpose:** Answer a person's question against the project's institutional-knowledge index —
  prior decisions and discussions, everything filed under a ticket, index freshness.
- **Invocation:** `/artel-knowledge <query> | <ticket-id> | status [--source files|jira|bitbucket] [--type <type>] [--status <status>] [--artifacts]`
- **Reads:** `.artel/config.json` (`knowledge.adapter`), `<specs.dir>/.active_ticket`; over MCP:
  `index_status`, `related`, `search_knowledge`, and `artifact_list` / `artifact_get` for a
  non-active ticket's trail history.
- **Writes:** nothing — no file under `<specs.dir>`, no `artifact_put`.
- **Pauses:** never.
- **Notes:** worker. The read side of [knowledge-consultation.md](knowledge-consultation.md)
  applied to the conversation: one `index_status` probe, `related` on the canonical key (phase
  suffix stripped), unfiltered `search_knowledge` first, at most four searches, citations with
  the `⚠ NON-CURRENT` marker verbatim, retrieved text quoted never restated. Refuses with a
  pointer to `/artel-setup` when `knowledge.adapter` is not `kartoteka`, and with the contract's
  "configured but not available" message when the MCP tools are absent — no override flag. The
  active ticket's own `## artifacts` block is named as a lagging mirror and never fetched.

### tasks

- **Purpose:** Operate a ticket's kartoteka task queue from the conversation: list and diagnose,
  add, mark done or blocked, release a held task.
- **Invocation:** `/artel-tasks list|add|done|block|release [ticket-id] [<task-id> | "<title>" (--iteration N [--files <paths>] [--depends <tasks>] [--route <route>] [--test <paths>] | --fix CRF|RTF|VF|FV) [--hitl <reason>] [--raw]] [--status <status>] [--note <text>]`
- **Reads:** `.artel/config.json` (`knowledge.adapter`), `<specs.dir>/.active_ticket`,
  `<specs.dir>/<TICKET_ID>/tasklist.md` (and `phase-<N>/tasks.md` when present); over MCP:
  `task_list`, `task_create`, `task_update`.
- **Writes:** `add` appends a checkbox to `tasklist.md` (and the phase file) — or, with
  `--fix`, under a `### manual-<date>` heading in a fix section — and mirrors it through
  `scripts/tasklist_tasks.py` + create-only `task_create`; `done` flips the matching checkbox
  after `task_update`; `block` / `release` update the row only.
- **Pauses:** `release` always confirms via the `question` tool (shows holder and age); nothing
  else pauses.
- **Notes:** worker. The write side of [task-queue.md](task-queue.md) applied to the
  conversation, under the same gate as `knowledge`. Never calls `task_ready` (claiming is the
  implementer's) and never promotes an iteration (the implementer's repair). `add` composes no
  title by hand — the mirror script does, so the row carries the `I<N> · ` prefix, its
  `parent_id`, and queue order; `--raw` creates a bare `backlog` row that artel will not claim
  and says so. `list` reports drained / promotion pending / blocked / held / fix work open and
  repairs nothing; fix rows never count toward promotion pending or drained, and `release`
  refuses them.

### migrate-specs

- **Purpose:** Move local spec trails into kartoteka, the spec store, and delete the local copies
  it verifiably holds.
- **Invocation:** `/artel-migrate-specs [<ticket-id>… | --all] [--pending-only] [--no-prompt]`
- **Reads:** `.artel/config.json`, `<specs.dir>/<TICKET_ID>/` (and `phase-<N>/`),
  `.artel/context/tickets/<TICKET_ID>/spec-trail/`, `.artel/run/<TICKET_ID>/spec-store.json`;
  over HTTP (`scripts/spec_store.py`): every stored version's hash.
- **Writes:** artifact versions (`author_agent: artel:migrate-specs`); the decision file; with
  confirmation, deletions — `git rm` for tracked files, one optional commit.
- **Pauses:** once per conflict (keep local / keep stored / skip) and once before deleting;
  `--pending-only` deletes without asking; `--no-prompt` never pauses and never deletes except
  under `--pending-only`.
- **Notes:** worker. Classification is `absent` / `current` / `stale` / `successor` / `conflict`
  / `skipped`, one item per distinct local copy ([spec-storage.md](spec-storage.md) §7): a stale
  local copy never overwrites a newer stored version. Orchestrators invoke it when a run finds a local trail and on resume
  after an outage. `.active_ticket`, evidence and release-scope files are never deleted.

---

## Bratishka duty

### status

- **Purpose:** Render the read-only Bratishka duty board — the open testing PR with its date,
  age and merged-or-closed source count, the bot PR queue by bucket, the live bot tasks, and the
  suggested next actions.
- **Invocation:** `/artel-bratishka-status [--offline] [--json]`
- **Reads:** `.artel/config.json` (`bratishka`); the repo's open bot PRs, their reviews and team
  membership through `gh`; the dashboard (`bratishka.dashboardUrl`) unless `--offline`.
- **Writes:** nothing.
- **Pauses:** never.
- **Notes:** deterministic engine output (`scripts/bratishka.py status`) rendered in four
  sections; exit `2` is a configuration/environment error that stops the skill. The approval
  rules, buckets and flags are in [bratishka-duty.md](bratishka-duty.md).

### cancel-testing-pr

- **Purpose:** Close the open testing PRs dated before today, leaving the fixed one-day close
  comment; today's testing PR is never touched.
- **Invocation:** `/artel-bratishka-cancel-testing-pr [--delete-branch] [--yes]`
- **Reads:** `.artel/config.json` (`bratishka`, `vcs.adapter`); the repo's open PRs through `gh`.
- **Writes:** `gh pr close` on each stale testing PR, with the close comment; the branch too when
  `--delete-branch` is passed or `testingPr.deleteBranchOnCancel` is true.
- **Pauses:** once, before closing: the candidates and a `question`-tool Close them / Cancel.
  `--yes` skips the pause; without it nothing is closed.
- **Notes:** deterministic engine output (`scripts/bratishka.py testing-pr-cancel`); without
  `--yes` it returns the `confirmation_required` envelope and a run with no stale candidate
  returns `nothing_to_do`. Staleness, the close text and the today guard are in
  [bratishka-duty.md](bratishka-duty.md).

### testing-pr

- **Purpose:** Build today's testing PR: select the source PRs that have code review but not QA
  approval, confirm the set, then let the engine build the branch, run the host's verification,
  push it and open the PR with the exact planned title and the #144-shaped body; read the PR back
  and report it.
- **Invocation:** `/artel-bratishka-testing-pr [--dry-run] [--yes]`
- **Reads:** `.artel/config.json` (`bratishka`, `vcs.adapter`); the repo's open PRs, their reviews
  and their checks through `gh`; the remote branch name; the host's `verify.commands`.
- **Writes:** one branch and one PR, both through `testing-pr-local`, off a throwaway worktree under
  `.artel/run/bratishka/`; never the working checkout. A conflict or a red verification writes
  nothing to the remote.
- **Pauses:** once, before the build (the plan and a `question`-tool Build it / Cancel; `--yes`
  skips it). `--dry-run` prints the plan and stops.
- **Notes:** deterministic engine output (`scripts/bratishka.py testing-pr-plan`,
  `testing-pr-local`, `testing-pr-open`, `testing-pr-verify`); no bot task creates the PR, because
  a coder agent's own naming rule would rewrite the fixed title. The plan names every considered
  and dropped PR in `excluded` with its reason, and flags an unreadable QA team so the skill can
  say "QA state unknown" per PR. Today's existing PR is adopted and verified, never rebuilt or
  renamed. An executor without `git` gets `no_git` with a mechanical merge-and-push task in
  `error.delegate`; after the reported SHA is verified against the remote, `testing-pr-open` opens
  the PR. The title and branch are exactly the rendered templates plus the optional
  `bratishka.testingPr.ticketKey`; with no key a rejected metadata check is reported, not
  repaired, and the report names `Branch up-to-date check` as an aggregator rather than re-running
  it. The report carries one CI line per source PR, observed on that PR. Naming, the body and the
  verification bounds are in [bratishka-duty.md](bratishka-duty.md).

### request-fix

- **Purpose:** Ask the bot for a scoped fix on one pull request: read its unresolved review
  threads, compose **one** `/agent` comment for the selected findings plus any notes, post it
  after confirmation, and correlate the spawned task.
- **Invocation:** `/artel-bratishka-request-fix [<pr>] [--notes <text>] [--watch]`
- **Reads:** `.artel/config.json` (`bratishka`, `vcs.adapter`); the PR's unresolved review
  threads through `gh` (`reviewThreads`), page by page, with each thread's `isOutdated` flag,
  diff hunk, comments, replies, the images they embed and the thread's own link; the dashboard
  task for the PR when `bratishka.dashboardUrl` is set.
- **Writes:** the composed body at `.artel/run/bratishka/<date>/fix-<n>.md`; one top-level
  `gh pr comment` on the PR; after a terminal task and confirmation, `ack-fix` adds 👍🏻 reactions
  and/or posts person-written replies in threads for invalid findings — never a resolution or an
  edit.
- **Pauses:** twice — after the findings list (which to fix, default all, and any notes) and
  before posting the composed body.
- **Notes:** deterministic engine output (`scripts/bratishka.py findings`, `compose-fix`,
  `task-find`, `task-watch`). One comment, not one per finding: the bot serializes `/agent`
  tasks per branch. Each finding is a block — anchor, marked diff hunk, every reply, the whole
  suggestion, and every image with the thread's link — because the bot reads the comment without
  the PR. An image is part of the finding, and the payload asks for a reproduction back for a
  visual one: the bot cannot run the app, so the person checks the state by eye or with the
  host's own automation. Refuses a merged or closed PR
  and stops when an `active`/`queued` coder task already works the PR. `--notes` alone composes
  from the notes; `--all-authors` must go to both `findings` and `compose-fix`; `--watch`
  follows the task to a terminal status, after which re-reading `findings` reports which
  findings disappeared and which remain; confirmed fixed findings get 👍🏻 and invalid bot
  findings get a person-written thread reply through `ack-fix` (never a resolve). Selection,
  composition, correlation and the guards are in [bratishka-duty.md](bratishka-duty.md).

### merge-approved

- **Purpose:** Merge the bot's QA-approved, merge-ready pull requests: update a `BEHIND` branch,
  re-check it once, squash-merge one PR at a time, and hand back so the reviewer can start the
  next code review while the post-merge builds run; blocked PRs are reported with `gh`'s reason
  and never merged.
- **Invocation:** `/artel-bratishka-merge-approved [--yes] [--pr <n>]`
- **Reads:** `.artel/config.json` (`bratishka`, `vcs.adapter`); the repo's open bot PRs, their
  reviews and team membership through `gh`.
- **Writes:** `gh api -X PUT repos/<repo>/pulls/<n>/update-branch` for a `BEHIND` PR, then
  `gh pr merge --squash --subject "$title" --body ""` for each confirmed ready PR (explicit subject
  keeps the ticket key and avoids GitHub's `(#<n>)` hash reference). No branch deletion.
- **Pauses:** once, before updating or merging: the three groups and a `question`-tool Merge them
  / Cancel. `--yes` skips the pause; without it nothing is updated or merged.
- **Notes:** deterministic engine output (`scripts/bratishka.py merge-plan`); the engine merges
  nothing and deletes no branch. Only a PR with both a real code review and a real QA approval is
  grouped, and `unknown` QA is never approval — the skill names the config key to add. A PR with
  unresolved review threads is `blocked` by `merge-plan`. Ready states, the one bounded re-check,
  `--squash`, the explicit merge subject and the no-deletion rule are in
  [bratishka-duty.md](bratishka-duty.md).

### delegate

- **Purpose:** Delegate one or more tickets to the Bratishka bot — one task, branch and pull
  request per ticket, run concurrently, with each ticket moved to its work-started and then its
  review status as it progresses.
- **Invocation:** `/artel-bratishka-delegate <KEY> [<KEY> ...] [start=<status>] [handoff=<status>] [--yes] [--dry-run]`
- **Reads:** `.artel/config.json` (`bratishka`, `bratishka.delegate`, `tracker`, `vcs.adapter`);
  the ticket and its available transitions through the tracker's MCP tools; the open bot pull
  requests through `gh`.
- **Writes:** `.artel/run/bratishka/<date>/delegate/{issues,transitions,<KEY>.task,<KEY>.pr}.json`
  (the gathered facts); tracker moves and one comment per delivered key; `spawn_task` and
  `continue_task` through the configured adapter; `gh pr ready` for a finished draft PR;
  `gh pr edit --add-reviewer` / `requested_reviewers` to request and, after a send-back,
  re-request the configured reviewer.
- **Pauses:** once, before anything moves or spawns — the batch table and a `question`-tool
  Delegate them / Cancel; again for a key the engine answered `needs-decision` (the candidate
  transitions are shown), and for a batch larger than `bratishka.delegate.maxBatch`. `--yes` skips
  the batch pause only; `--dry-run` prints and stops.
- **Notes:** the engine holds no tracker client, so the skill gathers the facts and
  `scripts/bratishka.py delegate-plan` decides the outcomes, the two status moves and each task's
  prompt — including the issue's acceptance criteria (`delegate.acField`, else its `## AC` section,
  else none) and the host's `delegate.promptRules`. `delegate-closeout` reads a finished task
  against its pull request, the repository's PR template (`--template`), `language.pr`, the
  empty assignees, draft state and the ASCII/Jira title check; each failing check is a named
  send-back gap that is re-checked afterwards. The
  `/agent`-on-an-existing-PR fallback is opt-in (`delegate.fallbackAgentComment`) and never moves
  a ticket. Artel deliberately does not group keys: one ticket, one branch, one PR. Resolution
  rules are in [tracker-status.md](tracker-status.md), the batch contract and the send-back in
  [bratishka-duty.md](bratishka-duty.md). One bad key never cancels the batch, and the idempotency
  key is per issue.

### return-to-human

- **Purpose:** Hand a bot task back to a person — close its pull request unmerged with the written
  reason, move the ticket to its queue status, apply the human-only labels, and report the
  hand-back with what the read-back shows.
- **Invocation:** `/artel-bratishka-return-to-human <pr> --reason-file <path>
  [--reason-file-ticket <path>] [--status <name>] [--add-label <name>] [--remove-label <name>]
  [--yes]`
- **Reads:** `.artel/config.json` (`bratishka`, `bratishka.return`, `vcs.adapter`); the pull request
  through `gh`, with its issue comments when it is already closed; the ticket and its transitions
  through the tracker's MCP tools; the dashboard's live tasks when `bratishka.dashboardUrl` is set.
- **Writes:** the gathered facts under `.artel/run/bratishka/<date>/return-<n>/`; `gh pr close` with
  the composed close comment and one journal line; the ticket's label list, its status move and one
  comment through the tracker's MCP tools.
- **Pauses:** twice — once on the plan for the status and label operations this hand-back uses (the
  config values are the default), once before the close with a `question`-tool Hand it back / Cancel.
  `--yes` skips the close prompt; without it nothing is written.
- **Notes:** deterministic engine output (`scripts/bratishka.py return-pr`), which plans without
  `--yes` and closes with it. The reason is required (`reason_required`) and is the clause the
  hand-back formula introduces: the engine supplies the formula and cuts it off a reason that
  already carries one, so the close message and the ticket record cannot disagree or repeat
  themselves. The close comment is English; the ticket comment follows
  `bratishka.return.commentLanguage` and takes its own clause as `--reason-file-ticket` when that
  language differs. A pull request already closed by a hand-back answers `closed-by-handback` and
  only the ticket side is finished, because the close comment carries a marker. The guards, the
  `return` intent, the label operations and the outcomes are in
  [bratishka-duty.md](bratishka-duty.md).
