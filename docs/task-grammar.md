# Task grammar

How a tasklist states its work: one block per task, each with the fields the queue, the
orchestrator and the plan review read. Every writer of a tasklist (`task-planner`,
`tasklist-writer`, `/artel-tasks add`, the approval fold-back) writes this grammar, and every
reader cites this file rather than restating it. `scripts/tasklist_tasks.py` is the only
program that parses it (`scripts/task_grammar.py` holds the rules).

Written for sub-project 2a of the workflow redesign (0.23.0; design: the 2026-09-29
task-grammar spec). Before 0.23.0 a task was one checkbox; the old format is no longer read
(§4).

## 1. The task block

A task is a `### Task <iteration>.<n>: <title>` heading inside an `## Iteration N:` section
(`## Phase N:` is the same heading), followed by its fields and then its steps:

```markdown
## Iteration 2: Wire the success dialog

**Goal:** the dialog shows after a purchase

### Task 2.3: Show the purchase success dialog [HITL: copy needs product sign-off]
- **Files:** `lib/ramps/success_dialog.dart` (new), `lib/ramps/ramps_bloc.dart`
- **Depends on:** 2.1, 2.2
- **Route:** full — money-movement path
- **Test:** `test/ramps/success_dialog_test.dart`
- **Produces:** `SuccessDialog.show(context, amount)` — static method
- **Implements:** R1, R3
- **Concurrency:** exclusive — the dialog and the ramps bloc share the fixture database
- [ ] Add the dialog widget
- [ ] Show it on `PurchaseSucceeded`

**Test:** buy with the test card; the dialog shows the amount
```

- `<n>` starts at 1 and has no gaps inside the iteration, in document order.
- The optional `[HITL: <reason>]` tag sits on the heading and applies to the whole task
  (`docs/autonomous-run.md` §4). It is not part of the title.
- Fields come first, in any order, one bullet each; a value may wrap onto indented
  continuation lines. The steps follow: one or more unindented `- [ ]` checkboxes. An indented
  plain line under a step is that step's detail; an indented checkbox is not a step and is a
  grammar problem, so a task can never read done over an open box. A task is **done** when
  every step is ticked.
- A `[HITL: …]` tag belongs on the heading. On a step — where the old format put it — it is a
  grammar problem, because the route floor and the approval pause read only the heading.
- One task is one queue row and one implementer dispatch (`docs/task-queue.md`).

## 2. Field rules

The value after a dash (`—`, `–`, `--` or a spaced `-`) is a reason; the dash needs a space on
each side, so a hyphenated word is never split.

### 2.1 `Files:` (required)

The files the task changes, as backticked repo-relative paths, comma-separated. A file the
task creates carries ` (new)` after its path. The implementer lists in its report every file it
touched outside this list. `Files:` also drives the route floors (§7).

### 2.2 `Depends on:` (required)

`none`, or the numbers of the tasks this one waits for, comma-separated (`2.1, 2.2`; `Task 2.1`
reads the same). Only tasks of the same iteration: an earlier iteration is already done before
this one starts, and a later one can never be waited for. No task depends on itself, and the
dependencies have no cycle.

### 2.3 `Route:` (required)

`light`, or `full — <reason>` (`light` may carry a reason too). `light` is implement, the task
gate, done. `full` adds a task-mode review with one fix round. The planner declares it; the
floors of §7 can only raise it; the person can change it at the approval pause, and the change
is written back as `<light|full> — set at approval` (`docs/autonomous-run.md` §16).

### 2.4 `Test:` (required)

The test files the task must leave green, as backticked paths, or `none — <reason>` for work
with nothing to test (assets, configuration). A listed file exists already, or is `(new)` in
the `Files:` of a task of this or an earlier iteration. The task gate runs these files whether
or not the task touched them (`docs/gates.md` §1).

### 2.5 `Produces:` (optional)

What later tasks consume from this one: each symbol with its signature and kind. A dependent
task's brief carries the `Produces:` lines of the tasks it depends on.

### 2.6 `Implements:` (required when the PRD has requirements)

The requirement IDs the task delivers, comma-separated (`R1, R3`). Required on every task when
the PRD at the tasklist's phase-aware path has a `## Requirements` section; absent otherwise.
IDs belong to the PRD that defines them (ticket PRD or phase PRD), so `R2` of one phase never
means `R2` of another.

### 2.7 `Concurrency:` (optional)

`Concurrency: exclusive — <reason>` marks a task that must not run beside another worker: HITL
tasks, and work whose shared external effects cannot be shown to be worker-local
(`docs/opencode-parallel.md` §7). The field is metadata about admission, not a worker
permission. Its absence means automatic admission — a task that needs no statement carries no
field — and `exclusive` without a reason, or any other value, is a grammar problem
(`bad-concurrency` / `concurrency-reason`), never a silent admission. The mirror row carries
the metadata as `concurrency` and `exclusive_reason` (§7), and it changes neither `data.waves`
nor `data.ready_now`.

## 3. What stays and what goes

**Stays:** the document header (`docs/spec-storage.md` §3.2); the Progress Report table; each
iteration's `**Goal:**` and `**Test:**` lines; and the fix sections — `## Code Review Fixes`,
`## Verify Fixes`, and the legacy `## Runtime Fixes` (parsed, never written) — with their
`### <source>` headings, one checkbox per row, exactly as `docs/task-queue.md` §6 describes.
The fix sections are outside this grammar.

**Goes:** the `### \`path\`` file headings (their paths move into `Files:`), and the
`### After changes` checklist — codegen, localization and formatting are the implementer's
standing duties, and a box that runs a gate is a gate task, which no tasklist carries
(`docs/gates.md`).

## 4. Format detection

Per tasklist file: a `### Task N.M:` heading anywhere makes the file a task-format tasklist.
A file with none is not a work list: a fixes-only tasklist (`deep-review`'s, or a phase
extract) still mirrors its fix sections alone, and anything else is refused as
`tasklist_malformed` — an iteration heading with no task block, a `## Final Verification` with
no task blocks, or nothing to mirror at all. The old format was removed in 0.27.0; no writer of
it has remained since 0.25.0.

## 5. IDs stay out of the product

Requirement IDs (`R3`) and task numbers (`2.3`) are planning coordinates. They never appear in
code, tests, identifiers, comments or commit subjects. The reviewer reports one as a Minor
finding.

## 6. Validation and the plan check

### 6.1 Grammar problems

Every mirror run validates the grammar and reports every problem at once, each with its line
in the whole document, as `tasklist_malformed` (exit 2, `error.data.problems`). Nothing is
mirrored until the file is clean.

| Rule | Meaning |
|---|---|
| `missing-field` | a required field (`Files`, `Depends on`, `Route`, `Test`) is absent |
| `empty-field` | a field has no value |
| `duplicate-field` | a field appears twice in one task |
| `bad-files` | `Files:` names no backticked path |
| `bad-dependency` | a `Depends on:` token is not a task number |
| `unknown-dependency` | it names a task the iteration does not have |
| `cross-iteration-dependency` | it names a task of another iteration |
| `self-dependency` | the task depends on itself |
| `cycle` | the iteration's dependencies form a cycle |
| `bad-route` | `Route:` is neither `light` nor `full` |
| `route-reason` | `Route: full` without a reason |
| `bad-concurrency` | `Concurrency:` is neither absent nor `exclusive — <reason>` |
| `concurrency-reason` | `Concurrency: exclusive` without a reason |
| `test-reason` | `Test: none` without a reason |
| `bad-test` | `Test:` names no backticked path and is not `none — <reason>` |
| `bad-implements` | an `Implements:` token is not a requirement ID like `R1` |
| `numbering` | the task number is not the next one of its iteration |
| `no-steps` | the task has no `- [ ]` step |
| `bare-checkbox` | a checkbox of a task-format iteration sits outside any task, or is indented under a step |
| `no-tasks` | an iteration has no task |
| `hitl-on-step` | a `[HITL: …]` tag sits on a step instead of the task heading |

An unknown field, a field after the steps, or another `###` heading inside an iteration is a
warning (`data.warnings`), so the grammar can grow.

### 6.2 The plan check (`--check`)

The mechanical half of the plan review before the approval pause. It runs the grammar rules
above as Critical findings, plus the rules that need the repository and the PRD:

| Rule | Severity | Meaning |
|---|---|---|
| `uncovered-requirement` | Critical | an active PRD requirement has no task |
| `unknown-requirement` | Important | a task cites an ID the PRD does not define |
| `missing-implements` | Important | the PRD has requirements and some tasks cite them, but this one cites none |
| `missing-file` | Important | a `Files:` path does not exist, is not `(new)`, and no task of this or an earlier iteration creates it |
| `missing-test` | Important | a `Test:` path does not exist and no task of this or an earlier iteration creates it |
| `placeholder` | Important | a title, field or step holds `TBD`, `TODO`, `FIXME`, `???`, a `<…>` template slot, "same as Task", or "etc." (backticked code is not scanned) |

Exit 1 on any Critical or Important finding; Minor findings and a clean file exit 0.
Requirements marked `(withdrawn — <reason>)` or `(already met — <evidence>)` are not active and
need no task. The PRD's IDs arrive through `--requirements`, from the `requirements` read of
the PRD:

    python3 ${ARTEL_ROOT}/scripts/tasklist_tasks.py requirements --prd <prd-path>
    python3 ${ARTEL_ROOT}/scripts/tasklist_tasks.py --tasklist <tasklist-path> --ticket-key <TICKET_ID> --check --requirements <ids>

`<ids>` is `data.ids` joined by commas; `none` when `data.present` is true and `data.ids` is
empty; `absent` when there is no PRD or `data.present` is false. On the kartoteka path both
documents are piped from the store, never copied locally:

    set -o pipefail; python3 ${ARTEL_ROOT}/scripts/spec_store.py get <prd-path> | python3 ${ARTEL_ROOT}/scripts/tasklist_tasks.py requirements --prd -
    set -o pipefail; python3 ${ARTEL_ROOT}/scripts/spec_store.py get <tasklist-path> | python3 ${ARTEL_ROOT}/scripts/tasklist_tasks.py --tasklist - --ticket-key <TICKET_ID> --check --requirements <ids>

## 7. Rows, waves, readiness and route floors

What a mirror run emits (`data.format` is `"tasks"`):

- **Rows.** An iteration parent as before (`I<N>: name`). One child per task, titled
  `I<N> · <N.M> · <task title>` — the idempotency key, capped at 500 characters. Its
  description lists the fields as written, `HITL:`, then the steps without ticks (the mirror
  is create-only, so a tick there would go stale). Each child also carries `task`, `deps`,
  `files`, `route`, `route_reason`, `route_floor`, `route_reasons`, `route_effective`,
  `concurrency`, `exclusive_reason`, `test`, `test_none_reason`, `produces`, `implements` and
  `steps`.
- **Status at creation.** `done` when every step is ticked; `ready` when the task is in
  `ready_now`; otherwise `backlog`. Parents stay `backlog`.
- **`data.waves`.** Per iteration, the tasks in dependency levels:
  `{"2": [["2.1", "2.2"], ["2.3"]]}`. Ties inside a level keep task-number order.
- **`data.ready_now`.** The tasks claimable now, as `{task, title}` pairs: in the first
  iteration that has a task not done, every task not done whose dependencies are all done.
  Computed from the checkboxes, so the tasklist stays the source of truth for promotion.
- **Current-iteration limits.** `ready_now` and `waves` are dependency facts; the parallel
  coordinator's admission overlays durable publication on them and admits **only the current
  unfinished iteration** — the first one with an incomplete task — so a later iteration's
  ready task waits even when its dependencies are done, and a dependent is ready only after
  its dependency is integrated and durably published
  ([opencode-parallel.md](opencode-parallel.md) §13.6, §13.11). The coordinator never works
  ahead into another iteration and never launches from a mirror row: `scripts/parallel.py
  admit` answers from the parsed task grammar.
- **Concurrency metadata.** A task's optional `Concurrency: exclusive — <reason>` (§2.7)
  reaches the row as `concurrency` and `exclusive_reason`; it changes neither `data.waves` nor
  `data.ready_now`, which stay dependency facts — admission is the coordinator's decision
  (`docs/opencode-parallel.md` §7).
- **Route floors.** `route_floor` is `full` when any of these holds, with one `route_reasons`
  entry each:
  1. a `Files:` path matches a category of the sensitive-paths policy (a host
     `.artel/sensitive-paths.json` replaces the plugin's `hooks/sensitive-paths.json`
     wholesale) — `sensitive path (<category>): <path>`;
  2. the task carries a `[HITL: …]` tag and at least one of its `Files:` lies outside the
     ticket's spec trail (`<specs.dir>/<TICKET_ID>/`) — `HITL tag`. A task whose files are all
     records in the trail keeps its declared route: its HITL pause already puts a person in
     the loop, and there is no code for a task review to read;
  3. it lists more than `ROUTE_FULL_FILES = 5` files — `more than 5 files (<n>)`.

  `route_effective` is `full` when the declared route or the floor is — except that a route
  whose reason is `set at approval` is final over these three floors: the person chose it at
  the pause with the floors in front of them (`route_floor` and `route_reasons` still report
  the floor). The fourth floor — an earlier deviation in the run touched one of the task's
  files — is known only at runtime and is the orchestrator's (`docs/autonomous-run.md` §16);
  it applies to a route set at approval too.

## 8. The route helper

`scripts/tasklist_tasks.py route` answers the route question before an iteration dispatch.
It contacts nothing.

    tasklist-tasks route --tasklist <path|-> --ticket-key <KEY> --next|--task <N.M> [--repo <dir>] [--sensitive-paths <file>]

Exactly one selector is required. `--next`: `task` is the first entry of `data.ready_now` (§7),
`title` its `Task <N.M>: <title>` heading with the HITL tag dropped. `--task <N.M>` pins that
task: it is never substituted by `--next`'s first-ready rule, it does not consult readiness —
admission is the coordinator's decision — and a number that is not a task of the tasklist exits
`2` (`task_not_found`) instead of answering with another task. `route_declared` and
`route_effective` follow §7's floors, plus two runtime ones: one of the task's `Files:` is in
`run-state.json` `deviation_files` — `earlier deviation: <path>` per path, applying to a route
set at approval too — or `review.perTask` is true — `review.perTask`.
`next_route()` and `pinned_route()` are the pure functions behind the two selectors. The
implementer resolves `implementer.<route_effective>` from `models.opencode`
(`autonomous-run.md` §16.3). No ready task on `--next` → `task`, `title` and `route_*` are
`null`; a non-task-format or
malformed tasklist, an unreadable `run-state.json`, or a non-boolean `review.perTask` exits `2`
with an error envelope. The route decision after completion (`autonomous-run.md` §16.1) is
unchanged; the helper only reports the route before dispatch.

## 9. Follow-up iterations

A finished ticket can take more work without a new ticket: the lean head offers it, and
`generate-tasklist --followup` writes one new iteration onto the existing tasklist.

- **One iteration, appended.** `## Iteration <N+1>: <title>` with contiguous
  `### Task <N+1>.<n>:` blocks and its `**Test:**` footer, placed after the last iteration and
  before the first fix section (`## Code Review Fixes`, `## Runtime Fixes`, `## Verify Fixes`,
  `## Final Verification`), or at the end of a tasklist that has none.
- **One Progress Report row.** `| <N+1> | <title> | ⬜ Pending |  |`, added after the table's
  last row.
- **Nothing above the append changes.** No renumbering, no retitling, no reordering, no dropped
  row: the iterations above record work already done, and a follow-up must not rewrite that
  record. `scripts/tasklist_tasks.py append-check --base <the existing tasklist> --tasklist
  <the draft>` proves it — it accepts those two insertions and refuses a rewrite
  (`append_rewrites`), a misplaced table row (`append_table_row`), an addition that is not at
  the end or before the fix sections (`append_not_at_end`), a block with no iteration heading
  (`append_no_iteration`), and a list in the pre-0.27.0 format (`append_old_format`). Run with
  `--base` alone it answers whether that list can take a follow-up at all.
- **The new tasks are planned work, not fixes.** They carry the fields every task block carries
  (`Files:`, `Depends on:`, `Route:`, `Test:`), so routes, floors and gates apply to them like
  any other iteration — and the queue mirror creates their rows on the next mirror.
