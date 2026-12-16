# Bratishka duty — the daily review-day contract

One person is on duty for a day: they own the review queue, ask Bratishka for fixes, merge what
QA approved, close yesterday's testing PR and build today's. This document owns that day. The
bot's invocation surfaces — `/review`, `/agent`, `/investigate`, `/explain`, mentions, thread
replies — belong to the bot's own skill, `using-bratishka-bot`, and are not repeated here. The
few polling facts this contract needs are restated because that skill is not a runtime
dependency: poll every 15–30 s; a review or coding task completes with its comments or review on
the pull request; a read-only ask may only answer in the task report.

Seven skills implement the day. Each is a thin orchestrator over `scripts/bratishka.py` and plain
`gh` calls:

| Skill | Kind | What it does |
|---|---|---|
| `/artel-bratishka-status` | read | The board: today's testing PR and its age, the repo queue by bucket, live bot tasks. Degrades to PR-only without the dashboard. |
| `/artel-bratishka-cancel-testing-pr` | write | Finds open testing PRs older than today, shows them, posts a close reason, closes them. Today's is never touched. |
| `/artel-bratishka-testing-pr` | write | Selects the source PRs, confirms the set, builds the branch, runs the host's verification, pushes and opens the PR with the fixed title and body, then reads the PR back. No bot task creates it. |
| `/artel-bratishka-request-fix` | write | Reads the bot's unresolved review threads with the code anchor each one carries, composes one fix comment, posts it, correlates the spawned task. |
| `/artel-bratishka-merge-approved` | write | Updates `BEHIND` branches, waits on `BLOCKED` within a bound, squash-merges QA-approved PRs one by one. |
| `/artel-bratishka-delegate` | write | Runs a batch of tickets through the bot: one task, branch and PR per issue, moved to its work-started and then its review status. |
| `/artel-bratishka-return-to-human` | write | Hands a bot task back to a person: closes the PR unmerged with the reason, moves the ticket to its queue status, applies the human-only labels. |

The contract is project-agnostic: every host-specific value comes from the `bratishka` block in
`.artel/config.json` ([config.md](config.md)). The process assumes a GitHub VCS adapter; the
skills refuse to run when `vcs.adapter` is anything but `github-cli`.

## Config

The `bratishka` block is optional and every key has a working default. Types, allowed values and
per-key notes live in [config.md](config.md); this is the shape the day depends on, grouped by
what it feeds:

- **Connection** — `dashboardUrl` (`""`, origin only), `repo` (`""`, `owner/name`), `baseRef`
  (`""`), `botLogin` (`"bratishka-bot"`).
- **Teams** — `teams.codeReview` (`""`), `teams.qa` (`""`), `qaLogins` (`[]`).
- **Queue** — `excludeTitlePatterns` (`[]`), `fixCommand` (`"/agent"`).
- **Spawn** — `spawn.adapter` (`"manual"`), `spawn.tokenEnv` (`""`), `spawn.mcpToolPrefix`
  (`""`), `spawn.promptFile` (`""`).
- **Testing PR** — `testingPr.titleTemplate` (`"Testing {dd}-{mm}-{yy}"`),
  `testingPr.branchTemplate` (`"feature/testing-{dd}-{mm}-{yy}"`),
  `testingPr.deleteBranchOnCancel` (`false`), `testingPr.bodyFile` (`""`).
- **Delegate** — `delegate.startStatus` (`""`), `delegate.handoffStatus` (`""`),
  `delegate.reviewerLogin` (`""`), `delegate.maxBatch` (`5`).
- **Return** — `return.status` (`""`), `return.addLabels` (`["human-only"]`),
  `return.removeLabels` (`[]`), `return.commentLanguage` (`""`, meaning `language.pr`).

`spawn.promptFile` and `testingPr.bodyFile` are **overrides**. Empty, the engine builds the prompt
and the body itself in the fixed shape above. A path to a Markdown file replaces that text: it is
rendered with a closed `{placeholder}` vocabulary and sent verbatim, an unknown placeholder is
`invalid_config`, and an unreadable file is `missing_config`. A prompt override must still carry
`Run id: {run_id}`, or the run cannot be correlated with its pull request. The prompt override
belongs to the delegated task path that `/artel-bratishka-testing-pr` does not use; the body
override shapes the body the engine opens the PR with. The two vocabularies ship as the contract
beside the skill (`skills/artel-bratishka-testing-pr/assets/`); [config.md](config.md) carries the
per-key rules.

The delegate statuses are empty by default as well: empty means "resolve the intent from the alias
lists", and a value is matched exactly — [tracker-status.md](tracker-status.md) is the one copy of
that resolution.

The fallbacks are part of the contract:

- `repo` and `baseRef` empty → resolve with `gh repo view --json nameWithOwner,defaultBranchRef`.
  `botLogin` needs no fallback.
- `teams.qa` empty with no `qaLogins`, or either team unreadable for want of `read:org` → the
  verdict it feeds is `unknown`. `qaLogins` is the login-list fallback for QA when the team
  cannot be read. An empty `teams.codeReview` is not unknown: it falls back to any `APPROVED`
  that is neither the bot's nor a QA login.
- `dashboardUrl` empty or unreachable → the board loses its live-task section and the fix skill
  loses task correlation; every other path still works.
- `spawn.adapter` is `"manual"` until a token (`client-api`) or an MCP server (`mcp`) is
  configured. A configured adapter whose credential or tools are missing falls back to `"manual"`,
  never to a failed run.

## Approval model

Approval is read from **review state, one latest effective state per login**, not from the event list.
`APPROVED`, `CHANGES_REQUESTED` and `DISMISSED` are the effective states; a later `COMMENTED`
or `PENDING` review is ignored, so an ordinary comment does not withdraw an approval. A reviewer
who approved, was dismissed and then approved again has a latest state of `APPROVED`; a reviewer
whose approval was dismissed has `DISMISSED`. Counting approval events would get both wrong.

- **Code review approval** — the latest `APPROVED` review from a member of `teams.codeReview`.
  When that key is empty, it is any latest `APPROVED` that is neither the bot's nor a configured
  QA login's. When the key is set but the team cannot be read (a missing team, or no
  `read:org`), the code-review verdict is `unknown` and the PR is flagged
  `code-review-unknown`; it never falls back to an arbitrary approval.
- **QA approval** — the latest `APPROVED` review from a member of `teams.qa`, or from a login in
  `qaLogins` when the team is unset or cannot be read.
- **`CODEOWNERS` is neither.** An approval from a code owner outside both sets is not QA approval
  and does not make a PR mergeable. It still counts as an ordinary code-review approval only when
  `teams.codeReview` is empty and the login is not a QA login.
- **`DISMISSED` wins.** A dismissed review, or a later `CHANGES_REQUESTED` from the same login,
  replaces the earlier `APPROVED`. GitHub's own dismissal semantics are the reason the engine
  reads states instead of counting events.
- **`unknown` is not approved.** When the team cannot be read and no fallback login matches, the
  verdict is `unknown`; the read skills print the key to add and the merge skill refuses.
- **Unresolved threads block the merge.** A reviewer approves only when no mandatory review thread
  is open; `merge-plan` therefore reads every candidate's review threads and puts a PR with any
  unresolved thread in `blocked` with reason `unresolved review threads: <n>`. Resolving stays a
  human action: the engine never resolves a thread.

Approval answers "did the right person sign off". It does not answer "can this merge" — that is
`mergeStateStatus` plus the unresolved-thread gate ([Merging](#merging)).

## Queue and board

The queue is **repo-scoped**: open, non-draft PRs authored by `bratishka.botLogin` in
`bratishka.repo`, minus the testing PRs and minus titles dropped by `excludeTitlePatterns`. An
unscoped bot filter mixes in every repository the account serves, mostly scheduled dependency
bumps, and is not a usable queue.

Each PR has exactly one **approval bucket**, decided by its strongest state: `qa-approved`
(both a code review and QA approval), `needs-qa` (code review, no QA yet) or `needs-review`
(neither — including a PR whose only approval is a `CODEOWNERS` one). Two further buckets are
**overlays**: a PR can appear in its approval bucket and in an overlay at the same time, and the
board renders all five as separate lists.

- **`bot-working`** — an active or queued coder task exists for the PR, whichever reviewer
  started it. Do not merge it or post a second task; report the task.
- **`blocked`** — a PR with both approvals that still cannot merge: `mergeStateStatus` is
  `BLOCKED` or `UNKNOWN`, or the branch conflicts (`DIRTY`). Report `gh`'s reason. A
  `needs-review` PR that GitHub reports as `BLOCKED` merely because reviews are required is not
  blocked in this sense — it is waiting in its approval bucket.

Testing PRs are excluded from the queue by the configured title and branch templates and by the
broader detection rule below — the author check alone cannot tell them apart, since the bot authors
both. `excludeTitlePatterns` entries are case-insensitive substrings, or regexes prefixed `re:`;
they exist for a repository whose bot account also runs scheduled automation.

`/artel-bratishka-status` renders the board read-only, in four sections: today's testing PR(s) with
date, age in days, QA-approval count (`qa_approvals`) and whether any bundled source PR has merged
or closed (`source_merged`); the queue with ticket, review state, QA state, CI/merge state
(`mergeable`, `merge_state`) and bot-task state; live bot tasks when the dashboard is up; and
suggested next actions, each naming the skill to run. The engine's `queue --json` command prints
the same classified queue and its counts alone, without the testing-PR or live-task sections.

## Testing PR

The testing PR is a **one-day QA vehicle**. It bundles the source PRs that have code review but
not QA approval, so QA can test the day's work as one build. QA leaves its verdicts in the
individual source PRs; the bundle is closed unmerged by the next duty reviewer.

**Creation is strict. Detection is broad.** `/artel-bratishka-testing-pr` creates the PR with
`testingPr.titleTemplate` — by default `Testing {dd}-{mm}-{yy}` — and
`testingPr.branchTemplate` — by default `feature/testing-{dd}-{mm}-{yy}` — rendered with the
current local date. The tokens are `{dd}`, `{mm}`, `{yy}` (two-digit year) and `{yyyy}`. When
`testingPr.ticketKey` (`^[A-Z]+-[0-9]+$`) is set, the rendered title is prefixed with that key
(`AW-1 Testing 03-11-26`) and the branch carries it after its path prefix
(`feature/AW-1-testing-03-11-26`), so `check-pr-metadata` and Jira-keyed preview matching pass
without inventing a key. A PR from before the rule, such as a `Testing 02.11.26` title on a
`testing/…` branch, still must be found and cancelled, so detection accepts a title matching the
template (with or without the configured key prefix), any title starting with `Testing `, or any
branch containing `testing`; when the name carries no parseable date, the engine falls back to
`created_at`. `--delete-branch` is the only way a cancel removes the branch, and
`testingPr.deleteBranchOnCancel` (default `false`) is the configured default for the same choice.
`/artel-bratishka-cancel-testing-pr` never touches today's PR.

**The engine opens it.** `/artel-bratishka-testing-pr` builds today's branch in a throwaway
worktree under `.artel/run/bratishka/` — never in the working checkout — merges the source heads
with merge commits, proves the first-parent history carries only those merges, runs the host's
`verify.commands`, refuses a worktree the verification changed, pushes once and opens the PR with
the rendered title and the composed body (`testing-pr-local`). A conflict stops it with the conflicting
files, no push and the worktree kept; a red verification stops it before the push unless
`--allow-red-verify` was passed.

**A dropped PR is named.** The plan returns `excluded`: every open PR it considered and dropped,
with the reason that dropped it — `draft`, `testing PR`, `title matched excludeTitlePatterns`,
`no human code approval`, `QA already approved`, or `review state unreadable (teams.codeReview)`.
The skill shows the list beside the plan; a silent drop is a defect. When `teams.qa` is configured
but unreadable and `qaLogins` is empty, the plan sets `qa_team_unreadable` and every affected
candidate keeps `qa_unknown: true`: the skill says per PR that the QA state is unknown and names
the missing `read:org` permission. Unknown is never "not approved".

**One PR per day, adopted rather than refused.** When today's PR already exists,
`testing-pr-local` returns `adopted` with the read-back `checks` (title, head branch, base ref) and,
when `git` can read the remote, `head_sha_matches`. The branch is never rebuilt, the PR is never
renamed and no second one is opened. A branch on `origin` with no readable PR is `already_exists`
and stops; adoption is for a PR, not a bare branch.

**An executor without `git` delegates the mechanical part.** `testing-pr-local` answers
`no_git` when it cannot run `git`, reach the network or push. The error carries `delegate`: a
ready-made coder prompt that creates the planned branch from the plan's base sha, merges each
confirmed head as-is with one `git merge --no-ff` and pushes once — and nothing else. The prompt
forbids, verbatim, PR creation, pushing to the base or a source branch, conflict resolution, any
commit other than the merge commits, and rebase/squash/force. The skill spawns that one task, then
verifies the branch head SHA it reports against the remote (`gh api repos/<repo>/branches/<branch>`)
and opens the PR through `testing-pr-open --head-sha <sha>`, which compares the remote head before
opening and refuses a mismatch. A task that failed only because it was forbidden to open a PR is
judged by the verified SHA and reported as such; a conflict or branch protection is reported
verbatim. With no task surface configured the run says **fallback not configured** and stops.

**The branch is merge-only and the tree is clean.** Two invariants are checked before the push and
never repaired afterwards: `git log --first-parent --no-merges origin/<base>..HEAD` prints nothing
and `git rev-list --first-parent --merges --count` equals the number of merged source PRs
(`history_dirty`); and `git status --porcelain` is empty, because a verification command that
rewrites files makes the verified content differ from the pushed content (`worktree_dirty`). Both
stop without a push and keep the worktree; no rebase, squash, reset, force-push or repair commit is
ever the answer — a fix belongs to a source PR.

**No bot task creates this PR.** A coder task carries naming rules of its own, and one that
requires a ticket-key prefix — with its own value when the task is given no ticket — resolves the
conflict with a fixed title by adding that key, because its completion gate refuses to end on a red
check. The title is a duty contract, so the agent that has that rule never writes it. The engine
still exposes `testing-pr-prompt` and its `Run id: artel-<uuid>` correlation for a host that
delegates the work to a bot task, but this skill does not use them: that path cannot keep the exact
title while a metadata check demands a key. The one exception is the `no_git` fallback, which
delegates the branch build alone; the skill still opens the PR with the fixed title.

**A rejected metadata check is reported, never renamed.** A repository whose metadata check
requires a ticket-key prefix rejects a bare `Testing …` title. Configure
`bratishka.testingPr.ticketKey` on such a repository so the rendered title and branch carry a real
key; with the key unset the check is cosmetic — the testing PR is never merged — so the title stays
and the rejection is named in the report. The title and the branch are never changed at report time
to satisfy a check; a check that genuinely blocks the duty is a decision for the person and the
repository's owners.

Source PRs with failing CI are **not** excluded — the observed runs bundled them and named the
failures. The PR is never merged, the base branch is never pushed to, and source PRs are never
edited or closed by this path.

**The read-back is the check.** A verification answer is trusted only when the created PR matches
the plan that produced it: a head branch equal to the plan's branch, a head SHA on that branch, a
base ref equal to the plan's base, and the plan's exact title. A field that disagrees is a naming
defect to report — never a PR to rename, rebuild or open again. The created PR's own check runs are
reported as observed: none published yet is "not started", never green; `pending` is still running;
a failing check is named with its reason. `checks: null` means there was no PR to read or the read
failed, and the checks are then unknown — the source PRs' checks in `## CI status of source PRs`
are a different question and never fill that gap.

### Body

The body follows the shape observed on the reference testing PR (`#144`) in eight ordered parts —
the wrapper is composed by the engine (`build_body`) before the PR opens, or by a host copy of
`skills/artel-bratishka-testing-pr/assets/testing-pr-body.md` through `testingPr.bodyFile` — and
the content is drawn from the source PRs:

````markdown
## Summary

<YYYY-MM-DD> — `origin/<baseRef>` at `<short sha>`; <N> source PRs; the branches were merged
without conflicts.

> **QA: leave feedback and approvals in the individual source PRs, not in this testing PR** —
> it only bundles the changes.

## Tasks

- **<ticket>** — [#<n> <title>](<url>)

## Notes for QA

### <ticket> — PR #<n>

<the source PR's Notes for QA, verbatim and minus its heading>

**Platforms to test:** <comma-separated list from the source checklist>

## CI status of source PRs

- **#<n>** — green, or the failing check and why it fails

## Merge notes

- clean merges, files a merge re-introduced, anything flagged for a source-PR owner

## Local verification

- `<verify command>` — result, or the missing tool that prevented it

---

Single testing PR for <YYYY-MM-DD> — it lives one day and will be closed by the next duty
reviewer.
````

1. `## Summary` — the date, `origin/<baseRef>` and its short sha, the PR count, and the
   no-conflicts sentence.
2. A blockquote before the task list telling QA to review in the source PRs.
3. `## Tasks` — one line per bundled PR: ticket, number, title, link.
4. `## Notes for QA` — per PR, `### <ticket> — PR #<n>`, the source PR's `Notes for QA` verbatim
   minus its heading, then a one-line `**Platforms to test:**`. A source PR without notes gets an
   explicit sentence saying so and is flagged in the report.
5. `## CI status of source PRs` — per PR, green or the failing check and its reason. A red source
   check is never silently treated as resolved.
6. `## Merge notes` — clean merges, files a merge re-introduced, and anything the source-PR owner
   should know.
7. `## Local verification` — the host's `verify.commands` and their results, run in the build's
   worktree. A missing tool is reported, not hidden.
8. The one-day line, outside every heading.

## Requesting a fix

`/artel-bratishka-request-fix` reads the bot's unresolved review threads through GraphQL
`reviewThreads`, 100 threads a page, following `pageInfo` so a large PR is not silently cut at
the first page. It shows a numbered list; the default selection is every unresolved thread, and
the person may add notes. It then posts **one** self-contained `/agent` comment, not one comment
per finding: the bot serializes `/agent` tasks per branch, so N comments queue N runs against the
same branch.

Each finding is composed as a **block**, not a location line, because the bot reads the comment
without the pull request in front of it:

- the `path:line` anchor, plus `(was line N)` when GitHub has nulled the live line;
- `outdated: true` when GitHub reports the code the comment targeted has changed since — the
  anchor is gone from the diff, so the block says so and the bot checks whether the problem
  survives before changing anything. An outdated thread stays a finding; it is never dropped
  silently;
- the diff hunk the comment was written against, with `← this finding` inserted under the
  anchored line, counted on the new side of the diff. The bot reads the code, not a coordinate;
- every comment in the thread by author — the root and each reply — because the correction is
  usually in a reply, not in the bot's first word;
- every image the thread embeds, with the thread's own link, and a rule in the payload: an image
  is part of the requirement. A reviewer who points instead of writing — a line anchor plus a
  pasted screenshot — is composing a finding whose text may be absent and whose picture says
  what is wrong; the anchor says only where it lives. An image-only comment is a finding, never
  an empty one;
- the GitHub `suggestion` fence, whole and multi-line, when the thread has one.

The bot cannot run the application, so an image reaches it as a specification, never as a check.
The payload therefore asks for the other half back. For each finding whose images show something
the code produces — a screen, a document, a report — the task summary carries a short
**"What changed and how to see it"**: the change, then the screen, the state or data that reaches
it, and what it should now look like. That reproduction is what the duty reviewer checks by eye,
or feeds to the project's own UI automation; the engine never parses it and no gate depends on it.

Fence delimiters in comment text are stripped before composition: a review comment is written by
whoever can comment on the PR, and a stray code fence in it would swallow the rest of the
payload. Line structure is kept, so numbered steps and lists arrive intact.

`--all-authors` widens `findings` to every reviewer's unresolved threads, and
`compose-fix --all-authors` must be passed with it: without it the two commands number different
lists, and a reviewer's thread can never be selected. `bratishka.fixCommand` is the command word,
`/agent` by default.

**The instruction to continue belongs here, not in the ticket.** "Finish the existing PR, do not
open a new one", "leave the generated files alone" — an instruction about how the work continues is
part of this comment, where the bot reads it, and never part of the ticket's description: the
description stays the task itself and never references the pull request
([Returning a task to a human](#returning-a-task-to-a-human)).

Two guards come before posting:

- **Active-task guard** — `task-find --pr N`; its `active_tasks` list holds every `active` or
  `queued` task whose description names the PR, whichever reviewer started it and even when a
  newer completed task exists. Any entry means stop and report it instead of queueing another.
  `data.task` stays the caller-scoped, newest-task correlation used after posting; it is not the
  guard.
- **Terminal-state guard** — never post on a merged or closed PR.

After posting, correlation replaces blind polling. A bot task's description contains
`PR <owner>/<repo>#<n>`, and its detail carries `initiator`, `created_at`, `head_ref` and
`result_status`. The engine matches the PR marker first, then the caller's `initiator` and the
posting time (or `head_ref` when the task names it). Without the dashboard, poll the PR every
15–30 s and treat the bot's summary comment as completion; a read-only ask may answer only in its
task report. Never include secrets in a fix comment and never edit the bot's own comment.

When the task is terminal, the same `findings` read closes the loop: a selected finding absent
from the fresh list is resolved or outdated as far as GitHub is concerned, and one still present
was not fixed. The engine reports thread state, never the diff — it cannot tell a real fix from a
thread a human resolved.

**Acknowledging a finding is not resolving it.** The review protocol asks the executor to mark a
fixed finding with a 👍🏻 reaction on its root comment, and — only when a bot comment is invalid —
to reply in the same thread explaining why without changing code. `ack-fix` implements exactly
those two writes after the person confirms the selection: `--thumbs-up <indices>` adds the
reaction, `--reply <index>=<file>` posts a person-written reply in the thread, it refuses a merged
or closed PR, prints a read-only plan without `--yes`, and never calls a resolve mutation or edits
a thread. The human reviewer alone clicks Resolve conversation; a bot comment is closed by the
first human reviewer who checks the PR.

## Merging

`/artel-bratishka-merge-approved` merges only PRs that have both a real code review and a real QA
approval — never `unknown` — and are merge-ready by `mergeStateStatus`. The check list is not the
gate: a failing non-required check shows as `UNSTABLE`, which is mergeable, while a single required
failure shows as `BLOCKED`.

- `CLEAN`, `HAS_HOOKS`, `UNSTABLE` with `mergeable: MERGEABLE` → merge.
- `BEHIND` → update the branch with the REST endpoint,
  `gh api -X PUT repos/<owner>/<repo>/pulls/<n>/update-branch`, then re-read once after a
  bounded wait (30 s): GitHub can report `BLOCKED` or `UNKNOWN` for a moment while it
  recomputes. The `gh pr update-branch` command is not used — the API call carries the intent
  reliably, and `hooks/vcs_guard.py` classifies the subcommand as an unknown verb and denies it.
- `BLOCKED` or `DIRTY` → report the PR with the reason `gh` gives and move on. `BLOCKED` is
  re-checked only after an update; there is no unbounded wait, and `DIRTY` (a conflict) is handed
  back to a human.
- Merge with `gh pr merge --squash --subject "$title" --body ""`, reading `title` from
  `gh pr view <n> --json title --jq .title`. The explicit subject keeps the ticket key from the PR
  title and prevents GitHub's default `(#<n>)` suffix — commit messages never carry `#` issue
  links. Do not delete the branch by default — this path has no branch-deletion flag.
- A PR with unresolved review threads is `blocked` by `merge-plan` (`unresolved review threads:
  <n>`); report the reason and move on. `Branch up-to-date check` is an aggregator check — never
  re-run it manually; report the concrete failed workflow checks instead.
- One PR at a time. After each merge, re-read the queue: the base moved and a `BEHIND` state may
  have appeared on the next PR.
- After a merge, do not wait for its post-merge builds. Report the merged PRs and hand back: the
  build window is the next code review (`/artel-collaborative-review`), and `merge-approved` is
  re-run once the builds settle.
- Never merge a PR with an active or queued coder task. `merge-plan` marks such an entry
  `bot_working` and lists its `active_tasks`; report the task id and status and move on.

Nothing in this path force-pushes, pushes to `baseRef`, merges a testing PR, or edits a source PR.

## Delegating a ticket

`/artel-bratishka-delegate` runs one ticket through the bot: one task, one branch and one pull
request per issue, with the ticket's status kept in step. Issues are independent, so a batch runs
concurrently — and one impossible key is reported without cancelling the rest.

**The engine holds no tracker client.** The skill reads the issue and its available transitions
through the tracker's MCP tools and writes both answers under
`.artel/run/bratishka/<date>/delegate/`; `delegate-plan` then decides from those facts and returns
one row per key plus one filled prompt per ready key. `delegate-closeout` reads a finished task
against its pull request. Both verbs are read-only.

**Every requested key ends in one outcome** — `ready`, `invalid` (no such issue),
`needs-decision` (a done issue, or a status move that did not resolve), `blocked`, `spawn-failed`,
`failed` or `completed` — and the report carries one row per key, in the order given.

**The two moves are intents.** `delegate.startStatus` and `delegate.handoffStatus` are empty by
default, which means "resolve from the aliases"; a value is matched exactly and never falls back to
an alias. [tracker-status.md](tracker-status.md) is the one copy of that resolution, and a move it
cannot resolve stops that key for a decision instead of moving it anyway.

**The batch is by phase, not by issue.** Gather every issue, move every ready ticket, spawn every
task, then poll in rounds — `get_task(task_id, wait_timeout=300)` once per distinct task in one
message, so a round costs one wait however many tasks run. A task's own close-out starts as soon as
it lands: find its pull request, request the reviewer, read the result, move the ticket.

**The prompt is the task's only instruction.** It is composed per issue, self-contained, and
carries the issue verbatim, the root-cause constraint, the branch and title to use, the
repository's own pull-request template and the output language, the draft-to-ready and commit
hygiene rules (the branch title's key in commit messages, no `#` issue links, no `FIXME` comments),
and — only when `delegate.reviewerLogin` is set — the reviewer login. `spawn_task` has **no**
reviewer parameter: the login travels in the prompt and is applied with `requested_reviewers` /
`gh pr edit --add-reviewer`. Empty means no reviewer is requested and no login is ever resolved
with `gh api user`.

**Acceptance criteria come from the issue, or not at all.** `delegate.acField` names the tracker
field that holds them; with it unset, the description's `## AC` / `## Acceptance criteria` section
is read instead. The criteria render as bullets under an `Acceptance criteria` line, and when
neither source yields one the block is omitted — the engine never invents a criterion.
`delegate.promptRules` appends repository conventions as extra constraint bullets, verbatim and in
order, one bullet per entry; empty by default, so a host's rules live in its config and never in
the engine. A shape:

```json
"promptRules": [
  "Edit only the source locale file; regenerate it instead of hand-editing generated code.",
  "Never push or publish localization strings; a human does that after approval."
]
```

**The gate runs before the spawn.** The skill reads the open pull requests carrying each key and the
non-terminal tasks this run recorded, and `delegate-plan --gate` answers `blocked` for an open PR
and `needs-decision` for a recorded task — never a spawn. A task it cannot tie to a key is reported
once for the run as the **attribution gap**, with its `initiator`. A `deduplicated: true` answer is
judged by `delegate-spawn`: a retry only when it returns the task this run recorded, a
`needs-decision` otherwise.

**The branch follows one scheme.** `<prefix>/<KEY>-<slug>[-v<N>]`: `feature` for a task or a
feature, `bugfix` for a defect, 2–5 lower-case English words in the slug, and `-vN` (`N >= 2`) only
for a later attempt whose earlier branch has a closed PR or none. `delegate.branchPrefix` (`"auto"`
by default) picks the prefix; `""` opts out and keeps the `KEY-slug` name. The engine plans the
name, the bot numbers the attempt, and `delegate-closeout --branch` checks the result: a head
outside the scheme, or one carrying another slug, is `needs-decision` and is **never** sent back —
`continue_task` inherits the branch, so there is nothing a resend could fix. The title is
mechanical (`title_fix`, checked against `pr_title.py` for the Jira pattern and ASCII-only rule)
and is corrected with `gh pr edit --title`.

**`idempotency_key` is per issue** (`<KEY>:agent`), because it is active-scoped per API client: one
key shared by two issues would collapse them into a single task. A deliberate second run of a
finished issue appends the date.

**The close-out sends work back.** `delegate-closeout --reviewer <login>` reports `gaps` — no pull
request, a draft pull request, an empty body, and the configured login missing from `pr.json`'s
`reviewers` list (the logins the skill read with `gh pr view --json reviewRequests`). An unconfigured
reviewer produces no gap and no `gh api user` call: `delegate.reviewerLogin` is the only source,
and empty means nobody was asked for. Before a task's PR is judged, the skill marks a finished draft
PR ready with `gh pr ready` and verifies `isDraft` is false; after a send-back lands it re-requests
the configured reviewer through `POST repos/<repo>/pulls/<n>/requested_reviewers`. `send_back`
follows the gaps. The skill then calls `continue_task(task_id, prompt)` with the gap verbatim, so
the same branch and pull request update. A task whose completion gate stayed red **with** a pull
request is `completed` with `gate_failed` set: the pull request is the artifact and the gate is a
separate finding.

**The body is checked against the repository, not against a prose ideal.** The skill reads the
target repository's pull-request template — `.github/PULL_REQUEST_TEMPLATE.md`, its directory
variant, or the root file; `gh api repos/<owner>/<repo>/contents/... --jq .content` when the
repository is not in the workspace — writes it to a file and passes `--template`. With a template,
the body must carry its headings in its order and may not keep an `<!-- … -->` placeholder; without
one, a short body passes and the report says the repository has none (`pr_template: false`). The
body's language is `language.pr`, passed as `--language`: a `ru` body must carry Cyrillic, an `en`
body must not, and any other configured language is not guessed at. `pr.json`'s `assignees` must be
empty — a reviewer is requested, an assignee never is. Each failing check is a gap, named verbatim
in the send-back prompt, re-checked afterwards, and reported even when it gets fixed.

**Nobody is grouped.** Artel deliberately does not implement a `grouping: single` mode: one task,
one branch and one pull request per ticket is the invariant the history depends on. A request to
implement several keys at once is still one task per key.

**The 8-hex marker is a decision, never a resend.** The service generates `task_marker`; a coder
branch can carry its 8-hex tail although the scheme forbids it. `continue_task` cannot rename a
branch, so `delegate-closeout` reports that branch as `needs-decision`: never a resend, never a trim
and never a close. Once a human closes the pull request, a later run takes the next `-vN`.

**The idempotency key has a residual risk.** `idempotency_key` is active-scoped per API client: it
protects a retry from this client and does not guarantee a stop when another client already runs a
task for the same key. The pre-spawn gate narrows that gap only for the tasks this run can see; the
batch-wide attribution gap names the others.

## Returning a task to a human

A task the reviewer cannot judge without substantially understanding it — or whose requirements
have to be clarified first — is cheaper for a person to do than for the bot. It leaves the bot's
queue in one motion: the pull request is closed unmerged with the reason written out, the reason is
left on the ticket, the ticket goes back to its queue status, and its labels say a human owns it.
`/artel-bratishka-return-to-human` performs all four; nothing here merges, and no branch is deleted.

**Hand back instead of asking again.** Three `/agent` rounds that only moved the symptom, a
finding whose fix is a design decision the bot cannot make, or a requirement that has to be
clarified before any code can be right: each one is this hand-back, not a fourth round. The duty
skills propose it at that point — the board when a queue entry has gone round that often, the fix
skill before composing another comment — and the person decides.

**The reason is the artifact.** The run refuses without one (`reason_required`): the close message
has to carry the sentence the process asks for — *a human should do this task, not the bot,
because …* — and a silent close is exactly what that rule exists to prevent. The reason is the
**clause**, not that whole sentence: the engine supplies the formula, and a reason that opens with
it anyway — *A human should do this task, not the bot, because*, *This task needs to be handled by
a human rather than a bot, because*, or the Russian equivalent — has the formula cut off before
composing. The clause is therefore said once in each comment, and a doubled one is impossible by
construction. The person may write the reason or approve a draft verbatim; a drafted one is shown
for approval, and the plan the skill shows says whether the clause is the person's own or a draft
approved as written.

**One run, two languages.** The close comment on the pull request is always English, like the PR
title. The ticket comment's language is `bratishka.return.commentLanguage`, which defaults to empty
and then follows `language.pr` ([config.md](config.md)). When the two differ the run takes a second
reason, `--reason-file-ticket`, in the ticket comment's language: the engine translates nothing, so
a project with an English pull request and a Russian ticket supplies both clauses, and the plan
names the language of each comment. A ticket language the engine carries no wrapper sentences for
falls back to English with the warning `ticket-language-unsupported`.

**The description is the task, not the solution.** The ticket's description never references the
pull request — no link, no branch name, no "already done in PR" acceptance criterion — because the
task has to stay the source of truth and a pull request is only ever one attempt at it. An
instruction about how to continue, such as "finish the existing PR, do not open a new one", is a
bot request: it belongs in the `/agent` comment ([Requesting a fix](#requesting-a-fix)), never in the
description.

**Guards come before the write.** A pull request that is not open, not authored by `botLogin`, or a
testing PR is refused: a testing PR belongs to `/artel-bratishka-cancel-testing-pr`, and a merged
one is history. A pull request with an `active` or `queued` coder task is refused as `bot-working`,
naming the task, because closing under a live task leaves the bot working on a closed pull request.
Without the dashboard the task state is unknown and the plan says so in `warnings` rather than
passing silently.

**The status is an intent.** `bratishka.return.status` empty resolves `return` from
[tracker-status.md](tracker-status.md)'s aliases; a value is matched exactly and never falls back. A
transition that reads like a rollback comes back `confirm`, two matching statuses are
`needs-decision`, and a done ticket stops so the person decides whether to reopen it. The skill asks
which status this hand-back uses, with the configured one as the default, and passes any other
choice as `--status "<name>"` for that run alone.

**Labels are operations, not a wish.** `bratishka.return.addLabels` (default `["human-only"]`) and
`bratishka.return.removeLabels` (default `[]` — a host names its own bot label) are resolved against
the labels the ticket carries: `add` and `remove` hold only what changes something,
`already_present` and `not_present` hold the no-ops, and empty operations mean the ticket needs no
label write. The same one question covers the labels: the configured lists are the default, and a
change is passed as `--add-label` / `--remove-label`, so removing the bot's work label is a decision
about this hand-back rather than an edit of `.artel/config.json`.

**The engine closes; the skill finishes.** The engine holds no tracker client, so with `--yes` it
closes the pull request and journals the run, and the plan it returns carries the move, the label
operations and the ticket comment — the skill applies those and reports each one. Without `--yes`
the command only prints that plan.

**A dead run is not a stuck run.** The close comment ends with the marker
`<!-- artel:return-to-human -->`. A later run that finds the pull request closed with that marker
answers `closed-by-handback` and only finishes the ticket side, instead of refusing a pull request
the toolkit closed itself.

Outcomes: `ready`, `closed-by-handback`, `not-open`, `wrong-author`, `testing-pr`, `bot-working`,
`invalid`, `needs-decision`. Only the first two continue, and `closed-by-handback` continues with
the ticket writes alone.

## Safety and degradation

- **`--yes` is never the default.** Every destructive step — closing PRs, posting a fix comment,
  acknowledging threads, merging, building the branch, handing a task back — shows its plan and
  asks once. `--yes` exists
  for automation and is an explicit opt-in; `--dry-run` prints the plan and stops.
- **No force-push, ever.** No push to the base branch. The testing PR is never merged. A source PR
  is never edited or force-updated, and the one skill that closes one — the hand-back — closes it
  unmerged with the reason written out, after the person confirmed it.
- **The host checkout is not a workspace.** The testing PR is assembled in a throwaway worktree
  under `.artel/run/bratishka/`; the working checkout is never the build's workspace. A conflict
  leaves the worktree for inspection and stops.
- **The dashboard is optional.** `dashboardUrl` empty or unreachable costs the live-task section
  and task correlation; the PR paths keep working and the report says what was skipped. The
  dashboard is read-only — the toolkit never writes to it.
- **`read:org` is optional.** Without it the team lookups are `unknown`; `qaLogins` is the login
  fallback; `unknown` never becomes approved, and the merge skill names the key to add.
- **Spawn degrades to `manual`.** A `client-api` adapter without its token, or an `mcp` adapter
  without its tools, prints and copies the prompt and opens `/spawn` instead of failing. This
  applies to the ticket work (`/artel-bratishka-delegate`, `/artel-bratishka-request-fix`), not to
  the testing PR: that one is built by the engine whatever the spawn adapter says.
- **`gh` and the adapter are preconditions.** A missing or unauthenticated `gh`, or a
  `vcs.adapter` other than `github-cli`, stops every skill before it writes, naming the fix.
- **A run journal** is appended at `.artel/run/bratishka/<date>/journal.md`: one line per
  destructive engine command (`testing-pr-cancel`, `testing-pr-local`, `return-pr`) with the UTC
  time, the action, the PR numbers it touched and their URLs. A journal write failure never fails
  the command.
- **No reported fact outlives the call that produced it.** A PR number, URL, SHA, check state or
  task id that no command in this run returned is reported as unknown. A guessed PR number
  silently points at a different pull request.
- **A check nobody published is not green.** Zero check runs, a `pending` bucket and a `null` read
  are three different answers, and none of them is a pass.
- **A delegated batch changes the tickets.** Every move is resolved from the transitions the
  tracker just returned, never from a stored identifier, and a key whose move does not resolve is
  left for a human decision instead of being moved anyway. Nothing is spawned before the batch is
  confirmed, and one bad key never cancels the others.

## Sources

- The design note this contract implements — *Bratishka duty toolkit — design*, 2026-11-05,
  approved the same day (kept with the project's planning notes rather than shipped).
- Two observed testing PRs from the host repository the rules were derived in — `#138`
  (2026-11-02) and `#144` (2026-11-03) — and their reviews, merge states and task records. They
  are evidence, not requirements: `#144` fixes the body shape and the strict naming, `#138`
  proves a legacy name must still be detected and cancelled.
