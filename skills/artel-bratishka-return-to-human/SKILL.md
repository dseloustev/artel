---
name: artel-bratishka-return-to-human
description: "Use when the Bratishka duty reviewer decides a bot pull request is human work — a review that has turned into clarifying requirements — closes it unmerged with the reason written out, moves the ticket back to its queue status with its labels, and reports the hand-back. Never closes a merged, closed or testing pull request, never merges, and never writes the reason itself."
argument-hint: "<pr> --reason-file <path> [--status <name>] [--yes]"
---

# Hand a bot task back to a human

A task the reviewer cannot judge without substantially understanding it belongs to a person, not to
the bot. Handing it back is one decision and four writes, and the reason is the point of all four
(`${ARTEL_ROOT}/docs/bratishka-duty.md`, `## Returning a task to a human`).

The engine has **no tracker client**: it closes the pull request and composes the texts, this skill
applies the ticket writes. The status move comes from `${ARTEL_ROOT}/docs/tracker-status.md` (the
`return` intent) and is never hardcoded.

## Prerequisites

One call each; nothing is written on a guess.

1. **`vcs.adapter` is `github-cli`** and `gh auth status` passes — the close and the read-back go
   through `gh` (`${ARTEL_ROOT}/docs/config.md`, adapter identity checks). The engine answers
   `adapter_not_github`; a failing account stops every read.
2. **The tracker is reachable** — `tracker.adapter: "jira-mcp"` and its issue, transitions, label
   and comment tools answer under `tracker.mcpToolPrefix`. Without it the ticket side cannot be
   written: stop and name the missing server.
3. **`bratishka.return` reads back** — `addLabels`, `removeLabels`, `status`. A bad value is
   `invalid_config` from the engine; fix the config, never the run.
4. **The pull request number** — from the request. Never infer it from a title, a branch or "the
   newest bot PR".

## 1. Get the reason

Ask the person, in one question, why a human should do this task and not the bot — one or two
sentences about what made the review into a requirements discussion. It is their sentence: write it
to `.artel/run/bratishka/<date>/return-<n>.reason.md`, verbatim.

Never draft the reason yourself and never close without one: the engine refuses an empty reason
(`reason_required`), and a close nobody can explain is what the rule exists to prevent.

## 2. Gather the facts

Two calls, in one batch:

- `<prefix>jira_get_issue(KEY)` — the issue, its `fields.labels` and its current status;
- `<prefix>jira_get_transitions(KEY)` — the transitions available **from that status**.

Write both answers under `.artel/run/bratishka/<date>/return-<n>/` as `issue.json` and
`transitions.json` — raw, or keyed by issue key; the engine accepts both. `<date>` is today's local
date. Nothing is re-fetched later in the run.

The key comes from the pull request title or from the request. Two disagreeing keys is a stop: the
run would close one ticket's PR and move another ticket.

## 3. Plan

```bash
python3 ${ARTEL_ROOT}/scripts/bratishka.py return-pr --pr <n> --key <KEY> \
  --issue .artel/run/bratishka/<date>/return-<n>/issue.json \
  --transitions .artel/run/bratishka/<date>/return-<n>/transitions.json \
  --reason-file .artel/run/bratishka/<date>/return-<n>.reason.md --json
```

Without `--yes` this only plans. `error.kind: confirmation_required` carries `error.plan`:

- `plan.pr` — number, title, url, head branch, author, state;
- `plan.status` — the move, `from` → `to`; `plan.move.outcome` is `resolved`, `skip`, `confirm` or
  `needs-decision`;
- `plan.labels` — `add`, `remove`, and the no-ops `already_present` / `not_present`;
- `plan.comments` — the close comment and the ticket comment;
- `plan.warnings` — `task-state-unknown` when the dashboard could not be read.

Every other outcome is a refusal: report `error.message` and stop, except `needs-decision`, which is
a question. `not-open`, `wrong-author` and `testing-pr` mean this is not the pull request to hand
back; `testing-pr` belongs to `/artel-bratishka-cancel-testing-pr`. `bot-working` names the live
task — do not close under it. `invalid` means the facts are missing or carry no ticket key.

Show the plan as a short block: the pull request, the reason, the move, the label operations and the
two comments, then:

- **`needs-decision`** — show `plan.move.candidates` (transition → target status) and ask which one
  to use. Never pick one yourself; pass the answer back as `--status "<target status>"`.
- **`move.outcome: confirm`** — say that the transition reads like a move backwards and fold that
  into the confirmation, rather than into a second question.

## 4. Confirm once, then close

Ask with the `question` tool: **Hand this task back to a human?** — options **Hand it back** /
**Cancel**. On **Cancel**, or with no answer, stop: nothing was closed.

On **Hand it back**, re-run the same command with `--yes` (and the same `--status` if the person
chose one). An invocation carrying `--yes` is the person's explicit consent; never add it on your
own.

`data.closed` says the pull request was closed in this run; `data` itself carries the ticket writes
— `move`, `labels`, `comments` — and `warnings`. `closed-by-handback` means a previous run already
closed it: nothing is closed again, and the ticket side is all that is left.

## 5. Finish the ticket

Apply, in this order, and stop the rest on a failure:

1. **Labels** — only when `labels.add` or `labels.remove` is non-empty. The adapter replaces the
   list, so send the whole one: the issue's labels minus `remove` plus `add`
   (`<prefix>jira_edit_issue`, `fields.labels`).
2. **The move** — skip `move.outcome: skip` (already there), apply `move.transition_id` for
   `resolved` and `confirm`, and stop for the person on anything else
   (`<prefix>jira_transition_issue`).
3. **The comment** — `comments.ticket` verbatim (`<prefix>jira_add_comment`). Last, because labels
   and the move are idempotent on a re-run and a comment is not.

A failure in the middle is a half-applied hand-back: report exactly which of the three landed and
which did not. The pull request is closed either way, and re-running finishes the rest.

## 6. Read back, then report

Re-read what the run wrote: `gh pr view <n> --json number,state,url,headRefName` and
`<prefix>jira_get_issue(KEY)` for the status and labels. A write the read-back does not show is
reported as unconfirmed, never as done.

Report one line per artifact — the pull request (closed, with its URL and the branch left in place),
the ticket (move `from` → `to`, labels added and removed, the labels that were already right), and
the comment. Name `plan.warnings` and anything left for a human (a task still running, a move the
person must choose). Never claim the hand-back is complete while any of the four is missing.

## Hard rules

- NEVER write the reason yourself, and never close without one: it is the person's sentence.
- NEVER close from the plan: show it, ask, then re-run with `--yes`.
- NEVER add `--yes` on your own, and never close a pull request the engine did not plan.
- NEVER hand back a merged pull request, a testing one, or one with an `active`/`queued` task; the
  only closed pull request that continues is one already carrying the hand-back marker.
- NEVER merge, force-push or delete the branch: the branch stays in place, the pull request closes.
- NEVER choose a status the engine answered `needs-decision` for: show the candidates and ask.
- NEVER re-add a label, re-apply a move or re-post the comment on a `closed-by-handback` run: apply
  only what `labels.add`/`labels.remove` and `move.outcome` say is outstanding.
- NEVER reopen a ticket the plan called done: that is the person's decision.
- NEVER report a ticket write the read-back did not confirm.

## Common mistakes

| Mistake | Fix |
| --- | --- |
| Closing straight from the plan | Show the plan, ask, then re-run with `--yes` |
| Composing the "because" clause yourself | Ask the person; the reason is the artifact |
| Treating `closed-by-handback` as an error | The PR is closed; finish labels, move and comment |
| Re-posting the ticket comment on a re-run | Apply only the outstanding ops; the comment is last for this reason |
| Picking a transition when two matched | `needs-decision`: ask, and pass the choice as `--status` |
| Sending only the added label to the adapter | The label list is replaced: send the whole list |
| Handing back a testing PR | `/artel-bratishka-cancel-testing-pr` closes those |
| Reporting the hand-back before the read-back | Re-read the PR and the ticket, then report what they show |

## Quick reference

| Tool | Purpose |
| --- | --- |
| `<prefix>jira_get_issue` | The issue, its labels and its current status |
| `<prefix>jira_get_transitions` | The transitions available from the current status |
| `<prefix>jira_edit_issue` | Write the issue's whole label list |
| `<prefix>jira_transition_issue` | Apply the move the engine resolved |
| `<prefix>jira_add_comment` | Leave the reason on the ticket |
| `return-pr` | Plan the hand-back; close the pull request with `--yes` |
| `gh pr view` / `gh auth status` | Prove the adapter, then read the pull request back |
