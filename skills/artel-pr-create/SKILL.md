---
name: artel-pr-create
description: "Commit, push, open the pull request with the generated description, and link the tracker — idempotent loop-close"
argument-hint: "[ticket-id]"
---

Parse `$0` into `TICKET_ID`, `TICKET_NUM`, `PHASE_NUM` per `${ARTEL_ROOT}/docs/orchestrator-common.md` §2 and `${ARTEL_ROOT}/docs/ticket-parsing.md` §§1–2. If `$0` is empty, read the first non-empty line of `<specs.dir>/.active_ticket`; if no identifier is available, error with "Error: No ticket specified. Provide a ticket ID as a parameter or set it in <specs.dir>/.active_ticket" and terminate.

**Spec store.** This skill reads and writes spec-trail documents itself. Resolve the store
first: `python3 ${ARTEL_ROOT}/scripts/spec_store.py decision <TICKET_ID>` — `fresh: true`
→ its `store`; otherwise resolve per `${ARTEL_ROOT}/docs/spec-storage.md` §2.1, asking the
user only while no run is active for the ticket. On `kartoteka`, every spec-trail path below is
an address: operate on it as §4.1 (MCP tools) and §4.2 (scripts, by pipe) map each file
operation — never with `read`/`write`/`edit` or a shell file command.

Idempotent by design: re-runs must never duplicate a PR, a commit of nothing, or a tracker comment.

**PR title.** Always English, whatever `language.pr` says: `<TICKET_ID>: <tracker summary
translated to English>`. Translate a summary in another language — never copy it raw, never
transliterate; keep the ticket key, proper nouns, file paths and identifiers verbatim. The title
must pass `check-pr-metadata` (`^[A-Z]+-[0-9]+:? .+` or a `Release v…` title) and contain ASCII
only. Compose it with
`python3 ${ARTEL_ROOT}/scripts/pr_title.py compose --ticket "<TICKET_ID>" --summary "<English summary>"`
(normalises typography, drops non-ASCII, trims to 80 characters) and check it with
`python3 ${ARTEL_ROOT}/scripts/pr_title.py check --title "<title>"` before calling `gh`. Keep the
title under 80 characters. No tracker summary available → the ASCII branch tail, composed by
`pr_title.py compose --ticket "<TICKET_ID>" --branch "<branch>"`; never the raw branch name with
its `feature/` prefix.

### 1. Pre-flight

- Identity check, per adapter (`${ARTEL_ROOT}/docs/config.md`): `vcs.adapter: "github-cli"` → `gh auth status`; `vcs.adapter: "bitbucket-mcp"` → `<vcs.mcpToolPrefix>bitbucket_whoami`. Same for `tracker.adapter`: `"jira-mcp"` → `<tracker.mcpToolPrefix>jira_whoami`; `"github-issues"` → `gh auth status` (same check as the VCS one above when both are `github-cli`/`github-issues` — don't run it twice); `"none"` → nothing to check. Any configured adapter's check failing → write the intended actions (commit subject, branch, PR title, tracker key) to `<specs.dir>/<TICKET_ID>/pr-pending.md`, report, stop. Never fabricate.
- Commit identity check (optional): when `vcs.commitEmailPattern` is set, run `git config --get user.email`; an empty value or one not matching the regex stops here with the pattern and the current value, after writing `pr-pending.md` as above. Never change git config yourself.
- `git branch --show-current` — on the default branch (determine it the same way `${ARTEL_ROOT}/agents/artel-reviewer.md`'s standalone mode does: `git symbolic-ref refs/remotes/origin/HEAD`, or ask if ambiguous) → error out: `pr-create` never commits to the default branch.
- `git fetch origin <default>` (same default-branch resolution as above; no other git mutations) — freshens the local `origin/<default>` ref before any range computation, so a stale ref can't leak merged-in default-branch history into §5's tracker-key scrape.

### 2. Description

`<specs.dir>/<TICKET_ID>/pr-description.md` missing (kartoteka path: `spec_store.py exists …` exits 3) → invoke the `artel-pr-description` skill with `$0` first.

### 3. Commit & push

- **Image sweep (kartoteka path).** First run `python3 ${ARTEL_ROOT}/scripts/spec_store.py image sync <TICKET_ID> --author artel:pr-create` (`${ARTEL_ROOT}/docs/spec-storage.md` §4.6). Exit `5`, or `failed` entries, never stop this skill: put `image-sync: <n> left local — <first error line>` (spec-storage.md §5.6) in the report and go on — those images stay untracked. Exit `2` with kind `unrecoverable` never stops it either, but put its whole message, not a first line, in the report (spec-storage.md §5.6).
- `git status --porcelain` clean → skip the commit (idempotent re-run), else stage the ticket's changed files explicitly (never `git add -A` on `.artel/**` or `<specs.dir>/**` unless they are the ticket's own artifacts; on the kartoteka path `<specs.dir>/<TICKET_ID>/` holds only evidence text, and staging never takes an image from it — `git add -- <the ticket's changed files> '<specs.dir>/<TICKET_ID>' ':(exclude,icase,glob)<specs.dir>/<TICKET_ID>/**/*.png' ':(exclude,icase,glob)<specs.dir>/<TICKET_ID>/**/*.jpg' ':(exclude,icase,glob)<specs.dir>/<TICKET_ID>/**/*.jpeg' ':(exclude,icase,glob)<specs.dir>/<TICKET_ID>/**/*.gif' ':(exclude,icase,glob)<specs.dir>/<TICKET_ID>/**/*.webp'`, leaving `'<specs.dir>/<TICKET_ID>'` out when that folder neither exists nor has tracked files) and commit: conventional message carrying the ticket in the subject (`<type>: <TICKET_ID> - <summary>`), subject line only, no trailers, no `#` anywhere in the message (no `#123` or `(#123)` issue links), following the host repo's own commit-message conventions — `language.docs`/`language.pr` (`${ARTEL_ROOT}/docs/config.md`) govern spec-trail artifacts and the PR body, never commit messages. Nothing staged (`git diff --cached --quiet` exits 0 — only images a failed sweep left untracked had changed) → skip the commit.
- Push: `git push -u origin <branch>`. Never any `--force` variant. Rejected non-fast-forward → stop and report (the user reconciles; force-push is never an option).

### 4. PR (idempotency check first)

Branch on `vcs.adapter`:

- **`"github-cli"`**: `gh pr list --head <branch> --state open --json url,number,body` in the host repo. Compose `TITLE` via `pr_title.py compose` and validate it with `pr_title.py check` before any `gh` call. **Existing open PR** → do not create: report its URL; if `pr-description.md`'s content differs from the PR body, update the PR directly — files path: `doc=$(python3 ${ARTEL_ROOT}/scripts/spec_store.py body < <specs.dir>/<TICKET_ID>/pr-description.md) && printf '%s\n' "$doc" | gh pr edit <number> --body-file -`; kartoteka path: `set -o pipefail; doc=$(python3 ${ARTEL_ROOT}/scripts/spec_store.py get <specs.dir>/<TICKET_ID>/pr-description.md | python3 ${ARTEL_ROOT}/scripts/spec_store.py body) && printf '%s\n' "$doc" | gh pr edit <number> --body-file -`; compare the filtered body with the PR body by piping both through `shasum` rather than reading the document here (the `gh` CLI can edit a PR body in place, unlike the Bitbucket adapter below). Then read `gh pr view <number> --json isDraft,title`: if `isDraft` is true run `gh pr ready <number>`; if the title fails `pr_title.py check`, update it with `gh pr edit <number> --title "<TITLE>"` and report the change.
  Else create it — files path: `doc=$(python3 ${ARTEL_ROOT}/scripts/spec_store.py body < <specs.dir>/<TICKET_ID>/pr-description.md) && printf '%s\n' "$doc" | gh pr create --base <default> --head <branch> --title "<TITLE>" --body-file -`; kartoteka path: `set -o pipefail; doc=$(python3 ${ARTEL_ROOT}/scripts/spec_store.py get <specs.dir>/<TICKET_ID>/pr-description.md | python3 ${ARTEL_ROOT}/scripts/spec_store.py body) && printf '%s\n' "$doc" | gh pr create --base <default> --head <branch> --title "<TITLE>" --body-file -` — where `<TITLE>` is `pr_title.py compose --ticket <TICKET_ID> --summary "<tracker summary translated to English>" --branch <branch>` (the helper falls back to the ASCII branch tail when no tracker summary is available).
  After create or update, read the PR back (`gh pr view <number> --json title,isDraft`), confirm the title passes `pr_title.py check` and `isDraft` is false, then request/re-request reviewers: when `vcs.reviewers` is non-empty run `gh api -X POST repos/<owner>/<repo>/pulls/<number>/requested_reviewers -f reviewers[]=<login>` for each login (or `gh pr edit <number> --add-reviewer <login>`), then confirm via `gh pr view <number> --json reviewRequests`; when it is empty, leave reviewer assignment to the host's CODEOWNERS and report that none was requested.
- **`"bitbucket-mcp"`**: derive `projectKey`/`repositorySlug` from `git remote get-url origin` (Bitbucket Server clone-URL shape: `.../<projectKey>/<repositorySlug>.git`) — do not hardcode them. If the remote is missing or its URL doesn't match the expected shape, stop and ask. Call `<vcs.mcpToolPrefix>bitbucket_list_my_prs` with `role: AUTHOR`, then match entries on BOTH `fromRef.displayId` == current branch AND `fromRef.repository.slug` == `repositorySlug` — the tool is a cross-repo dashboard with no projectKey/repositorySlug params and also returns PRs where the user is only a reviewer, so branch name alone is not a safe filter. **Existing open PR** → do not create: report its URL, and if `pr-description.md` changed since the PR was opened, post the refreshed description — its body only, read with `spec_store.py body` as below — as a PR comment (`<vcs.mcpToolPrefix>bitbucket_create_pr_comment`, prefixed `Updated description:`) — this adapter has no PR-update tool.
  Else `<vcs.mcpToolPrefix>bitbucket_create_pr` (`projectKey`, `repositorySlug`): source = current branch, target = default branch, title = `<TICKET_ID>: <tracker summary translated to English>` (fallback: branch name), description = `pr-description.md`'s body without its header: files path `python3 ${ARTEL_ROOT}/scripts/spec_store.py body < <path>`, kartoteka path `set -o pipefail; python3 ${ARTEL_ROOT}/scripts/spec_store.py get <path> | python3 ${ARTEL_ROOT}/scripts/spec_store.py body` (the MCP call needs the text anyway).

### 5. Tracker link

Branch on `tracker.adapter`:

- **`"jira-mcp"`**: primary key sources: `TICKET_ID` (resolved in the preamble) and the branch name. Additionally scrape commits unique to this branch — `git log origin/<default>..HEAD --oneline` (pattern `<ticket.projectKey>-\d+`, case-insensitive), never the full `<base>..HEAD` range — so a key that exists only in merged-in `origin/<default>` history (not in this restricted range) is never commented. For each key found (usually one): `<tracker.mcpToolPrefix>jira_get_issue` to confirm it exists, then `<tracker.mcpToolPrefix>jira_add_comment` with the PR URL — unless an identical comment already exists (check the latest comments first). **Never** transition the ticket's status.
- **`"github-issues"`**: same key-scrape (`<ticket.projectKey>-\d+`, or the bare issue number if the host's issue references don't carry the project key); `gh issue view <TICKET_NUM> --json comments` to confirm it exists and check for a duplicate, then `gh issue comment <TICKET_NUM> --body "<PR URL>"` unless an identical comment already exists.
- **`"none"`**: report `skipped (no tracker)`.

### 6. Report

`PR_OPENED: <url>` (or `PR_EXISTS: <url>`), commit hash, tracker keys commented, anything skipped,
the PR state (`ready` / `draft promoted`), reviewer request outcome (`requested: <logins>` or
`none configured`), title-check outcome, and the sweep's `image-sync:` line when it left images
local.
