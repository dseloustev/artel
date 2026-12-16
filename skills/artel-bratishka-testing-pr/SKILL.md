---
name: artel-bratishka-testing-pr
description: "Use when the Bratishka duty reviewer wants today's testing pull request built — selects the source PRs that have code review but not QA approval, shows the plan, then has the engine build the branch, run the host's verification, push it and open the PR with the exact planned title and body; finally reads the PR back and reports it. The PR is never created by a bot task, never renamed and never merged."
argument-hint: "[--dry-run] [--yes]"
---

# Build today's testing PR

Adapted from ai-plugins plugins/flutter (wallet-bratishka-daily-testing-pr, v0.3.0).

The daily QA vehicle: one PR bundling the source PRs that have code review but not QA
approval. It lives one day, and the next duty reviewer closes it
(`${ARTEL_ROOT}/docs/bratishka-duty.md`, `## Testing PR`).

**The engine opens it.** `${ARTEL_ROOT}/scripts/bratishka.py testing-pr-local` assembles the branch
in a throwaway worktree under `.artel/run/bratishka/`, merges the source heads, runs the host's
verification commands, pushes, and opens the PR with the planned title and body. No bot task is
involved, and that is deliberate: a coder agent carries naming rules of its own, and one that
requires a ticket-key prefix — with its own value when it is given none — rewrites the title to
satisfy it, because its completion gate refuses to end on a red check. The title is a duty
contract, not an agent's guess, so the agent never gets to write it.

Every engine call prints one envelope. Exit `2` is a configuration or environment error: print
`error.message` and stop.

## Prerequisites

Prove each with one call; nothing starts on a guess.

1. **`vcs.adapter` is `github-cli`** and `gh auth status` passes — every read and the PR itself go
   through `gh` (`${ARTEL_ROOT}/docs/config.md`, adapter identity checks). A failure stops the run
   naming the account or the adapter value.
2. **A git checkout of `bratishka.repo`** — the build runs `git fetch`, `git worktree`,
   `git merge` and `git push` in this checkout. Push access is needed **only** when the engine
   builds here: an executor with no `git`, no network or no push credentials gets
   `error.kind: no_git` and delegates the mechanical merge and push (step 2), so the run never
   ends in a silent dead end.
3. **The configuration parses** — the engine's exit `2` is that check; print `error.message` and
   stop.

## 1. Plan

```bash
python3 ${ARTEL_ROOT}/scripts/bratishka.py testing-pr-plan --json
```

`data.tasks` are the selected source PRs; `data.title`, `data.branch`, `data.base_ref`,
`data.base_sha` and `data.repo` are the plan; `data.excluded` lists every PR the plan considered
and dropped, with the reason — `draft`, `testing PR`, `title matched excludeTitlePatterns`,
`no human code approval`, `QA already approved` or `review state unreadable (teams.codeReview)`.

- `data.tasks` empty → say that no source PR is ready (code-reviewed and not QA-approved), show
  the excluded list, and stop — unless today's PR exists: then continue to step 2, which adopts
  and verifies it. A dropped PR is never silent.
- Show a short table: ticket, PR number and head branch per source PR, with its **Notes for QA**
  (`data.tasks[].notes`) and **Platforms to test** (`data.tasks[].platforms`); then the planned
  title, branch, base ref and base sha. Show the excluded list beside it, one line per PR with the
  reason that dropped it.
- `data.qa_team_unreadable` true → say explicitly, per affected candidate, that its **QA state is
  unknown** (the QA team could not be read and no `qaLogins` fallback is configured), and name the
  missing `read:org` permission. The PR stays a candidate, but its QA state is not "not approved".
- Today's testing PR or branch already existing is **not** a refusal: read
  `python3 ${ARTEL_ROOT}/scripts/bratishka.py status --json --offline` for a `testing_prs` entry
  dated today, say it exists, and continue — the build adopts it (step 2). One PR per day, and it
  is never a second one.
- `--dry-run` → print the plan and the calls this run would take, then stop: nothing is built.
- Unless `--yes`, ask with the `question` tool — **Build today's testing PR?** — options
  **Build it** / **Cancel**. On **Cancel**, or with no answer, stop: nothing was written.
  `--yes` is the person's explicit consent; never add it on your own.

Keep the confirmed set — every `data.tasks[].number` — frozen for step 2; the approval means that
set and no other.

## 2. Build, push and open the PR

Pass the confirmed set as `--include`, so a PR the person did not approve cannot join:

```bash
python3 ${ARTEL_ROOT}/scripts/bratishka.py testing-pr-local --yes --json \
  --include <confirmed-n>,<confirmed-n>
```

The engine merges each head with a merge commit, runs `verify.commands` in the worktree, pushes the
branch and opens the PR with `data.title` and `data.branch` exactly as planned. Read the answer:

- `data.adopted` true — today's PR already existed, so nothing was built, merged or renamed. Compare
  `data.checks` (title, head branch, base ref) and `data.head_sha_matches` (absent when `git` could
  not read the remote) against the plan, show the existing PR, and continue at step 3. A `mismatch`
  entry is a naming defect: report the field and the value it carries.
- `error.kind: no_git` — this executor cannot build or push (no `git`, no network, no push
  credentials). Stop nothing: `error.delegate` is a ready-made mechanical task. When
  `bratishka.spawn.adapter` is `manual` or the task surface is unreachable, report **fallback not
  configured** and stop. Otherwise spawn one `coder` task with `error.delegate`'s prompt,
  `idempotency_key`, `preset`, `task_kind`, `repo_url` and `base_ref` (no `head_ref`). The prompt
  is only the mechanical part — create the planned branch from the plan's base sha, one
  `git merge --no-ff` per confirmed head as-is, one `git push -u` — with these constraints verbatim:
  no PR creation, no push to the base or a source branch, no conflict resolution, no commit other
  than the merge commits, no rebase/squash/force. Never compose a prompt of your own. Then verify
  the reported branch head SHA against the remote, and open the PR from this skill:
  `python3 ${ARTEL_ROOT}/scripts/bratishka.py testing-pr-open --include <confirmed> --head-sha
  <verified-sha> --merge-note <line> --verify <line> --json`. A task whose status is `failed` only
  because it was forbidden to open the PR is reported as such and judged by that verified SHA;
  a conflict or branch protection is reported verbatim, never resolved.
- `error.kind: changed_plan` — nothing was built. Say which confirmed PRs left or joined
  (`error.left` / `error.joined`) and ask again with the new `error.selected` set; continue only
  with an explicitly re-confirmed set.
- `error.kind: conflict` — nothing was pushed and the worktree is kept for inspection
  (`error.worktree`). Name the conflicting PRs and files and stop; never resolve a conflict by
  hand.
- `error.kind: verification_failed` — nothing was pushed. Name the failing command and its output
  and stop; a red local run means a red PR. With `--allow-red-verify` the engine reports the red
  command in `## Local verification` and still opens the PR — pass it only when the person asked
  to bundle a known-red set.
- `error.kind: history_dirty` — the branch carries a non-merge commit or the wrong number of merge
  commits. Nothing was pushed and the worktree is kept. Name the commits and stop; never repair the
  history (no rebase, squash, reset or force-push).
- `error.kind: worktree_dirty` — a verification command changed files, so the branch content and
  the verified content differ. Nothing was pushed. Name the files; the change belongs to a source
  PR, never to the testing branch.
- `error.kind: already_exists` — the branch is on `origin` with no readable PR. Nothing was
  built or pushed. Report the branch and the kept worktree and stop; never rebuild it.
- Success → `data.pr_url`, `data.title`, `data.branch`, `data.merge_notes`, `data.verification`,
  `data.source_checks`.

These are the only places the PR is created. Never open a second one, never rebuild the branch, and
never assemble it by hand in the working checkout.

## 3. Verify the PR before reporting it

```bash
python3 ${ARTEL_ROOT}/scripts/bratishka.py testing-pr-verify --json
```

`data.pr` is today's testing PR, matched by the planned title or branch; `data.checks` are its own
check runs. Compare it with the plan, field by field:

- `data.pr.title` is exactly `data.title` (`Testing dd-mm-yy`), and `data.pr.head` exactly
  `data.branch` (`feature/testing-dd-mm-yy`).
- `data.pr.base_ref` is the plan's `data.base_ref`, and `data.pr.head_sha` is the commit this run
  pushed.
- A PR that disagrees on any field is a **naming defect**: report the field that disagreed and the
  value it carries. Never rename it, never rebuild it, never start another path.
- `data.checks` is reported as observed. `[]` means no check run is published yet — say "no check
  runs published yet", never "green" and never "no CI". A `fail` or `cancel` bucket is a failure,
  named with its check; `pending` is still running. `null` means the read failed or there is no
  PR: say the checks are unknown, and never fill the gap from the source PRs' checks (those belong
  in the body's `## CI status of source PRs`).
- `data.pr` null → the create call returned a URL the read cannot find. Report that the PR is not
  readable now, with the URL the build returned, and name the failed read; do not invent a number
  and do not build again.

Report its `number`, `title`, `url`, head branch and head SHA from this read.

## 4. Keep the metadata fixed

- The title and the branch are exactly the engine's rendered values from `testingPr.titleTemplate`,
  `testingPr.branchTemplate` and the optional `testingPr.ticketKey`. Nothing else is added in front
  of them: no other ticket key, no repository name, no date-format change. With `ticketKey` set the
  rendered title starts with that key (`AW-1 Testing 03-11-26`) and the branch carries it after its
  path prefix (`feature/AW-1-testing-03-11-26`).
- A repository whose metadata check requires a ticket-key prefix rejects a bare `Testing …` title.
  Set `bratishka.testingPr.ticketKey` to a real Jira key in `.artel/config.json` to make the title
  and branch pass `check-pr-metadata`; with the key unset the check is **cosmetic** here because the
  testing PR is never merged. Report the rejected check and keep the title. Never rename the PR to
  make a check pass, and never rebuild it under another name.
- `Branch up-to-date check` is an aggregator: it stays pending until the other checks finish and
  reports the same failures. Never re-run it manually; name the concrete failed workflow checks in
  the report.
- When a rejected check actually blocks the duty, say so and let the person and the repository's
  owners decide. It is never a licence to change the title.
- Never create an empty commit, a reformat, or a "re-run checks" commit to retrigger CI. A re-run
  of a concrete failed workflow goes through `gh run rerun <run-id>`; when that is not possible,
  report the failing check as-is.

## 5. Leave everything else untouched

Do not merge the testing PR. Do not push to the base branch or to a source branch. Do not edit,
close, rebase or force-update a source PR. Do not create a branch or a PR by hand.

## 6. Report

Return the URL from this run's read-back, the title, the head branch and head SHA, the bundled
source PRs, the verification results and every check observed. Say what you saw: how many checks
are published, which passed, which failed, which are still running. Zero published check runs means
"not started yet" — not "green".

**One CI line per bundled source PR**, with the state observed **on that PR** — from
`data.source_checks` of the build (or `gh pr checks <n> --repo <repo>` when it is absent). Never
infer a source PR's state from the testing PR's checks, and never call an empty check list green.

Before sending the report, re-read every claim in it: each SHA, PR number and link must correspond
to a call in this run. Anything that no call backs is reported as unknown.

## Hard rules

- NEVER let a bot task create the testing PR: the engine opens it, with the planned title.
- NEVER add a ticket key beyond the configured `bratishka.testingPr.ticketKey`, add a repository
  name or any other prefix to the title or branch, or change the date format.
- NEVER rename, rebuild or re-open the testing PR to satisfy a check: report the rejected check and
  keep the metadata.
- NEVER create a second testing PR: one per day, and today's title, branch or PR ends the run.
- NEVER merge the testing PR, push to the base branch or a source branch, or edit, close, rebase or
  force-update a source PR.
- NEVER add `--yes` on your own; it is the person's explicit consent, and `--dry-run` starts
  nothing.
- NEVER report a PR link, number or SHA that no call in this run returned.
- NEVER call a PR green while a check failed or is pending, and never call an empty check list
  green.
- NEVER bundle a PR outside the confirmed set.
- NEVER drop a considered PR without its reason: show `data.excluded`, and say per candidate when
  its QA state is unknown.
- NEVER rebuild or rename today's PR: adopt it, verify it, report it.
- NEVER let the `no_git` fallback's task create the PR, push to the base or a source branch,
  resolve a conflict, make any non-merge commit, or rebase/squash/force — and never open the PR
  before its branch head SHA is verified against the remote.

## Common mistakes

| Mistake | Fix |
| --- | --- |
| Adding a ticket key so the metadata check goes green | That is the bug, not the fix: the title is fixed, the check is reported |
| Renaming the PR to pass a check | Report the rejection; the one-day PR is never merged |
| Treating the metadata check as a blocker for the duty | It is cosmetic here; say so, and let the owners decide |
| Creating today's PR again after a failed build | `status --offline` and `git ls-remote` first; one PR per day |
| Reading the title from the plan instead of the envelope | Compare `data.pr` with `data.title` / `data.branch`; a mismatch is a defect |
| Declaring "CI is running" with zero check runs | "No check runs published yet" — pending, not green |
| Filling in the PR number from the neighbouring one | Only `data.pr.number` from this read |
| Building the branch by hand in the working checkout | The engine builds in a throwaway worktree; never assemble it by hand |
| Using the stale plan after the set changed | Stop, re-ask, and continue only with the re-confirmed set |
