---
name: artel-generate-tasklist
description: "Generate an iterative, testable work plan (<specs.dir>/<TICKET_ID>/tasklist.md) directly from the idea file — with the vision, a spike answer or a diagnosis when the ticket has one"
argument-hint: "[ticket-id] [idea-file] [vision-file] [--local] [--followup]"
---

## Overview

Produces `<specs.dir>/<TICKET_ID>/tasklist.md` with the Progress Report table at the top,
`Iteration N` sections underneath holding task blocks in the task grammar
(`${ARTEL_ROOT}/docs/task-grammar.md`), `**Test:**` footer per iteration. Reads the
ticket's idea file as input — and its vision, a spike answer, a diagnosis and the PRD's
requirement IDs, when they exist — checks the draft mechanically before anyone approves it,
applies KISS, and asks the user a short set of clarifying questions before finalizing.

This skill is the writer of `feature-development`'s lean head and bug head, and it runs à la
carte as well. It skips the PRD + plan stages of the full head and the `artel-tasklist` skill that
belongs to them: use `tasklist` when the full PRD/plan chain has been produced. A vision is
optional. With one, the work list follows its design. Without one, it is grounded in the idea
and the code, and work that needs a design is raised to the full head instead of being
written (Phase 1).

`--local` flag: mirror nothing into the kartoteka task queue (Phase 4) — the tasklist alone
carries the work list for this run (`${ARTEL_ROOT}/docs/task-queue.md` §1).

`--followup` flag: append one iteration to an existing, finished work list instead of writing a
new one — the lean head's follow-up path (`${ARTEL_ROOT}/docs/autonomous-run.md` §9). The
existing tasklist stays a byte-preserved prefix of the result: one Progress Report row and one
`## Iteration <N+1>:` block are added and nothing else changes
(`${ARTEL_ROOT}/docs/task-grammar.md` §9), proved by a mechanical append check on the draft and
on the written file. A work list in the pre-0.27.0 format is refused rather than half-written.

## Ticket Resolution

Parse `$0` into `TICKET_ID`, `TICKET_NUM`, `PHASE_NUM` per
`${ARTEL_ROOT}/docs/orchestrator-common.md` §2 and `${ARTEL_ROOT}/docs/ticket-parsing.md` §§1–2.

Tasklist is **ticket-level**. If `PHASE_NUM` is non-null, ignore it and print the one-line notice
`Note: phase argument ignored — tasklist is ticket-level; iterations are the phases.`

If `$0` is empty, read the first non-empty line of `<specs.dir>/.active_ticket`. If no
identifier is available, error with "Error: No ticket specified. Provide a ticket ID as a
parameter or set it in <specs.dir>/.active_ticket" and terminate.

### Idea and vision files (second and third arguments)

`$1` and `$2` are optional overrides for the idea and vision file paths.

- If `$1` is absent or empty, default to `<specs.dir>/<TICKET_ID>/idea.md`.
- If `$2` is absent or empty, default to `<specs.dir>/<TICKET_ID>/vision.md`.
- Strip a leading `@` if present.
- Resolve paths relative to the repo root.
- If the resolved idea file does not exist, error with `Error: idea file not found at {path}` and
  terminate.
- The vision file is optional. When the default vision path does not exist, pass `none` on the
  prompt's **Vision file** line: the agent then grounds the work list in the idea and the
  codebase. An explicit `$2` that does not exist is still an error — `Error: vision file not
  found at {path}` — and terminates.

### File paths this skill uses

All ticket artifacts live under `<specs.dir>/<TICKET_ID>/`. The directory carries the ticket;
filenames do not repeat `<TICKET_ID>` or `<TICKET_NUM>`.

- Idea (read): `{resolved idea path, default <specs.dir>/<TICKET_ID>/idea.md}`
- Vision (read, when it exists): `{resolved vision path, default <specs.dir>/<TICKET_ID>/vision.md}`
- Spike answer (read, when it exists): `<specs.dir>/<TICKET_ID>/spike.md`
- Diagnosis (read, when it exists): `<specs.dir>/<TICKET_ID>/diagnosis.md` — with its status
- Tasklist (write): `<specs.dir>/<TICKET_ID>/tasklist.md`
- PRD (read, when it exists): `<specs.dir>/<TICKET_ID>/prd.md` — its `## Requirements` IDs only
- Draft (written by the agent; run state, a file on both spec-store paths):
  `.artel/run/<TICKET_ID>/tasklist-draft.md`

Ensure `<specs.dir>/<TICKET_ID>/` exists before writing.

### Existing-file handling

**Follow-up invocation** (`--followup`, from the lean head): do not skip and do not ask
Overwrite/Abort. Snapshot the existing tasklist to
`.artel/run/<TICKET_ID>/tasklist-base.md` — files path `cp`, kartoteka path
`spec_store.py get <specs.dir>/<TICKET_ID>/tasklist.md` — then prove it is a task-format list:

    python3 ${ARTEL_ROOT}/scripts/tasklist_tasks.py append-check --base <the snapshot>

Exit `0` → continue. Exit `2` with `append_old_format` → print `error.message` unchanged and
stop: that list predates the task grammar and a follow-up cannot be appended to it. Any other
refusal is this skill's own invocation being wrong, not the person's — report it and stop.
Every draft and the final file is then checked with
`append-check --base <the snapshot> --tasklist <the file>`.

**Pipeline invocation** (from `feature-development`'s lean head or bug head): if `tasklist.md`
exists (kartoteka path:
`spec_store.py exists <specs.dir>/<TICKET_ID>/tasklist.md` exits 3), skip — report
`Tasklist exists — skipped` and terminate (`${ARTEL_ROOT}/docs/autonomous-run.md` §9).
The Phase 2 one-at-a-time questions and `Tasklist` approval below are that head's mini-interview
and its single work-list confirmation.

**Manual invocation:** if `tasklist.md` exists (kartoteka path:
`spec_store.py exists <specs.dir>/<TICKET_ID>/tasklist.md` exits 3), a `question` tool call with two
options — **Overwrite** (regenerate from scratch; progress marks are lost) / **Abort**. No
"refine in place" — a tasklist partway through implementation is better merged by hand.

## Execute

Four-phase model, matching `analysis` and `planner`:

1. **Phase 1:** `artel-tasklist-writer` agent drafts the tasklist into
   `.artel/run/<TICKET_ID>/tasklist-draft.md` and returns clarifying questions; **Phase 1b**
   checks the draft and sends its findings back to the same agent, for at most
   `MAX_PLAN_REVIEW_ROUNDS` fix rounds.
2. **Phase 2:** Orchestrator asks the user each clarifying question one at a time via the
   `question` tool (if any), then the `Tasklist` approval question, with the findings the
   rounds left open.
3. **Phase 3:** Orchestrator re-dispatches the agent via the `subagent` tool to finalize and write the file,
   then checks it once more.

### Phase 1: Draft Tasklist and Extract Questions

**Spec store.** Before dispatching, read the ticket's storage decision:
`python3 ${ARTEL_ROOT}/scripts/spec_store.py decision <TICKET_ID>`. `fresh: true` → use
its `store` and `reason`. Anything else → resolve per `${ARTEL_ROOT}/docs/spec-storage.md`
§2.1, which may ask the user — except while `.artel/run/<TICKET_ID>/run-state.json` has
`run_active: true`: then return `STORE_UNAVAILABLE: <record>` to your caller and stop. Every
dispatch prompt in this skill carries the result verbatim, as `**Spec store:** kartoteka` or
`**Spec store:** files (<reason>)`. An agent's `STORE_UNAVAILABLE` return goes back to your caller
unchanged. This skill's own reads, existence checks and writes of spec documents follow §4.1 and
§4.2 — an existence check is `spec_store.py exists <path>` (exit 0 present, 3 absent).

**PRD.** `<specs.dir>/<TICKET_ID>/prd.md` exists (kartoteka path:
`spec_store.py exists <specs.dir>/<TICKET_ID>/prd.md` exits 0) → pass its path on the prompt's
**PRD** line; otherwise pass `none`. The agent reads it for its requirement IDs only, and Phase
1b reads the same IDs.

**Vision, spike answer, diagnosis.** Each goes on its prompt line as a path when it exists and
as `none` when it does not (the same existence check). For a diagnosis, read its status without
the document entering this context —
`doc=$(python3 ${ARTEL_ROOT}/scripts/spec_store.py get <specs.dir>/<TICKET_ID>/diagnosis.md) && printf '%s\n' "$doc" | python3 ${ARTEL_ROOT}/scripts/spec_store.py status`
(files path: `python3 ${ARTEL_ROOT}/scripts/spec_store.py status < <specs.dir>/<TICKET_ID>/diagnosis.md`)
— and put it on the line in brackets. A `DIAGNOSED_STRUCTURAL` diagnosis is never passed: print
`This diagnosis is structural. Next: /artel-feature-development <TICKET_ID> --head=full` and
terminate.

Resolve the dispatch's model per the dispatch procedure in `${ARTEL_ROOT}/docs/agents.md` `## Models` (site `planner.tasklist`).

Use the `subagent` tool with:

- the `artel-tasklist-writer` agent
- `description`: `"Draft tasklist for <TICKET_ID>"`
- `prompt`:

```
You are drafting the iterative work plan for ticket <TICKET_ID>.

## Context

- **Ticket ID:** <TICKET_ID>
- **Ticket Number:** <TICKET_NUM>
- **Idea file (input):** <resolved idea path>
- **Vision file (input):** <resolved vision path>, or none
- **Spike (input):** <specs.dir>/<TICKET_ID>/spike.md, or none
- **Diagnosis (input):** <specs.dir>/<TICKET_ID>/diagnosis.md (<status>), or none
- **PRD (input, requirement IDs only):** <specs.dir>/<TICKET_ID>/prd.md, or none
- **Tasklist file (output):** <specs.dir>/<TICKET_ID>/tasklist.md

## Instructions

Read the idea file, the vision file when one is given, the spike answer or the diagnosis when
one is given, and the PRD's `## Requirements` section when a PRD is given. Draft an iterative,
testable work plan that honors every KISS rule in your agent definition. Use the Progress
Report table + numbered Iterations + task blocks in the task grammar + `**Test:**` footer
format from your agent definition.

If the raise rule of your agent definition applies, return the single line
`RAISE: <reason>; <reason>` instead — no draft, no questions — and stop.

Otherwise return THREE things and stop:
1. A short summary of the draft (iteration count and one-line titles).
2. ONE clarifying question — the single most load-bearing one, with why it matters, a proposed
   default when one exists, and a diagram or image in its question text (your agent definition,
   Step 1) — or the literal string `NO_QUESTIONS`.
3. A short "KISS trade-offs" note if you deliberately omitted anything; skip the line otherwise.

Write the draft to .artel/run/<TICKET_ID>/tasklist-draft.md — never to the tasklist path yet —
and stop.
```

**Follow-up mode.** Add this section to the prompt, after the Context block and before
`## Instructions`:

```
## Follow-up mode

The work list at <the snapshot> is finished and must not be rewritten. Your draft is that
document byte for byte, plus exactly two additions:

- one Progress Report row `| <N+1> | <iteration title> | ⬜ Pending |  |`, after the table's
  last row (the existing rows end at iteration <N>);
- one `## Iteration <N+1>: <title>` section with contiguous `### Task <N+1>.<n>:` blocks, their
  fields, their steps and its `**Test:**` footer, placed after the last iteration and before the
  first fix section (`## Code Review Fixes`, `## Runtime Fixes`, `## Verify Fixes`,
  `## Final Verification`), or at the end of a list that has none.

Nothing above those additions changes — no renumbering, no retitling, no reordering. The work is
the person's follow-up request: <the request>.
```

**The append check runs on the draft.** Before Phase 1b's grammar check:

    python3 ${ARTEL_ROOT}/scripts/tasklist_tasks.py append-check --base <the snapshot> --tasklist .artel/run/<TICKET_ID>/tasklist-draft.md

Exit `0` → continue. Exit `2` → the draft rewrote or misplaced something: send `error.message`
back to the writer as a Phase 1b finding — "the draft must append, not rewrite" — and count the
round. Never hand-edit the draft yourself.

**Fresh dispatch, not a resume** — Phase 1b and Phase 3 re-dispatch the same
`artel-tasklist-writer` agent; it re-reads its context files.

**A raise ends the skill.** When the agent's return is a `RAISE:` line, print that line
unchanged, then `Next: /artel-feature-development <TICKET_ID> --head=full`, and stop before
Phase 1b: nothing is checked, asked or written. `feature-development` reads the line and moves
the ticket to its full head; run by hand, the second line says what to do.

### Phase 1b: Check the draft

The mechanical plan review (`${ARTEL_ROOT}/docs/task-grammar.md` §6), run on the draft
before the approval round sees it.

1. **Requirements.** No PRD (the **PRD.** check in Phase 1) → `<requirements>` is `absent`.
   Otherwise read its active IDs. Files path first, kartoteka path (`docs/spec-storage.md`
   §4.2) second:

       python3 ${ARTEL_ROOT}/scripts/tasklist_tasks.py requirements --prd <specs.dir>/<TICKET_ID>/prd.md
       set -o pipefail; python3 ${ARTEL_ROOT}/scripts/spec_store.py get <specs.dir>/<TICKET_ID>/prd.md | python3 ${ARTEL_ROOT}/scripts/tasklist_tasks.py requirements --prd -

   Turn `data` into `<requirements>`: `present: false` → `absent`; `present: true` with an empty
   `ids` → `none`; otherwise the `ids` joined by `,`.
2. **Check.** The draft is a file on both paths — run state, never the spec trail:

       python3 ${ARTEL_ROOT}/scripts/tasklist_tasks.py --tasklist .artel/run/<TICKET_ID>/tasklist-draft.md --ticket-key <TICKET_ID> --check --requirements <requirements>

   No Critical or Important finding (exit `0`) → go to Phase 2.
   Exit `2` from either command → print `error.kind` and `error.message` and go to Phase 2: the
   approval round still runs, and the Completion says the check did not run.
3. **Fix round.** A Critical or Important finding (exit `1`), and fewer than
   `MAX_PLAN_REVIEW_ROUNDS = 2` fix rounds so far → dispatch a fresh `subagent` to the `artel-tasklist-writer` agent (model per the dispatch procedure, `${ARTEL_ROOT}/docs/agents.md` `## Models`, site `planner.tasklist`) with those findings
   verbatim — `severity`, `task`, `line`, `rule`, `message` — with "Fix these in the draft,
   leave the rest as it is, and return the same three things." Then run step 2 again. Minor
   findings never start a round.
4. Whatever is still open after the rounds, Minor included, goes into Phase 2.

### Phase 2: Ask User Questions

**One question at a time.** After the agent returns the draft summary and its first question:

- **If the agent returned `NO_QUESTIONS`:** skip straight to the `Tasklist` approval question
  below.
- **If the agent returned a question:** ask it via the `question` tool — one question entry per
  call, proposed defaults as the first "(Recommended)" option. The question's diagram travels in
  the question text unchanged — the `question` tool has no `preview` field: an option's sketch
  goes beneath that option's label, a question-level diagram sits at the top of the question
  text, a `mermaid` fence stays a `mermaid` fence, a monospace wireframe stays a plain block, and
  an image the agent named stays beside the diagram. On each answer, dispatch a fresh `subagent`
  to the `artel-tasklist-writer` agent (model per the dispatch procedure, `${ARTEL_ROOT}/docs/agents.md` `## Models`, site `planner.tasklist`) with the question, the answer and the answers so far: `Read the draft at .artel/run/<TICKET_ID>/tasklist-draft.md. You asked: [question]. User's answer: [answer]. Previous answers: [answers so far]. Resolve this question against the answer, re-evaluate the remaining clarifying questions, and return the next single question (same format), or NO_QUESTIONS when none remains.` Repeat for each returned question until `NO_QUESTIONS` — every answer is read before the next question is prepared, so a question an earlier answer settled or made moot is never asked.

Then the approval question — one `question` tool call with header `Tasklist`: **Approve** /
**Request changes** / **Abort**.

Findings Phase 1b left open go into the `Tasklist` question's text, Critical and Important
first, each as `<task> <severity> <rule>: <message>` — the person approves knowing them.

On a task-grammar draft the `Tasklist` question also lists every task's effective route with
its reasons, one line each — `2.3 full — declared: payment path; floor: sensitive path
(payments): src/checkout/pay.py` — read from a parser run over the draft that creates nothing:
`python3 ${ARTEL_ROOT}/scripts/tasklist_tasks.py --tasklist .artel/run/<TICKET_ID>/tasklist-draft.md --ticket-key <TICKET_ID>`
(each child's `route_effective` and `route_reasons`; every task `full` when `review.perTask` is
`true` — `${ARTEL_ROOT}/docs/autonomous-run.md` §16). A draft the parser rejects
shows its findings and no routes. The person may change any route, down as well as up — a
**Request changes** answer such as `route 2.3: light` — and Phase 3 carries it to the writer,
which records it as `Route: <light|full> — set at approval`.

Collect the answers — every clarifying answer, then the approval answer — into a single string:

- **Abort** → terminate without writing.
- **Approve** with no changes and no clarifying answers → `answers = "NO_CHANGES"`.
- Otherwise → concatenate them.

### Phase 3: Resume to Finalize Tasklist

Dispatch a fresh `subagent` to the `artel-tasklist-writer` agent (model per the dispatch procedure, `${ARTEL_ROOT}/docs/agents.md` `## Models`, site `planner.tasklist`):

```
Ticket <TICKET_ID> — **Spec store:** <the decision>.

Read the draft at `.artel/run/<TICKET_ID>/tasklist-draft.md`.

User's answers:
[answers]

## Finalize the Tasklist

1. Incorporate the answers into the draft.
2. Write the whole tasklist in one pass to <specs.dir>/<TICKET_ID>/tasklist.md.
3. Return the single confirmation line.
```

**In follow-up mode** the draft is the appended document, so step 2 writes it whole — the
snapshot is what proves it still appends, not a partial write.

When the agent confirms, run the append check once more against the snapshot when this is a
follow-up (`append-check --base <the snapshot> --tasklist <specs.dir>/<TICKET_ID>/tasklist.md`),
then Phase 1b's check once more on the written tasklist — the answers
folded in can break what the draft check passed (a dropped task renumbers the rest). Files path
first, kartoteka path (`docs/spec-storage.md` §4.2) second:

    python3 ${ARTEL_ROOT}/scripts/tasklist_tasks.py --tasklist <specs.dir>/<TICKET_ID>/tasklist.md --ticket-key <TICKET_ID> --check --requirements <requirements>
    set -o pipefail; python3 ${ARTEL_ROOT}/scripts/spec_store.py get <specs.dir>/<TICKET_ID>/tasklist.md | python3 ${ARTEL_ROOT}/scripts/tasklist_tasks.py --tasklist - --ticket-key <TICKET_ID> --check --requirements <requirements>

A Critical or Important finding gets one fix `subagent` dispatch to the same agent (model per
the dispatch procedure, `${ARTEL_ROOT}/docs/agents.md` `## Models`, site `planner.tasklist`) — the findings,
each with its line, and "fix only these in <specs.dir>/<TICKET_ID>/tasklist.md; keep the task
grammar and the person's answers" — and the check runs once more. When it still has a Critical
or Important finding, stop and ask the person, even in `yolo` (a tasklist that fails its own
check is a guardrail, not a pause preference): **Fix it by hand** (edit the tasklist, then run
this skill again) / **Proceed anyway** (the findings go into the Completion report) / **Abort**.
Minor findings go into the Completion report.

### Phase 4: Mirror the tasklist into the task queue

Per `${ARTEL_ROOT}/docs/task-queue.md` §1, decide whether the queue path
applies — its first row is the flag: a run invoked with `--local` mirrors nothing. On the
fallback path, skip this phase silently and continue.

On the queue path, run. Files path first, kartoteka path (`docs/spec-storage.md` §4.2)
second:

    python3 ${ARTEL_ROOT}/scripts/tasklist_tasks.py --tasklist <specs.dir>/<TICKET_ID>/tasklist.md --ticket-key <TICKET_ID>
    set -o pipefail; python3 ${ARTEL_ROOT}/scripts/spec_store.py get <specs.dir>/<TICKET_ID>/tasklist.md | python3 ${ARTEL_ROOT}/scripts/tasklist_tasks.py --tasklist - --ticket-key <TICKET_ID>

Exit `0` → follow `docs/task-queue.md` §2 steps 2–4: `task_create` each iteration
row, then each of its children with `parent_id` set to the iteration's
`task_id`, in the order emitted; then each `data.sections` entry the same way —
usually none at generation time, since no writer emits `## Final Verification` any
more; a tasklist written before 0.18.0 still mirrors its section. Surface every
`data.warnings` line.

Exit `2` → print `error.kind` and `error.message`, mirror nothing, and continue.
A failed mirror never blocks the run: the file on disk is the fallback.

### Completion

When the agent returns its confirmation line, print it verbatim plus:

- `Plan check: clean`, or each Critical and Important finding Phase 3's check reported, or
  `Plan check: not run (<error.kind>)`.
- `Next: review the iterations and adjust order/scope before starting implementation. Use
  /artel-sync-phases <TICKET_ID> to extract phase files when ready.`

## Important Rules

- **Ticket-level only.** Ignore any phase passed in `$0`.
- **Never write the tasklist directly from this skill.** All file writes happen inside the agent
  (it owns `write`). The orchestrator only reads, asks, and messages.
- **One agent, one draft.** One `subagent` call in Phase 1, at most `MAX_PLAN_REVIEW_ROUNDS`
  fix-round `subagent` dispatches in Phase 1b, one `subagent` dispatch in Phase 3 and at most one post-write
  fix `subagent` dispatch in Phase 3 — all to the same agent. Do not spawn a second agent.
- **Never silently overwrite.** If the tasklist already exists, always confirm via
  the `question` tool before proceeding — except in follow-up mode, which appends one iteration
  and asks no overwrite question (its confirmation is the approval round).
- **KISS is the agent's job.** The orchestrator does not re-check KISS; if the user's answers
  would push the agent past its limits, the agent surfaces the conflict in the next round.
- **A `RAISE` is not a failure.** It is the writer saying the ticket needs the full head. Never
  answer it with a second dispatch or with a work list of your own.
