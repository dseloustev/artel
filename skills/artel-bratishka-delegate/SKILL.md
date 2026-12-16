---
name: artel-bratishka-delegate
description: "Use when the person wants one or more tickets implemented by the Bratishka bot — one task, one branch and one pull request per ticket, run concurrently, with each ticket's status kept in step. Gathers each issue and its transitions itself, hands the facts to the engine, and sends the bot's work back when it misses a requirement. Never reviews or merges a pull request."
argument-hint: "<KEY> [<KEY> ...] [start=<status>] [handoff=<status>] [--yes] [--dry-run]"
---

# Delegate tickets to the bot

Adapted from ai-plugins plugins/flutter (wallet-bratishka-delegate-tasks, v0.3.0).

One ticket per task, branch and pull request, so history belongs to a single ticket and the batch
takes as long as its slowest issue — not the sum of them
(`${ARTEL_ROOT}/docs/bratishka-duty.md`, `## Delegating a ticket`).

## When to use

A request naming one or more ticket keys to be implemented by the bot, or a follow-up on a
pull request the bot already opened. This skill deliberately does **not** group: there is no
`grouping: single` mode, because one task, one branch and one pull request per ticket is the
invariant the history depends on. Several keys are several independent tasks, however they were
asked for.

The engine has **no tracker client**: this skill gathers the facts and the engine decides. Status
moves come from `${ARTEL_ROOT}/docs/tracker-status.md` and are never hardcoded.

## Prerequisites

One call each; nothing is spawned on a guess.

1. **`vcs.adapter` is `github-cli`** and `gh auth status` passes — the pull requests, the reviewer
   request and the close-out reads all go through `gh`
   (`${ARTEL_ROOT}/docs/config.md`, adapter identity checks). Name the failing account and stop.
2. **The tracker is reachable** — `tracker.adapter: "jira-mcp"` and its `whoami` tool answers under
   `tracker.mcpToolPrefix`. Without it the issues cannot be read: stop and name the missing server.
3. **The task surface** — `bratishka.spawn.adapter` is `"mcp"` with `spawn_task`, `get_task`,
   `get_task_result`, `continue_task` reachable, or `"client-api"` with `spawn.tokenEnv` exported.
   Prove it with one call before the first spawn.
4. **The reviewer** — `bratishka.delegate.reviewerLogin` or nothing. Empty (the default) means
   **no reviewer is requested**: do not resolve a login, do not run `gh api user`, and say so in
   the report. A configured login is the only source — never the ticket's reporter or assignee,
   never a guess.

## 1. Resolve the keys

Keys come from the request, space-, comma- or newline-separated. No key → **ask for it and stop**:
never pick the most recently updated issue and never infer one from the conversation.

Deduplicate, keep the person's order, and say so when a key is repeated. The per-key `start=` and
`handoff=` forms override the configured statuses for that one key.

## 2. Gather the facts

Call the tracker once per key, all in one parallel batch — the reads are independent:

- `<prefix>jira_get_issue(KEY)` — summary, description, status and its category;
- `<prefix>jira_get_transitions(KEY)` — the transitions available **from that status**.

Write both answers, keyed by issue key, to
`.artel/run/bratishka/<date>/delegate/issues.json` and `transitions.json`. `<date>` is today's
local date. These files are what the engine reads; nothing is re-fetched later in the run.

Then gather the **gate** — what already exists for each key, before anything is spawned:

- **open pull requests** — `gh pr list --repo <repo> --state open --search "<KEY> in:title,head"
  --json number,title,headRefName,url --limit 200`, then keep the rows whose head branch or title
  carries the key as a whole token. A read that fails, or that comes back at the limit and may be
  truncated, is not a clear gate: mark those keys `blocked` and say the lookup was incomplete.
  An unread gate is never a clear gate.
- **tasks this run recorded** — call `list_tasks(limit=200)` once; a non-terminal entry
  (`waiting`, `queued`, `active`) whose `task_id` is already in this run's table belongs to that
  key.

Write them as `gate.json`, keyed by issue key, plus `_batch`: every non-terminal task the listing
carries that cannot be tied to a key, with its `task_id`, `status` and `initiator`.

## 3. Plan — the engine decides

```bash
python3 ${ARTEL_ROOT}/scripts/bratishka.py delegate-plan --keys <KEY>[,<KEY>] \
  --issues .artel/run/bratishka/<date>/delegate/issues.json \
  --transitions .artel/run/bratishka/<date>/delegate/transitions.json \
  --gate .artel/run/bratishka/<date>/delegate/gate.json --json
```

`data.table` is one row per requested key — key, outcome, branch, the two moves, the reason.
`data.spawn_calls` is one entry per `ready` key, already carrying the prompt and the idempotency
key; the prompt includes the issue's acceptance criteria (from `delegate.acField`, else the
description's `## AC` section, else none) and every `delegate.promptRules` bullet — do not edit the
prompt. `data.needs_confirmation` is true when the batch is larger than `delegate.maxBatch`.

- **`ready`** — the key will be delegated; nothing to decide.
- **`blocked`** — an open pull request already carries the key (`data.rows[].prs`). Do not spawn;
  show the pull requests and ask what to do. The skill can continue in that branch only through a
  recorded task; otherwise the person closes the PR and a later run takes `-vN`.
- **`needs-decision`** — show `reason` and the `candidates` (transition → target status) or the
  running `data.rows[].tasks` and ask which one to use. Never pick one yourself. A key that stays
  undecided is left out and reported.
- **`invalid`** — the tracker returned no such issue; report it and leave it out.

**Report `data.attribution_gap` once for the run**, before the table: every non-terminal task the
listing carried that cannot be tied to a key, with its `initiator`, and the fact that the listing
is the newest 200 tasks across all users. Say "none" when it is empty. It is a property of the
run, never a per-key row.

Then confirm once, unless `--yes`: **Delegate these N tickets?** — **Delegate them** / **Cancel**.
With `--dry-run`, print the table and the spawn calls and stop: nothing was moved or spawned.

## 4. Start the batch

**Move every ready ticket first**, in one parallel batch: for each key apply the transition the
engine resolved for `start` (`data.rows[].start.transition_id`). Skip a `skip`, and ask before a
`confirm` — the engine flags a transition that reads like a move backwards.

Then **spawn every task**, one `spawn_task` per ready key, all in one batch, passing
`data.spawn_calls[]` verbatim: `prompt`, `idempotency_key`, `context`, `preset: "coder"`,
`task_kind: "agent"`, `repo_url`, `base_ref`. Do **not** pass `head_ref` — the bot creates the
branch and the pull request itself.

Write the answer to `.artel/run/bratishka/<date>/delegate/<KEY>.spawn.json` and judge it against
the task id this run already holds for the key — **before** recording anything:

```bash
python3 ${ARTEL_ROOT}/scripts/bratishka.py delegate-spawn --key <KEY> \
  --recorded <the task id this run already holds for the key, or omit> \
  --spawn .artel/run/bratishka/<date>/delegate/<KEY>.spawn.json --json
```

Record the returned id only when the answer is `new`: a `deduplicated: true` answer compared with
the id you already hold is the only `retry`, and recording first would make every surprise task
look like one. `needs-decision` means the spawn was deduplicated into a task this run never
recorded for the key: show both ids, mark the key `needs-decision` and do not poll or move it. A
failed spawn marks that key `spawn-failed` and leaves the ticket in its start status — the rest of
the batch continues. **Residual risk:** the key is scoped per API client, so it protects a retry
from this client and does not guarantee a stop when another client already runs a task for the
key — that is what the attribution gap reports.

**Fallback when the task surface is missing.** Only when
`bratishka.delegate.fallbackAgentComment` is `true` **and** an open pull request for the key already
exists: post that key's prompt from `data.spawn_calls[]`, prefixed by a line-anchored lowercase
`/agent`, as one PR comment
(`gh pr comment <n> --repo <repo> --body-file <file>`) and poll that PR's comments for the bot's
summary comment as the completion signal. This path cannot create a pull request and cannot move
the ticket — the report says the status was left untouched. With the flag off, or with no existing
pull request, stop as today: the task surface is required.

## 5. Close out as tasks land

Poll in rounds: in one message call `get_task(task_id, wait_timeout=300)` once for **each distinct**
task still running. A round costs one wait, however many tasks are in flight; a
`wait_timeout_exceeded` answer is a passed deadline, not a failure.

For each task that reaches a terminal state, independently of the others:

1. **Find its pull request** — `gh pr list --repo <repo> --state open --json
   number,title,url,headRefName,author,body,assignees --limit 100`, matching a head branch or
   title that carries the key. The bot commits as `bratishka.botLogin`.
1a. **Read the repository's pull-request template** — `.github/PULL_REQUEST_TEMPLATE.md`, its
   directory variant, or the root file in the local checkout; when the repository is not in the
   workspace, `gh api repos/<repo>/contents/.github/PULL_REQUEST_TEMPLATE.md --jq .content | base64
   -d`. Write it to `.artel/run/bratishka/<date>/delegate/<KEY>.template.md`; when the repository
   has none, write no file and pass no `--template`, and the close-out answers
   `pr_template: false`.
2. **Make it ready and request the reviewer** — read `gh pr view <n> --repo <repo> --json
   isDraft,title`; if `isDraft` is true run `gh pr ready <n> --repo <repo>` and re-read it — the
   work is finished, so a PR left in Draft is a gap to report (`the pull request is a draft`). With
   `bratishka.delegate.reviewerLogin` set: request or re-request review with
   `gh api -X POST repos/<repo>/pulls/<n>/requested_reviewers -f reviewers[]=<login>` (first request
   may use `gh pr edit <n> --repo <repo> --add-reviewer <login>`), then re-read `gh pr view <n>
   --repo <repo> --json reviewRequests` and confirm the login is listed; a failed request is a gap
   to report, never a silent success. Without it, request nobody and state that in the report.
3. **Write the facts** — `task.json` with the `get_task`/`get_task_result` answer, and `pr.json`
   with the normalized PR **including `head`, `title`, `body`, `assignees`, `draft` (from
   `isDraft`) and `reviewers`** (the logins from `gh pr view <n> --repo <repo> --json
   isDraft,reviewRequests`) — and run:

   ```bash
   python3 ${ARTEL_ROOT}/scripts/bratishka.py delegate-closeout --key <KEY> \
     --task .artel/run/bratishka/<date>/delegate/<KEY>.task.json \
     --pr .artel/run/bratishka/<date>/delegate/<KEY>.pr.json \
     --branch <the row's planned branch> [--reviewer <the configured login>] \
     [--template .artel/run/bratishka/<date>/delegate/<KEY>.template.md] \
     [--language <language.pr>] --json
   ```

   `data.gaps` is what the bot got wrong, `data.send_back` whether to send it back,
   `data.gate_failed` says a failed task still delivered its pull request,
   `data.branch_ok` / `data.branch_defect` say whether the head follows the scheme, and
   `data.pr_template` says whether the repository has a template to check the body against. The
   body gaps: a draft PR, an unfilled `<!-- … -->` placeholder, a template heading missing or out
   of order, the body in a language other than `language.pr`, or any `assignees` entry.
4. **Stop on a branch defect** — `branch_defect` non-empty means the head is outside
   `<prefix>/<KEY>-<slug>[-v<N>]`, carries another slug, or could not be read. Mark the key
   `needs-decision`, leave the ticket in its start status, show the branch and the PR, and ask.
   Never send it back (`send_back` is already false), never rename the branch, never close the PR.
   A `-vN` attempt number is valid and is not a defect. An 8-hex tail is the service's
   `task_marker`, a coder branch may carry it, and a continuation cannot rename the branch — so
   the outcome is `needs-decision`, never a resend, a trim or a close; after a human closes the
   pull request a later run takes the next `-vN`.
5. **Send it back** on `send_back: true` with `continue_task(task_id, prompt)` — it forks the
   finished task with its history and branch, so the same pull request updates. The prompt names
   each gap verbatim and nothing else. After it lands, re-read the PR, re-run
   `delegate-closeout` with the same arguments, and — with `reviewerLogin` configured — confirm the
   PR is Ready and re-request the reviewer with the same `requested_reviewers` POST before using the
   new head: a gap that closed is reported as closed, and one that did not stays a gap. Report the
   gap even when it gets fixed.
6. **Fix the title** when `title_fix` is not empty:
   `gh pr edit <n> --repo <repo> --title "<title_fix>"`, then re-read it and check it with
   `python3 ${ARTEL_ROOT}/scripts/pr_title.py check --title "<title_fix>"`. The title is
   mechanical and ASCII-checked; the branch is not.
7. **Move the ticket** to its `handoff` status, then comment the pull request URL on the ticket.
   Both only for a delivered PR with no branch defect: a failed or stopped key stays in its start
   status.

## 6. Report

One row per **requested** key, in the order given — including the keys that never reached a task:
key, moves applied, task id and status, outcome, pull request. Then per key: the conclusion quoted,
the gap that was sent back and whether it closed, the branch the bot created and whether it stayed
in the scheme, whether a reviewer was requested (or that none was configured), and what is left for
a human (review, QA). Close with `data.counts` as one line.

## Hard rules

- NEVER guess a key, a repository, a base branch, a status name or a reviewer login: ask.
- NEVER resolve a reviewer login yourself: the configured login or nobody. Empty means no request
  and no `gh api user`.
- NEVER spawn a key the gate answered `blocked` or `needs-decision` for.
- NEVER send back a pull request whose branch left the scheme: `continue_task` cannot rename a
  branch, so a defect is a decision, not a resend.
- NEVER pass `head_ref`; the bot must create the branch and the pull request.
- NEVER share an idempotency key between two issues: `<KEY>:agent` is per issue, and one shared key
  silently collapses the batch into a single task.
- NEVER spawn before the confirmed batch, and never add `--yes` on your own.
- NEVER choose a status the engine answered `needs-decision` for, and never reopen a done issue
  without asking.
- NEVER merge a pull request, push to a branch, or edit a ticket this run did not touch.
- NEVER report a status change or a pull request the run did not observe, and never present a
  failed completion gate with an existing pull request as a failed delegation.
- NEVER stop the batch for one bad key: mark it, continue, and report it.
- NEVER invent acceptance criteria or edit the engine's prompt: an issue without AC gets no AC
  block, and `delegate.promptRules` bullets travel verbatim.
- NEVER accept a body that leaves a template placeholder, misses a template heading, is in the
  wrong language, or a PR that carries an assignee, is still a Draft, or whose title fails
  `pr_title.py check`: each is a named gap or mechanical fix to report.
- NEVER move a ticket or report it as moved on the `/agent` fallback: that path cannot touch the
  tracker, and the report says the status was left untouched.
- NEVER group several keys into one task, branch or pull request: one ticket, one PR.

## Common mistakes

| Mistake | Fix |
| --- | --- |
| Running one ticket end to end before the next | Batch by phase: gather all, move all, spawn all, then poll |
| Spawning before the status moves | Move every ready ticket first, then spawn |
| Picking a status when two matched | Show the candidates and ask |
| Using the Jira reporter or assignee as reviewer | Never resolve one: `delegate.reviewerLogin` or nobody |
| Requesting a reviewer nobody configured | Empty means no request and no gap |
| Spawning over an open PR or a running task | The gate answers `blocked` / `needs-decision`; show it and ask |
| Adopting a deduplicated spawn this run never recorded | `delegate-spawn` answers `needs-decision`; show both ids |
| Resending a PR whose branch is wrong | Stop it with `needs-decision`; a branch cannot be renamed |
| Renaming a branch to fit the scheme | Only the title is mechanical (`title_fix`); the branch is a human call |
| Leaving the bot's PR in Draft or sending it back for that | Run `gh pr ready`, verify `isDraft` is false, then request the reviewer |
| Requesting the reviewer once and never re-requesting after a send-back | `POST .../requested_reviewers` again once the new head is ready |
| Looking for a reviewer parameter on `spawn_task` | There is none: `gh pr edit --add-reviewer` |
| Re-spawning for a follow-up | `continue_task` on the finished task |
| Waiting for the whole batch before a handoff | Close out each key as its own task lands |
| Dropping a key that failed to load | Every requested key gets a row with an outcome |
| Treating a red gate with an existing PR as a failure | The PR is the artifact; report the gate separately |
| Reporting "live" from the dashboard instead of `get_task` | The task state comes from the task tools |

## Quick reference

| Tool | Purpose |
| --- | --- |
| `<prefix>jira_get_issue` | The issue, its description and its status category |
| `<prefix>jira_get_transitions` | The transitions available from the current status |
| `<prefix>jira_transition_issue` | Apply a resolved move |
| `<prefix>jira_add_comment` | Record the pull request on the ticket |
| `delegate-plan` | Outcomes, moves, prompts and spawn arguments from the gathered facts; `--gate` refuses a key an open PR or a recorded task already owns |
| `delegate-spawn` | One `spawn_task` answer judged against the task this run recorded (`new` / `retry` / `needs-decision`) |
| `delegate-closeout` | One finished task's outcome, gaps, send-back flag, the branch/title check and the body/template/assignee check (`--branch`, `--reviewer`, `--template`, `--language`) |
| `spawn_task` | Start one coder task per issue, never with `head_ref` |
| `get_task` / `get_task_result` | Poll a round, then read the authoritative outcome |
| `continue_task` | Send a finished task back with the gaps |
| `gh pr list` / `gh pr edit` / `gh pr view` | Find the PR, request the reviewer, read its state |
