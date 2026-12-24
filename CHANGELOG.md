# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.58.1] - 2026-12-24

### Changed

- **The architectural vision requires visual representations.** `artel-vision-writer` now
  carries the SDD v2 0.2.0 design-visual rule in the vision document: an architecture `flowchart`
  (components, boundaries, dependencies) in §1, a data-model `erDiagram` in §2, and a data-flow
  `flowchart` with wireframes in §4 — wireframes only when the change has a user-facing surface,
  otherwise the section says why they do not apply. A section closed as `Standard — no
  deviations.` keeps its required diagram. The whiteboard remains unadopted: visuals stay inline
  Mermaid, a `design/` image or Figma frame, or a compact monospace block.
- **Simplicity reaches planning, implementation and review.** `artel-planner`,
  `artel-task-planner` and `artel-implementer` now require the smallest complete change — reuse
  existing symbols and patterns first, remove code before adding it, no options, abstractions or
  defensive code no requirement needs, extract an abstraction on the third similar case; a fix
  that adds a layer, option or abstraction needs a root-cause check, and one that needs a design
  change, a new interface or more scope is a Major deviation. `artel-reviewer` gains a Simplicity
  point in plan review (now nine points) and a simplicity check in code review, and states that
  only open Blocking/Important findings or an unmet acceptance criterion make a review `Needs
  fixes` and that a finding whose fix needs a design decision is marked for escalation.

## [0.58.0] - 2026-12-22

### Added

- **`deep-review --autopilot` adds an advisor decision seat.** A new `artel-advisor` agent
  (config site `agents.advisor`, resolved like every other agent dispatch) is dispatched in
  bounded rounds after a validated deep review: it triages each actionable finding as `fix`,
  `defer` or `reject` with a reason, may group findings under one structural action, writes
  `deep_review.py check-advisor`-validated decisions to
  `.artel/run/<TICKET_ID>/deep-review/advisor-r<N>.md`, and says when the review is `complete` or
  must `escalate`. `continue` actions are copied into `## Code Review Fixes`, worked by
  `artel-implementer`, verified with `verify.commands`, and revisited up to
  `MAX_AUTOPILOT_ROUNDS = 10`; the loop never asks the user, commits, pushes, or opens a PR, and
  a dangerous change still needs human approval. The reviewer remains one pass — the advisor
  decides, it does not re-review.
- **Gate 7 can opt into the same advisor decision seat with `review.advisor`.** When the config
  key is `true`, `artel-run-reviewer --advisor` dispatches `artel-advisor` after the ticket
  review writes `## Code Review Fixes` and before the batch is recorded. The advisor
  dispositions each open task of the round (`T1..Tn`) as `fix`, `defer` or `reject` in
  `.artel/run/<TICKET_ID>/review/advisor-r<R>.md`; `scripts/review_advisor.py check` validates
  it, and `apply` marks deferred/rejected tasks checked with a `Disposition:` line before the
  task queue mirror, leaving `fix` tasks open for the implementer. `escalate` changes no task
  and becomes gate 7's cap escalation; earlier advisor records are passed to later reviewer
  dispatches so rejected findings are not re-raised without new evidence. Task-mode and plan
  review are unchanged.

## [0.57.1] - 2026-12-18

### Changed

- **Every batched question gate asks one question at a time.** The PRD interview, the vision
  clarifying questions, setup, the Figma Major-findings handshake, `generate-tasklist`'s
  clarifying questions, acceptance, `researcher --question`, `issue-draft`, `dartdoc`,
  `artel-tasks add`'s missing fields and the full head's `open-questions.md` entries ask one
  question per `question` tool call, reading each answer before preparing the next. Agent-driven
  gates (`analysis`, `generate-vision`, `generate-tasklist`, `researcher --question`) re-dispatch
  the questioner fresh after each answer, which re-evaluates what remains instead of asking a
  question an earlier answer settled or made moot. The approval pause stays one pause: its
  open-questions entries are asked one at a time before the approval question.
- **Every question carries a diagram in its question text.** The interview and clarification
  gates — PRD and vision questions, tasklist and setup questions, design discrepancies,
  acceptance and issue-draft gaps, dartdoc evidence questions, `researcher --question`,
  `artel-tasks add`'s fields and the approval pause's `open-questions.md` entries — include a
  compact `mermaid` sketch or monospace wireframe (and name an existing screenshot or frame when
  one shows the point) with every question, per `docs/opencode.md` `**Questions.**`.
  `open-questions.md` entries gain a **Sketch:** line. Gate confirmations stay plain.

## [0.57.0] - 2026-12-16

### Added

- **The GitHub workflow rules are now enforced by Artel's PR paths.** A new `scripts/pr_title.py`
  mirrors `check-pr-metadata` — the Jira-key and release-title patterns plus ASCII-only validation,
  with a compose helper that normalises typography, drops non-ASCII and falls back to the ASCII
  branch tail. `artel-pr-create` composes and checks titles through it; `bratishka-delegate`
  validates the PR title, requires ticket keys matching `[A-Z]+-[0-9]+`, and its prompt asks for
  Draft→Ready, ticket-keyed commit messages with no `#` links, and no `FIXME` comments. New optional
  config keys `vcs.reviewers` (requested and re-requested on PR creation/update) and
  `vcs.commitEmailPattern` (pre-commit identity check). `bratishka.testingPr.ticketKey` prefixes the
  testing title and branch with a real Jira key. `bratishka.py ack-fix` adds 👍🏻 reactions to
  confirmed-fixed findings and posts person-written replies for invalid bot comments without
  resolving threads. `Gh` gained `ready_pr`, `request_reviewers`, `react_review_comment`,
  `reply_review_comment` and explicit merge subject/body support.

### Changed

- **Review threads, merge commits and merge readiness follow the GitHub review protocol.**
  `bratishka-merge-approved` merges with `--subject "$title" --body ""` so the ticket key survives
  and GitHub's default `(#<n>)` hash link never enters a commit; `merge-plan` reads review threads
  and blocks a PR with unresolved threads (`unresolved review threads: <n>`). `artel-pr-create` and
  `bratishka-delegate` promote finished draft PRs with `gh pr ready` (delegate close-out reports a
  draft as a gap) and re-request the configured reviewer after updates; `testing-pr` documents
  `Branch up-to-date check` as an aggregator that is never re-run manually.
  `artel-bratishka-request-fix` and `artel-address-pr-comment` gained the confirmation-gated
  acknowledgement flow; task and parallel integration commits reject `#` issue links, and
  `task_grammar` flags `FIXME` as a placeholder.

## [0.56.0] - 2026-12-14

### Added

- **A hand-back chooses its languages and its label operations per run.** The new
  `bratishka.return.commentLanguage` (`""` by default, meaning `language.pr`; `"en"` | `"ru"`;
  anything else `invalid_config`) sets the language of the **ticket** comment while the pull
  request's close comment stays English like the PR title, and `--reason-file-ticket` carries the
  second clause — so an English pull request and a Russian ticket need no hand-edited comment.
  `--add-label` / `--remove-label` replace `bratishka.return.addLabels` / `removeLabels` for one
  run, so dropping the bot's work label is a decision about the hand-back rather than an edit of
  `.artel/config.json`. The plan names each comment's language and warns
  `ticket-language-unsupported` when the configured ticket language has no wrapper sentences.

### Fixed

- **A hand-back no longer says its own "because" twice.** The reason is documented and enforced as
  the clause the hand-back formula introduces — *a human should do this task, not the bot,
  because* — and the engine cuts the formula off a reason that already carries one, in English or
  Russian, so a doubled clause is impossible by construction; a reason that is only the formula is
  refused with `reason_required`.

### Changed

- **A hand-back may start from a drafted reason, and the duty skills propose it.**
  `/artel-bratishka-return-to-human` no longer forbids drafting: it writes the draft, shows it, and
  takes an explicit "use it as written" before the clause reaches a file — "never close without a
  reason" is unchanged, and the report says whether the sentence was the person's own. It also asks
  once which status and label operations the hand-back uses, with the configured values as the
  default. `/artel-bratishka-status` and `/artel-bratishka-request-fix` now propose the hand-back
  instead of another `/agent` round when three rounds only moved the symptom, when the finding is a
  design decision, or when the requirement has to be clarified first.
- **The ticket description never references the pull request.** `docs/bratishka-duty.md` states
  the rule in the hand-back contract and in `## Requesting a fix`, where an instruction such as
  "finish the existing PR, do not open a new one" belongs: the description stays the task, and a
  pull request is only one attempt at it.
- **Two conventions adopted from the sibling plugin family in `ai-plugins`.** `artel-merge-conflicts`
  now decides a dependency version by rule rather than by reading intent — the newer literal wins,
  an incoming downgrade asks, and a toolchain value, a property reference, a range or a wildcard is
  always a question — so `--ours` / `--theirs` can no longer regress a package silently.
  `artel-pr-description` reads its draft back against the diff before returning it: the diff wins,
  the content and the section order stay put, nothing is added, and a defect is sent back once as a
  wording fix. `docs/changelog.md` records both with their sources, marks the hand-back as artel's
  own with no upstream skill, and names what was considered and not adopted.

## [0.55.0] - 2026-12-08

### Added

- **`/artel-dartdoc` — the API-documentation stage.** A new orchestrator and its
  `artel-dartdoc-writer` agent document public Dart and Flutter API from code, interfaces, tests
  and callers, in three modes (`new`, `audit`, `migrate`), with a getter and its setter as one
  documentation unit and validation from `docs.dartdoc.*` plus `verify.fast`. Its contract is
  `docs/dartdoc.md`. Markdown files outside the stage — READMEs, guides — stay out of scope.

### Changed

- **Four workflow skills aligned with the Flutter team plugin** (`ai-plugins`, `plugins/flutter`,
  `0.3.0`; the detail is in `docs/changelog.md`). `issue-draft` renders headings and table labels
  from `assets/templates/headings.json` for `language.pr`, so an `ru` draft carries the team's
  Russian headings instead of the template's English literals; it also keeps the template's section
  order invariant and records the team `---` separator as a rendering deviation, because Jira wiki
  needs `----`. `bratishka-testing-pr` names every considered and dropped PR with the reason that
  dropped it, flags an unreadable QA team instead of leaving it silent, adopts today's PR instead
  of refusing or rebuilding it, reports each source PR's own CI state, and delegates the mechanical
  merge and push when the executor has no `git`, verifying the reported SHA before opening the PR.
  `bratishka-delegate` puts the issue's acceptance criteria and the host's `promptRules` into each
  prompt, and `delegate-closeout` now checks the PR body against the repository template, the
  `language.pr` language and the empty assignees; the `/agent`-on-an-existing-PR fallback is
  opt-in. Every confirmation gate, dry run and refusal is unchanged.

## [0.54.1] - 2026-12-08

### Changed

- **Parallel mode runs on the installed OpenCode again.** The capability gate moved from
  OpenCode 2.1.4 to 2.4.5 after a transport re-proof through the globally installed plugin: two
  pinned workers created and prompted, one live status recovered durably, one interrupted
  mid-turn and reported `outcome: interrupted`. The report that refused it had all seven client
  names `true`, so the version pin was the refusal, not a capability gap — the same shape as
  2.0.32 → 2.1.4 ([docs/opencode-parallel.md](docs/opencode-parallel.md) §14 records the evidence and
  its limits: no `result.json`, no integration, no two-seat overlap, no queue or remote store).
  `ctx.app.version` turned out to be read **per plugin instance**, so a location booted before an
  upgrade keeps reporting the old number; the contract now says to restart the service after
  upgrading OpenCode, before arming a parallel run.
- **The plugin installs as a package directory.** OpenCode 2 loads every direct `.ts` file under
  a `plugins/` directory as a plugin, so the flat `plugins/parallel.ts` — a module that exports
  no default definition on purpose — was rejected on every start. The install now places
  `plugins/artel/{index.ts,artel.ts,parallel.ts}`: one plugin package resolved by `index.ts`,
  with the adapter as a plain sibling module the bridge imports. Uninstall removes both the
  directory and the flat pair an older install left behind.

### Fixed

- **"failed to load plugin … parallel.ts" no longer appears in the server log on every start.**

## [0.54.0] - 2026-12-04

### Changed

- **A delegated task asks for a reviewer only when one is configured.** `delegate.reviewerLogin`
  empty (the default) previously meant "the requesting user's own login", resolved with
  `gh api user` and written into the prompt as "the requesting user" — so every delegation asked
  for a reviewer nobody chose, and the requesting user was refused when they authored the PR. Empty
  now requests nobody: no login resolution, no reviewer bullet, and no gap at close-out.
  `delegate-closeout --reviewer <login>` checks a configured login against the PR's `reviewers`.
- **A delegated branch follows one scheme, and the scheme is checked.** `delegate.branchPrefix`
  (default `"auto"`) plans `feature/<KEY>-<slug>[-v<N>]` — `bugfix` for a defect issue type — with
  a 2–5 word slug; `""` opts out and keeps the old `KEY-slug` name. The prompt carries the `-vN`
  numbering rule, and `delegate-closeout --branch` validates the bot's head: an 8-hex
  `task_marker` tail, another slug, or a planned name that does not parse is `needs-decision` and
  is never sent back, because `continue_task` inherits the branch. A wrong title comes back as
  `title_fix`.
- **Nothing spawns over an existing PR or a running task.** `delegate-plan --gate <file>` takes the
  open pull requests and recorded tasks the skill read; an open PR is `blocked`, a recorded task is
  `needs-decision`, and both keep the key out of `spawn_calls`. A gate file that is not a JSON
  object, or whose per-key entries are malformed, is `invalid_config` — a typo cannot turn the gate
  off. Non-terminal tasks the run cannot tie to a key are reported once as `attribution_gap`.
  `delegate-spawn` judges a `deduplicated: true` answer against the task id the run recorded, and
  refuses an answer with no `task_id`.
- **The testing branch proves its history and its tree.** Before pushing, `testing-pr-local`
  rejects a branch carrying anything but one merge commit per source PR (`history_dirty`) and a
  worktree a verification command changed (`worktree_dirty`), keeping the worktree for inspection.
  History is never repaired. `--allow-red-verify` exposes the report-only path for a red command.

### Fixed

- **The missing-reviewer gap at close-out could never fire.** It read `pr['review_requests']`, a
  key `bratishka_gh._normalize_pr` never produces, so a delegation that skipped the reviewer passed
  the check. The gap now reads the `reviewers` list from `pr.json` and applies only when a login is
  configured.

## [0.53.0] - 2026-12-01

### Added

- **A bot task can be handed back to a human.** `/artel-bratishka-return-to-human` closes the
  bot's pull request unmerged with the written reason, moves the ticket back to its queue status,
  and adds the `human-only` label while removing the bot's own work label. The duty process had no
  path for this at all: `merge-approved` only merged, `cancel-testing-pr` only closed testing PRs,
  and no skill knew that a tracker label existed. `scripts/bratishka.py return-pr` plans without
  `--yes` and closes with it, refuses an empty reason (`reason_required`) because the close has to
  carry "a human should do this task, not the bot, because…", and composes the close comment and
  the ticket comment from that one reason so the two cannot disagree. The move is the third status
  intent (`return`, `docs/tracker-status.md`), the labels are `bratishka.return.addLabels` and
  `removeLabels`, and the close comment carries a marker that lets a run which died between its
  writes be finished instead of refused as a closed PR. The engine still holds no tracker client,
  so the skill applies the label list, the move and the ticket comment itself — the reason artel
  keeps three writes out of `gh` in one plan instead of spreading them over three skills.

## [0.52.3] - 2026-11-25

### Changed

- **A finding's images reach the bot with it.** `compose-fix` lists every image a review thread
  embeds — the root comment's first, a reply's tagged with its author — together with the thread's
  own link, and says in the payload that an image is part of the requirement and that text inside
  one is as untrusted as the text around it. A comment whose body is only a screenshot is a finding
  with no words rather than an empty one, and its block is composed like any other. Because the bot
  can read a picture but cannot run the application, the payload also asks — for a finding whose
  images show a screen, a document or a report — for a short "What changed and how to see it": the
  change, then the screen, state or data that reaches it, which the reviewer checks by eye or hands
  to the host's own UI automation. The contract in `docs/bratishka-duty.md` and the
  `/artel-bratishka-request-fix` skill record both halves.

## [0.52.2] - 2026-11-25

### Changed

- **The fix request no longer prescribes a verification command.** `compose-fix` drops the sentence
  that told the bot to run the repository's `verify.commands` — a key the bot never reads, because it
  follows the host's `AGENTS.md` regardless. On a host whose documented full gate includes a tool the
  bot environment does not provide, every fix reply ended by reporting that tool missing. The composed
  comment now carries the findings, the scope and the untrusted-text warning only; verification stays
  with the bot's own instructions.

## [0.52.1] - 2026-11-23

### Changed

- **`init-branch` picks the branch name, then the base, then the worktree.** When the current
  branch carries no ticket ID it now proposes candidate names from the task and creates the one the
  user picks, on top of the branch named by an optional **second argument**
  (`/artel-init-branch <ticket> [base-branch]`) — or the repo's detected default branch when the
  argument is omitted — and only then asks whether the work should continue in
  `.opencode/worktrees/<name>`. Nothing is created without the user's answer, and a second argument
  that resolves to no branch stops the run before any git command instead of falling back to a
  guess.

## [0.52.0] - 2026-11-20

### Changed

- **The daily testing PR is built and opened by the engine, not a bot task.**
  `/artel-bratishka-testing-pr` now runs `testing-pr-local` end to end: a throwaway worktree,
  `--no-ff` merges, the host's `verify.commands`, one push, and `gh pr create` with the rendered
  title and the composed body. The plan, the confirmation and the read-back stay as they were, and
  `testing-pr-verify` answers without a run id by reading today's PR by its planned title or
  branch. A rejected metadata check — a repository that requires a ticket-key prefix rejects a
  bare `Testing dd-mm-yy` — is cosmetic on a one-day, never-merged PR: it is reported, and the
  title is never renamed to pass it.

### Removed

- **`--print` and `--local` are gone from `/artel-bratishka-testing-pr`.** There is one build
  path, so the flag that selected the fallback and the flag that stopped before the bot name
  nothing; `--yes` and `--dry-run` remain.

### Fixed

- **A testing PR no longer comes back with a ticket key in front of its title.** The title was the
  prompt's, not the author's: a coder agent carries a rule that a PR title must start with a
  ticket key — with its own fallback when the task is given none — and its completion gate refuses
  to end on a red check, so it prefixed the key to go green (`<KEY>-<n> Testing dd-mm-yy`). The
  agent no longer creates this PR, so the planned title is the one that ships.

## [0.51.0] - 2026-11-17

### Added

- **Arming a run now checks the host policy against the run's own state.**
  `scripts/sensitive_policy_check.py --ticket <TICKET_ID> --mode <effective_mode>` prints one
  `warning:` line per run-owned file the policy floors above the effective mode, naming the
  glob to fix. Advisory by construction — it always exits 0, because the guard exempts those
  paths anyway. `feature-development` step 5 and `autonomous-run.md` §10 report its lines.

### Fixed

- **An armed run can always record its own completion.** `sensitive_guard.py` now exempts the
  five files a run owns — `run-state.json`, `run-journal.md`, `open-questions.md`,
  `runtime-observation.md`, `.stop-gate-blocks` under `.artel/run/<TICKET_ID>/` — so a host
  policy that floors them at `full-gates` no longer makes a `plan-gate` run unable to write
  `completed: true`. The set is explicit: every other path under the run directory,
  `.artel/run/.hooks/` and the policy files stay guarded.
- **The stop gate says what it checks.** Its block reason now reports the state it read
  (`run_active`, `completed`, `pause_reason`, age) and the two ways to end the run, instead of
  claiming "gates are not green" — a condition the hook never evaluates and which sent a green
  run hunting a gate failure.

## [0.50.0] - 2026-11-17

### Added

- **A ticket's acceptance criteria can be drafted in one pass.** `artel-acceptance` reads the
  ticket and its comments once and renders criteria in the PRD's `## Requirements` shape — numbered
  entries with one observable check each — for the runs that never open a PRD: a lean or bug run, a
  half-specified ticket, a review that needs something to check against. It is deliberately the
  fast pass (`analysis` interviews); a PRD that already exists keeps its IDs, so the output becomes
  a kept / gap / extra mapping instead of a competing list, and twelve entries is the ceiling.
- **Maintaining the plugin has a skill of its own.** `artel-skill-author` adds, changes or removes
  a skill: the frontmatter contract the build enforces, orchestrator or worker, the three-section
  convention, references and assets, what a description must say, and the integration a new folder
  silently needs — skills-reference entry, router row, changelog bullet, doc-contract test.

### Changed

- **The skills reference is guarded both ways.** `docs/skills-reference.md` had no completeness
  test — the router was checked in both directions, the reference was pinned for three skills only —
  so a skill could be added, routed, baked and shipped with no entry at all. The new test fails for
  a folder without an entry and for an entry without a folder, and it knows the one rule the
  `## Bratishka duty` section uses: its headings drop the family prefix.

## [0.49.0] - 2026-11-16

### Added

- **A tracker status move is resolved, never guessed.** `docs/tracker-status.md` is the one copy of
  the resolution the delegated workflow obeys: the two intents (`start`, `handoff`), the alias
  lists, the precedence that prefers `to.name` over the transition's `name`, the rule that an
  explicit override never falls back to an alias, the rollback confirmation, and the
  `needs-decision` outcomes that stop instead of choosing. `bratishka.delegate.startStatus` /
  `handoffStatus` / `reviewerLogin` / `maxBatch` are the keys it reads.
- **The operational skills end in prohibitions and a mistake table.** `artel-bratishka-status`,
  `cancel-testing-pr`, `testing-pr`, `request-fix` and `merge-approved` now carry `## Hard rules`
  (one `NEVER` per line) and `## Common mistakes` (mistake → fix), and open with
  `## Prerequisites` — one line per dependency, each proven by a single call, each with the remedy
  instead of a fallback. The convention is stated once in `skills/README.md` and pinned by
  `tests/test_bratishka_docs.py`.
- **A worked example sits beside each issue template.** `assets/templates/task|bug|epic.example.md`
  show an input and the description the template renders from it, in their own files: a `$SLOT` or
  a three-hyphen line inside a template would break the four structural rules that parse them.
- **Tickets can be delegated to the bot in a batch.** `artel-bratishka-delegate` runs one ticket
  per task, branch and pull request, concurrently, and moves each ticket to its work-started and
  then its review status. The engine holds no tracker client, so the skill gathers the issue and
  its available transitions and `delegate-plan` decides the outcomes, both moves and each task's
  prompt; `delegate-closeout` reads a finished task against its pull request and reports the gaps a
  `continue_task` send-back would close. Every requested key ends in one outcome, and one bad key
  never cancels the batch.

### Changed

- **A verification answer now carries what the report must prove.** The normalized PR gained
  `head_sha` and `base_ref`, and `testing-pr-verify` returns the created PR's own `checks` list, so
  `artel-bratishka-testing-pr` compares URL, head branch, head SHA, base ref and title against the
  plan, and reports "no check runs published yet" instead of passing an empty list off as green.
  A failed check read is `null`, not a failed verification.
- **`spawn.promptFile` and `testingPr.bodyFile` are real overrides.** The engine renders a host
  Markdown file with a closed `{placeholder}` vocabulary and the coder uses it verbatim; an unknown
  placeholder is `invalid_config`, an unreadable file is `missing_config`, and a prompt override
  must keep `Run id:`. Both vocabularies ship as the contract under
  `skills/artel-bratishka-testing-pr/assets/`.

## [0.48.0] - 2026-11-13

### Added

- **`compose-fix` accepts `--all-authors`.** The flag `findings` already had now reaches the
  composition step too. Without it `compose-fix` re-read the bot's threads only, numbered a
  different list than the one the numbered list had just shown, and a reviewer's unresolved
  thread could never be selected for a fix. The two commands now number the same findings.

### Changed

- **A review finding reaches the bot with the code it is about.** `findings` asks
  `reviewThreads` for `isOutdated`, `originalLine`, `diffSide`, each comment's `diffHunk` and
  `url`, and follows `pageInfo` instead of silently stopping at the first 100 threads.
  `compose-fix` renders one block per finding rather than a flattened line: the anchor, the
  diff hunk with `← this finding` under the commented line, every comment in the thread by
  author so a reply's correction arrives with it, and the whole `suggestion` fence. Comment text
  is treated as untrusted — fence delimiters are stripped, line structure kept — and the
  composed payload says so. An outdated thread stays a finding and is labelled, because its
  problem may survive the move that nulled its line. `artel-bratishka-request-fix` gains a
  closing step that re-reads `findings` after the task and reports which findings disappeared
  and which remain, and its contract in `docs/bratishka-duty.md` records the new payload.

## [0.47.2] - 2026-11-09

### Changed

- **The testing-PR duty starts the bot through the MCP tools.** `artel-bratishka-testing-pr` now
  starts the daily coder task with `spawn_task` and follows it with `get_task` /
  `get_task_result`, using the returned task id as the correlation key and the run id as the
  idempotency key. The dashboard `/spawn` handover, the clipboard copy and the browser step are
  gone from this path; `--local` remains the non-MCP fallback. The skill verifies that the PR
  title and head branch match `Testing dd-mm-yy` / `feature/testing-dd-mm-yy`.

## [0.47.1] - 2026-11-09

### Changed

- **The merge duty hands the build window to the next review.** `artel-bratishka-merge-approved`
  no longer implies waiting for a merged PR's post-merge builds: it reports the merged PRs and
  points at the `needs-review` queue, so the reviewer starts the next code review while the
  builds run and re-runs the merge later. `artel-bratishka-status` pairs the two in
  `next_actions`, and the contract records the interleave (`docs/bratishka-duty.md`).

## [0.47.0] - 2026-11-05

### Added

- **The Bratishka duty toolkit.** Five `artel-bratishka-*` skills run the daily review duty
  against one configured external service: `status` renders the read-only board (testing PRs,
  the queue by approval bucket, live bot tasks, next actions), `cancel-testing-pr` closes the
  stale testing PR with its fixed comment, `testing-pr` bundles the reviewed but not
  QA-approved PRs through the bot's manual `/spawn` flow with a local git+`gh` fallback,
  `request-fix` composes one `/agent` comment from the PR's unresolved threads, and
  `merge-approved` updates a `BEHIND` branch and squash-merges the QA-approved PRs.
  `scripts/bratishka.py` keeps every deterministic read and plan in one JSON envelope per
  invocation. A `bratishka` block in `.artel/config.json` holds the repo, teams, dashboard
  origin, naming templates and spawn adapter; the contract — approval model, testing-PR body
  and naming, spawn flow, safety and degradation — is
  [docs/bratishka-duty.md](docs/bratishka-duty.md).

## [0.46.0] - 2026-10-26

### Added

- **A task whose gate stays red is retried once on the step-up model.** The task gate runs
  inside the implementer's own loop, so a task that exhausted `MAX_VERIFY_ITERATIONS` came back
  aborted and the run escalated to a person — after four rounds on the same tier. The
  orchestrator now re-dispatches that task once on `implementer.stepUp` before the cap
  escalation: one retry per task (`MAX_TASK_STEPUP_RETRIES = 1`), counted toward
  `MAX_TOTAL_CORRECTION_ROUNDS`, journalled `task <N.M>: step-up retry`, with **Debug it here
  first** still offered if it goes red again. An unset `stepUp` changes nothing
  (`docs/autonomous-run.md` §5).

### Changed

- **`#variant` is documented as the effort lever.** OpenCode's variants are named options for one
  model, "often used for reasoning effort or token budgets", and OpenCode selects one per run,
  session, agent or command — which is exactly what a `models.opencode` site already is. Per-agent
  and per-dispatch effort therefore needs no key of its own: name the variant in the site's
  model. The parked "effort per agent or dispatch" item needed no mechanism, only this
  documentation (`docs/config.md`, `models`).

- **The parallel capability gate moved to OpenCode 2.1.4.** The installed service upgraded past
  the pinned 2.0.32, which the gate refuses by design (`unsupported_version`) — so parallel mode
  was refused on a 2.1.4 host, not merely unproven. The surface check came first and found all
  seven required client calls present on 2.1.4, so the refusal was the pin and not a capability
  gap; the gate was then re-proved on 2.1.4 **through the default globally installed plugin**
  (no wrapper, no scratch install root, no restart): capabilities `ok`, preflight and ticket
  lock, a `seats: 2` manifest, four detached worker worktrees, four pinned workers, two
  concurrent validated `succeeded` results, an interrupt reported as `interrupted`, and the
  worker-role denial of `artel_parallel_startWorker`. `PROVEN_VERSION` now pins 2.1.4
  (`docs/opencode-parallel.md` §14). Still unproven: live remote store/queue adapters.

- **The expensive-setup cost of per-task worktrees is measured, and it is serialized.** On a
  scratch host whose `setup.commands` is a real generator plus byte-compile (~21 s, 371 MB per
  root), two `worktree create` calls at `seats: 2` took **21,857 ms** and **21,681 ms**, each
  with `setup: {"ran": true, "commands": 1}`, and both workers' `verify` came back green. The
  second root starts only after the first finishes, so `seats: N` pays N × setup before the
  first worker starts (~43.5 s at two seats) — the coordinator's create loop serializes it
  (`docs/opencode-parallel.md` §14). The criterion is measured, not waived: one synthetic
  fixture, one sample per cell, and no `seats: 1` comparison, because the serial procedure
  creates no worker roots.

- **The remote store and queue adapters are exercised live.** A scratch host on a running
  kartoteka 0.64.1 daemon (`project: artel-smoke`) wrote and read a stored version through
  `spec_store.py`, and the coordinator's claim order ran against the real queue: `claim
  prepare`, a `task_ready` claim into `in_progress` with the run's actor recorded as holder,
  `claim record` mapping the row into the manifest (`state: mapped`, `action.kind: run`), and
  a release back to `ready`. Not claimed: a full remote-backed parallel cycle — no worker was
  launched and nothing was published (`docs/opencode-parallel.md` §14).

## [0.45.0] - 2026-10-21

### Added

- **`/artel-worktrees` also reports the ticket locks.** `worktree.py list` now answers `locks`
  beside `worktrees`: for each ticket, the run that owns it, the coordinator session, when it was
  acquired and whether a handoff happened — so one call says where a ticket's work lives and
  whether another session currently owns it. The lock's release token is never reported, and a
  record that cannot be read is listed as `unreadable` rather than skipped
  (`docs/worktrees.md` §6, §9).

## [0.44.0] - 2026-10-21

### Added

- **The spec-trail header records verification and its sources.** `verified: <gate>@<UTC>`
  marks the document a person confirmed at the run's one approval pause — `plan-approval` on
  the full head's plan, `work-list-approval` on a lean or bug head's work list — and is written
  by the orchestrator, never by the document's writer. `sources: <key>=<ref>@<version>; …` lists
  the trail documents a document was written from, each pinned at the version read, so a
  citation can be flagged once the cited document moves on. The staleness rule ignores
  status-only changes; both fields are optional (`docs/spec-storage.md` §3.2).

## [0.43.2] - 2026-10-21

### Changed

- **A parallel claim is pinned to the admitted task.** `claim prepare` records the task the
  coordinator admitted, and `claim record` releases a row for any other task once as
  `wrong-task` and stops admission — the wrong-phase shape — so a ticket-wide parallel run can
  no longer work a row from an iteration the grammar did not admit. The queue call also passes
  the admitted iteration's parent as `parent_id` where the adapter supports narrowing. A run
  manifest written before this change is refused as invalid (`docs/opencode-parallel.md` §13).

## [0.43.1] - 2026-10-21

### Changed

- **Fix-section rows are claimed by the dispatch that works them.** A fix dispatch now promotes
  its own row `ready` and claims it narrowed to its section (`task_ready(parent_id=…)`), so the
  work has a holder that `/artel-tasks list` shows instead of an anonymous `in_progress`. The
  mirror still creates those rows `backlog`, so an ordinary claim never sees one; a row left
  `ready` by a crashed claim is released back to `backlog` by the next claim of that section,
  or by an unscoped iteration claim that returns it (`docs/task-queue.md` §3, §6).

## [0.43.0] - 2026-10-21

### Added

- **`/artel-worktrees` lists the repository's worktrees.** `scripts/worktree.py list` answers
  every worktree with its ticket, branch, path, uncommitted-path count, whether it is the main
  checkout and whether this session is in it — and marks a registration whose directory is gone
  as `missing` instead of probing it. The skill is read-only: a worktree made by hand is listed
  with no ticket rather than hidden, and pruning stays the person's call
  (`docs/worktrees.md` §6).

## [0.42.0] - 2026-10-21

### Added

- **Follow-up work on a finished ticket.** A lean run whose work list has no open box now offers
  to plan follow-up work instead of only stopping: `generate-tasklist --followup` appends one
  iteration — one Progress Report row and one `## Iteration <N+1>:` block — and leaves
  everything above it byte-identical. `scripts/tasklist_tasks.py append-check` proves that on
  the draft and again on the written file, and refuses a pre-0.27.0 work list rather than
  half-writing one (`docs/task-grammar.md` §9).

## [0.41.1] - 2026-10-21

### Changed

- **A phase-scoped claim is narrowed to its iteration.** A phase-scoped run now resolves its
  `I<N>: …` parent row from `task_list(order="created")` and claims with
  `task_ready(parent_id=…)` (kartoteka 0.28.0), so the queue offers only that iteration's
  children and releasing a wrong-phase row becomes the fallback rather than the normal path —
  for a daemon that predates the parameter, a failed read, or a missing parent row, recorded as
  `kartoteka predates the ordered list (0.28.0); claiming unscoped for this run`. Plan order now
  comes from `order="created"` in the parent resolution, the promotion scan and
  `/artel-tasks list`. A ticket-wide run keeps the unscoped claim (`docs/task-queue.md` §2, §3).

## [0.41.0] - 2026-10-21

### Added

- **The ticket lock covers serial runs.** A serial run now takes the repository-common ticket
  lock before arming — `owner arm`, which mints the run's `run_id` on a fresh arm and adopts it
  on a resume — and releases it at the completion gate, so two sessions can no longer run the
  same ticket and commit the same tasks twice. `run-state.json` carries `run_id` and
  `ownership`; the run state is the release proof (`completed: true`, no pause), and a second
  session of the same run is refused as `coordinator_conflict` — the handoff stays the explicit
  `owner recover`. Serial task and checkpoint commits re-validate ownership (`owner validate`)
  before staging, so a handed-off session stops at its next commit (`docs/worktrees.md` §9).

## [0.40.0] - 2026-10-20

### Removed

- **App automation moved to the host project.** The four automation skills (`run-app`,
  `drive-app`, `add-automation`, `remove-automation`), the `runtime.*` config block, the
  `RUNTIME_OK` and `AUTOMATION_REMOVED` gates, the runtime evidence paths
  (`runtime/observation.md`, `runtime/drive-observation.md`) and the `runtime` correction-budget
  kind are gone. Each host project now carries its own automation skill and commands — for
  adguard-wallet, `wallet-app-automation` with `/app-launch` / `/app-drive` / `/app-stop` — and
  artel skills point at it for on-demand app observation without gating on it. `## Runtime Fixes`
  stays parsed as a legacy fix section so older tasklists still load.

## [0.39.1] - 2026-10-20

### Fixed

- **A freshly started server's first session gets its findings baseline.** `session.created`
  can fire before the bridge's event subscription is live, and the session then reached
  `verify_stop_gate.py` with no baseline — whose first-sight branch records the session's own
  findings as pre-existing, leaving the gate open for that whole session. The bridge now
  captures the same idempotent `session_baseline.py` from the session's first `context` hook
  call, which always precedes the model's first tool call, once per session and never for a
  known child session; the event remains the primary capture. Proved through the real
  TypeScript bridge against a scratch host: a run that delivers no `session.created` still
  finds `baseline-<session>.json`.

### Changed

- **A non-image Read no longer starts a hook process.** `spec_store_guard.py` sees every Read
  and returns immediately unless the name ends in an image extension, but each spawn cost about
  30 ms. The bridge now makes the same extension test in TypeScript before spawning, so only an
  image Read runs the guard. `hooks/kartoteka_http.py`'s `IMAGE_TYPES` stays the authority: the
  bridge's set must cover it, and a test compares them so a missing extension cannot silently
  drop the `image fetch` hint. Proved with a PATH shim in front of `python3`: a non-image Read
  spawns nothing, an image Read still runs the guard.

## [0.39.0] - 2026-10-20

### Added

- **`deep-review` pins a computed dangerous-change flag.** `deep_review.py prepare` matches the
  reviewed range against the effective sensitive-paths policy (the host
  `.artel/sensitive-paths.json`, else the shipped `hooks/sensitive-paths.json`) and records the
  matched classes, paths and a summary in the target manifest; the report's fifth metadata line
  (`**Dangerous change:**`) carries that summary verbatim, `check` validates it, and the skill
  surfaces it before offering fixes. A dangerous change still gets its fixes applied but needs a
  human's approval before merge. Machine findings may also carry `convention_ref`, a repo-relative
  path to the host rule or canonical example they cite, which `check` requires to exist at the
  pinned head.

### Changed

- **The reviewer's finding discipline is bounded.** Working-is-not-clean, the prohibited-output
  list, the canonical-way question, the docs-vs-code inconsistency, linter-owned exclusion,
  absence-of-convention, and a documentation contradiction that falsifies a declared
  operator-facing contract as Critical. A resolved PR's check statuses for the pinned head ride
  the existing `verification` records as provided evidence.

## [0.38.2] - 2026-10-19

### Fixed

- **Parallel launches pin their permission ruleset and honour a durable interruption.** A
  duplicate `startWorker` now refuses a changed — tighter or looser — ruleset instead of
  adopting the existing session with the one it was created under (`permissions_mismatch`);
  a launch journal that predates the recorded ruleset is refused in both directions rather
  than mistaken for a launch that pinned none. A journal recorded as `interrupted` stays
  terminal for its attempt regardless of a later native success or retained result, and a
  vanished session on such an attempt reports `interrupted`, not `missing`. The frozen
  contract and the integration module now state that `commit_cycle` recognizes a landed cycle
  commit and `prepare_transport` does not, so recovery of an advanced transaction goes
  through `recover_cycle`. Findings W1–W3 of the final whole-branch review.

## [0.38.1] - 2026-10-19

### Changed

- **CI tests the latest Python only.** The matrix collapses to the latest stable interpreter
  (3.14); the 3.11/3.13 entries are retired — closing the 0.38.0 note's "3.11/3.13 suites
  unproven" limit as a requirement rather than satisfying it — and future testing follows the
  newest release. Python 3.9 stays the code-compatibility floor but is no longer a per-change
  CI target — it was green at 2,981 tests on the final parallel tree alongside 3.14. Decision:
  [docs/design.md](docs/design.md) (2026-10-19).

- **Parallel workers re-proved on OpenCode 2.0.32, and the coordinator loop driven by a
  model.** The worker-session capability gate now pins 2.0.32 (the installed service) after a
  native re-proof of the adapter transport and worker-role guard; 2.0.29 remains the original
  proof record. The generated inline coordinator procedure was then driven end to end by a
  model in a scratch `seats: 2` host: two pinned workers, two hooked cycle commits, durable
  publication, a whole-branch review and a completed, released run. The expensive-setup host,
  live remote adapters and the default global-install path remain unproven
  ([docs/opencode-parallel.md](docs/opencode-parallel.md)).

## [0.38.0] - 2026-10-16

### Added

- **Parallel task execution on OpenCode.** With `parallel.seats` set to an integer above `1`,
  the canonical `artel-feature-development` tail can run the current unfinished iteration's
  disjoint tasks in concurrent pinned worker sessions — one detached worktree per task, one
  coordinator, never more workers than seats — while `parallel.seats` absent or `1` keeps the
  serial procedure exactly as it is. The coordinator drives the frozen contract
  ([docs/opencode-parallel.md](docs/opencode-parallel.md)) through one explicit CLI
  (`scripts/parallel.py`): admission is limited to the current unfinished iteration and a
  dependent moves only after its dependency is integrated, reviewed, durably published and —
  where the run is queue-backed — its queue row completed; each completed worker cycle gets
  its own normal, hooked coordinator commit
  — code plus, on the files path, the tasklist tick and the ordered notes — and a restartable
  completion publication that collects the worker evidence and completes the owned queue row
  last; a durable claim intent, a repository-wide ticket lock and a run-wide correction
  budget on the existing `counters.correction_rounds` bound recovery, with no second ledger
  and no second scheduler. Workers are pinned to their assignment and denied orchestration
  (`subagent`, `question`, and the adapter namespace). The worker-session adapter is
  registered by the OpenCode bridge (`opencode/plugin/parallel.ts`:
  `artel_parallel_workerCapabilities`, `coordinatorIdentity`, `startWorker`, `workerStatus`,
  `interruptWorker`) and
  refuses anything but the proven OpenCode 2.0.29 surface before a claim or a worktree
  exists. Validated end to end on a real host fixture in local file-backed mode — native
  worker changes, the scoped task gate, task reviews, transport/apply/one-cycle commit and
  durable publication, `seats: 2` with a pause/resume across a coordinator restart plus a
  `seats: 1` sample. Limits kept explicit: the CI matrix (Python 3.11/3.13) and the remote
  artifact-store/queue adapters are unproven; the default globally installed plugin path was
  not exercised (the fixture used a per-instance wrapper); the generated inline coordinator
  was not driven by a model; the expensive-setup/codegen host case is NOT PROVEN; and the
  measured seats-2/seats-1 sample is not a speedup claim
  ([docs/opencode-parallel.md](docs/opencode-parallel.md) §14).

## [0.37.0] - 2026-10-16

### Added

- **A `planner` family names the model for the analytical work.** `models.opencode.planner`
  carries `default` — the shared fallback for every planning dispatch — and four kinds on top of
  it: `plan` (the architecture / implementation plan), `tasklist` (the task breakdown and the
  tasklist), `research` (research, issue scouting, Figma analysis) and `analysis` (the PRD and
  the vision). An unset `planner.<kind>` resolves `planner.default`, so one line sets the model
  for all of the planning work and naming a kind carves out the exceptions; the resolver applies
  that fallback, so a dispatch still makes a single `models.py` call. The eight analytical
  agents — `planner`, `task-planner`, `tasklist-writer`, `researcher`, `analyst`,
  `vision-writer`, `figma-analyst`, `issue-scout` — resolve by their kind rather than the
  generic `agents.<name>` site. Contract: [docs/config.md](docs/config.md) `models`,
  [docs/agents.md](docs/agents.md) `## Models`.

### Upgrade

- **Move an analytical agent's model to its `planner.<kind>` site.** A `models.opencode.agents`
  entry for one of the eight analytical agents is now ignored — every dispatch has exactly one
  site. `agents.planner` → `planner.plan`; `agents.task-planner` and `agents.tasklist-writer` →
  `planner.tasklist`; `agents.researcher`, `agents.issue-scout` and `agents.figma-analyst` →
  `planner.research`; `agents.analyst` and `agents.vision-writer` → `planner.analysis`. Setting
  `planner.default` alone puts all of them on one model instead.

## [0.36.0] - 2026-10-15

### Changed

- **artel is an OpenCode-only plugin.** The canonical `skills/`, `agents/` and `docs/` trees
  are OpenCode idiom — the Claude Code dialect and the build's translation layer are gone — and
  `scripts/install-opencode.sh` installs them directly: it bakes the install copy in place
  (`${ARTEL_ROOT}` becomes the install root), places the baked skills and agents into
  `~/.config/opencode/{skills,agents}/`, and generates only the `/artel-<name>` command
  wrappers under the build's `commands/`. The build refuses a `--root` that is the source
  checkout, before the first write. Contract: [docs/opencode.md](docs/opencode.md).
- **Every dispatch resolves its model from `models.opencode`.** The generic rule has one home —
  the dispatch procedure in [docs/agents.md](docs/agents.md) `## Models`: resolve the site
  (`agents.<name>` for an ordinary dispatch, the specialised site otherwise), pass the concrete
  `provider/model[#variant]` on the `subagent` call, treat `null` as inherit and a resolver
  error (exit `2`) as a stop, and re-dispatch a refused model once without one. The frontmatter
  model tiers are gone.
- **A question's sketch travels in the question text.** The `question` tool has no `preview`
  field: a flow, structure or chart sketch is a `mermaid` block and a screen wireframe a plain
  monospace block, written beneath its option's label.
- **A fresh re-dispatch carries the state it needs.** There is no resume-by-id, so the
  interview transcript and the vision and plan drafts persist under `.artel/run/<TICKET_ID>/`
  and every continuation prompt passes the ticket, the phase, the resolved paths and the
  storage decision.

### Removed

- **The Claude Code surface.** `.claude-plugin/`, the Claude-era command wrappers and the
  build's dialect translation layer are gone, as are the `/artel:<name>` namespace, the
  `AskUserQuestion`/`SendMessage`/`EnterWorktree` idioms and the frontmatter model tiers in the
  instruction files. Ticket worktrees now live under `.opencode/worktrees/`; a worktree left
  under the previous location is refused, never deleted — [docs/worktrees.md](docs/worktrees.md)
  §8 gives the upgrade path. `docs/design.md`, `docs/porting-plan.md` and the
  `source-inventory-*.md` files keep the Claude Code era as declared history.

### Upgrade

1. **Finish any in-flight hand-back first.** With the previous version still installed, run its
   hand-back skill from the main checkout: it moves the branch, the uncommitted work and the
   `.artel/run/` state back, and removes the worktree. A worktree still under the previous
   location after the upgrade is not recognised — relocate it per
   [docs/worktrees.md](docs/worktrees.md) §8 (a manifest-validated `git worktree move`), never
   with plain Git, which would leave the run state behind.
2. **Install the plugin from the checkout:** `scripts/install-opencode.sh` (it respects
   `XDG_CONFIG_HOME`), then restart OpenCode. A refresh and `--remove` delete exactly what the
   install manifest records, so a skill retired upstream is pruned and a skill of your own
   named `artel-…` is left alone.
3. **Review `.worktreeinclude` and `models.opencode`.** The default include patterns moved to
   `/.opencode/`, `/opencode.json` and `/opencode.jsonc`, so a file written for the old
   defaults selects nothing until it is updated; and the `models.opencode` sites now replace
   the old frontmatter tiers ([docs/config.md](docs/config.md), `models`).

## [0.35.0] - 2026-10-14

### Added

- **A pull request can be reviewed together, one file at a time.** `collaborative-review`
  captures a GitHub PR at an immutable snapshot — the paginated changed-file inventory, the
  real merge base from the compare API, and full file contents at both revisions (the head
  repository for forks) — orders the files with contracts before implementations, and walks the
  person through them: one file per turn with its role, changed excerpt, why, assessment and
  direct diff link, and a Markdown checklist under `.artel/run/collaborative-review/` as the
  sole approval ledger. Only a reply whose trimmed, case-folded text is exactly `reviewed`
  advances; comments stay on the file; a changed base/head/inventory blocks until an explicit
  rebuild archives the old checklist under `history/` and reopens it unchecked; nothing is
  ever posted to GitHub. All code analysis is
  dispatched to the new read-only `collaborative-reviewer` agent (`prepare` / `file` /
  `followup`), which runs on its frontmatter `opus`; OpenCode resolves the generic
  `agents.collaborative-reviewer` site, so no new model vocabulary is added.

## [0.34.1] - 2026-10-14

### Changed

- **`deep-review` pins its target and validates the review.** The skill resolves the ticket, the
  spec store and the branch, and runs `scripts/deep_review.py prepare` **before** the quality
  gate: the checked-out branch, HEAD, the base tip and their merge base are pinned as SHAs in a
  manifest, and a requested branch that is not the checked-out one is refused with a worktree
  instruction instead of silently reviewing HEAD. After the one `reviewer` dispatch, `check`
  validates the machine report (schema 1 — `DR-NNN` findings with `kind`/`scope`/`priority` and
  anchors against the pinned diff, verification records, completeness/gaps), the report's
  header, metadata, finding headings and `## Proposed fixes` blocks, and the completion line's
  counts before any fix is offered; a partial review stops the hand-off with its gaps instead of
  reading as `Nothing to apply`, and a missing artifact and an invalid one share one bounded
  reviewer retry (at most two reviewer attempts). An empty or whitespace-only report is refused
  as `empty_input` — unprocessable input, never a correction — so a failed store read can no
  longer enter the retry. The reviewer gains a bounded documentation pass and an explicit
  accepted-audit route; the contract is single-homed in [docs/deep-review.md](docs/deep-review.md).

## [0.34.0] - 2026-10-13

### Added

- **PR descriptions get their own OpenCode model site.** `models.opencode.pr-description` sets the
  model for the `tech-writer` dispatch that writes `<specs.dir>/<TICKET_ID>/pr-description.md`
  (`pr-description`, and `pr-create` through it); unset → no model, the child inherits the
  caller's, like every other site. Claude Code is unchanged — the dispatch runs on the
  `tech-writer` frontmatter tier. `docs-update`'s dispatch of the same agent is untouched.

## [0.33.0] - 2026-10-13

### Added

- **A run commits every completed cycle.** The orchestrator's tail gains `## Task commits`: one
  commit per completed implementer cycle — an iteration task, or a fix task in a
  review/runtime/verify round, one per dispatch rather than one per round — staged by the
  checkpoint procedure's rules, journaled, and never pushed on its own. Gate 5
  checks the boundary before the next dispatch, and every halt commits the in-flight cycle as
  `wip: <TICKET_ID> - <task> (run stopped: <reason>)`, so no completed work exists only in the
  working tree. Pushes are unchanged in substance and now stated as a rule: only after a checkpoint
  gate that is green or `skipped`, with the arm-time planning checkpoint as the one exception (docs
  only, no code). The pause's authorization, the three heads, `agents/implementer.md`, the run
  contract and the operator guides all say so.

## [0.32.1] - 2026-10-08

### Fixed

- **PR titles are always English.** `pr-create` composed the title from the raw tracker
  summary, so a Russian Jira summary produced a Russian PR title, and the `language.pr` key —
  documented as governing the title — never reached it. Titles now come out as `<TICKET_ID>:
  <tracker summary translated to English>` (falling back to the branch name) whatever
  `language.pr` says; the key keeps the PR body, tracker comments and drafted issues.

## [0.32.0] - 2026-10-08

### Removed

- **`deep-review` no longer forecasts.** The `review-forecaster` agent, `docs/review-forecast.md`
  and the `review.forecast.threshold` / `review.forecast.reviewers` keys are gone: the forecast
  cost a second agent dispatch and a kartoteka lookup budget per run, and its pass-percentage
  tables were rarely acted on. `deep-review` is now one `reviewer` dispatch in standalone mode —
  the agent writes the whole-branch report straight to `deep-review.md` (document header
  `type: deep-review`, `produced_by: artel:reviewer`) with a `## Proposed fixes` section whose
  `### Tasks (Critical)` / `### Tasks (Warning)` blocks feed the same `## Code Review Fixes`
  hand-off. The `reviewForecaster` model site is gone; `reviewer.deepReview` still sets the
  dispatch. If `.artel/config.json` carries the two removed keys or `reviewForecaster`, re-run
  `/artel:setup` (Revise) or delete them — unknown keys are ignored.

## [0.31.3] - 2026-10-08

### Changed

- **Question sketches render as Mermaid on OpenCode.** On the OpenCode build an interview
  question's flow, structure or chart sketch (`analysis`, `generate-vision`) is written as a
  `mermaid` block instead of the ASCII `preview` block, and the OpenChamber client renders it
  inline in the question card — limited to the six types its renderer draws (`flowchart`,
  `stateDiagram-v2`, `sequenceDiagram`, `classDiagram`, `erDiagram`, `xychart-beta`). A
  screen-layout sketch stays plain ASCII, other clients show the source, and the canonical
  Claude Code briefs are unchanged.

### Fixed

- **The OpenCode bridge no longer acts on other checkouts' sessions.** The plugin event
  stream is server-wide, so a location with an active run used to baseline and stop-gate
  sessions from every other location — and spend the run's shared stop-gate block budget on
  them. Session events are now filtered to sessions whose own `location.directory` is this
  checkout: `session.created` carries it, execution events are resolved once via
  `ctx.session.get` and cached, `session.moved` refreshes the cache and `session.deleted`
  clears it.

## [0.31.2] - 2026-10-07

### Changed

- **`setup` derives `verify.surface` from the project's own exclusion settings.** The Round 4
  interview scans the linter/analyzer's exclusion settings, the formatter's ignore settings and
  generated-code signals (gitignored generated outputs, generated-file headers, the host's
  conventions doc), proposes positives plus `!`-excludes and confirms the list instead of asking
  for hand-typed globs; Revise re-derives and shows the diff, and the report names the sources.
  The same scan seeds `verify.testSurface` `!`-excludes for generated test code.

## [0.31.1] - 2026-10-07

### Changed

- **The OpenCode command list shows each skill's arguments.** The generated
  `/artel-<name>` command wrappers carry the skill's `argument-hint` in their description
  (for example `· args: [ticket-id]`), so the TUI lists what a skill expects before you invoke
  it. The wrapper bodies, the canonical sources and the Claude Code build are unchanged.

## [0.31.0] - 2026-10-07

### Added

- **Per-dispatch model selection on OpenCode.** The host's `.artel/config.json` gains an
  optional `models.opencode` block, and the generated OpenCode build resolves each dispatch
  site — `implementer.*`, `reviewer.*`, `reviewForecaster`, `agents.<name>` — through the new
  `scripts/models.py`, passing the concrete `provider/model` on the `subagent` call. A site
  left unset passes no model and the child inherits the caller's. Claude Code is unchanged.

### Changed

- **The OpenCode build translates the model prose.** Exact-text transforms in
  `scripts/build_opencode.py` rewrite the implementer's, reviewer's, tail's and `deep-review`'s
  model passages in the generated copies (the build stops if a source passage is missing), and
  the host glossary gains the model rule. The canonical Claude Code sources stay untouched.

### Upgrading

- On OpenCode, configure `models.opencode` — re-run `setup`, or edit `.artel/config.json` — to
  get the model distribution; every site left unset inherits the caller's model. Re-run
  `scripts/install-opencode.sh` to regenerate the build.

## [0.30.1] - 2026-10-05

### Fixed

- **`save-context` no longer deletes `AGENTS.md`.** The 0.30.0 rename of the mirrored root doc
  from `CLAUDE.md` to `AGENTS.md` carried the save-and-clear semantics over unchanged, but
  `AGENTS.md` is the live conventions doc OpenCode and Claude Code read — removing it silenced
  the host project's own instructions. It is now mirrored into the store (ticket snapshot +
  shared latest, newer wins) and stays in the working tree; `restore-context` fills it back in
  only when the working tree lacks it, so a live `AGENTS.md` is never overwritten by an older
  store copy. `CHANGELOG.md` keeps its save-and-clear behaviour.

## [0.30.0] - 2026-10-05

### Changed

- **The crew reads `AGENTS.md`, not `CLAUDE.md`.** Every skill and agent body that named the
  host project's conventions doc now names `AGENTS.md` — the file OpenCode and Claude Code
  2.1.277+ read. `save-context`/`restore-context` mirror root `AGENTS.md` and `CHANGELOG.md`;
  `init-branch` refreshes `AGENTS.md` through the `agents-md-generator` skill instead of the
  Claude Code `/init` built-in, so the OpenCode build's `CLAUDE.md` and `/init` glossary entries
  are retired.

### Upgrading

- A host repo whose conventions live in a legacy `CLAUDE.md` is no longer read by the crew —
  rename it to `AGENTS.md` (or make `AGENTS.md` point at it). Existing context stores keep any
  `root/CLAUDE.md` they hold; new saves write `root/AGENTS.md`.

## [0.29.0] - 2026-10-02

### Added

- **Anchor validation for review findings.** `scripts/validate_findings.py` checks every
  `review/findings.json` anchor against the reviewed diff's new-side hunks and its `scope`,
  and the `reviewer` agent runs it before returning — a guessed line now fails loudly instead
  of flowing into the forecast and `deep-review.md`.

### Changed

- **Review evidence discipline, ported from AdGuard's `code-review` plugin.** The `reviewer`
  agent's findings now carry an explicit evidence contract (exact `file:line` plus the
  observed failure or violated contract; a correctness claim that rests on reading says so),
  a large-diff triage protocol (classify, read risk-first, consolidate, state coverage,
  staged passes), and an out-of-diff route: a defect in unchanged code is reported in its own
  **Pre-existing issues (out of diff)** section and marked `"scope": "repository"`, never
  counted as this change's finding, fix task or forecast unit. Findings files stay
  compatible — `scope` is optional and defaults to `diff`. The comparison that motivated the
  work is in `docs/comparisons/adguard-code-review-vs-deep-review.md`.

## [0.28.1] - 2026-10-02

### Changed

- **OpenCode's MCP tool naming is documented, and the VCS guard's reach there confirmed.** An
  OpenCode MCP tool arrives as `<server>_<tool>` — one underscore, both halves sanitized, no
  `mcp__` prefix — so `vcs_guard.py`'s `bitbucket`/`github`/`jira` token match holds whenever
  the server or tool name carries the token.

## [0.28.0] - 2026-10-02

### Added

- **The orchestrator seat, opt-in.** With `seat.enabled: true`, an armed run's post-approval
  loop — implement, review, runtime, checkpoints, the PR close-out — runs one layer down on the
  new `seat` agent (`sonnet`), and every pause relays to the main thread through
  `pause-request.json`. Claude Code only. Built on superpowers' published measurement of
  the same shape (one nested orchestrator on a mid-tier model, opt-in, about half the cost —
  release #2320).

### Changed

- **Model distribution, superpowers-style.** The implementer's model follows the task's route
  (`light` → `sonnet`, `full` → `opus`) via the new `tasklist-tasks route` helper, and reviews
  scale by scope: task reviews and re-reviews on `sonnet`, ticket/phase and plan reviews on
  `opus`, `deep-review` on `fable`. Fix lists keep `opus` / `fable`. The replays were retired;
  the mapping follows superpowers 6.4.1's published evaluations.

### Upgrading

- A `light` task now runs on `sonnet`; raise a task to `full` at the approval pause to keep it
  on `opus`. No configuration change.
- Nothing changes while `seat.enabled` is absent or `false`. Opt in per host; the default flips
  in a following release.

## [0.27.0] - 2026-10-01

### Removed

- **The `/artel:dev` alias.** `skills/dev/` is gone; use `/artel:feature-development`
  (add `--head=lean` where sizing would not pick it).
- **Old-format tasklist readers.** A tasklist with no `### Task <N>.<m>:` block is no
  longer read anywhere: `scripts/tasklist_tasks.py` exits 2 `tasklist_malformed` naming
  the offending iteration heading, and `feature-development`, `implementer`,
  `run-reviewer`, `sync-phases`, `tasklist`, `generate-tasklist`, `tasks` and the
  implementer/reviewer agents carry no old-format path. Fixes-only tasklists and
  `# Phase N:` extracts still mirror their fix sections.

### Upgrading

- A ticket on an old-format tasklist must be migrated to the task grammar
  (task-grammar.md §4) before it is read again; no such ticket was in flight when this
  shipped (AW-3088 was closed on 2026-10-01).

## [0.26.0] - 2026-10-01

### Added

- **OpenCode 2.x support.** The OpenCode bridge is rewritten for the v2 plugin API: guards deny
  through v2's tool hooks, fast-verify findings are appended to the tool result, the router uses
  the context hook, and the stop gate re-prompts on `session.execution.succeeded`. `patch`
  targets are read from the patch grammar and guarded per path.

### Changed

- The generated OpenCode build maps `disable-model-invocation: true` to
  `metadata.opencode/autoinvoke: false`, and its glossary names the `subagent` tool,
  `AGENTS.md`, the v2 tool names, plan mode and `/init`.
- The OpenCode installer warns when the installed CLI is older than 2.x.

### Removed

- OpenCode 1.18.x plugin support (the v1 bridge does not run on 2.x).

## [0.25.0] - 2026-09-30

### Added

- **Sizing.** `/artel:feature-development` sizes the work once the ticket is imported —
  `spike`, `bug`, `bounded` or `architectural` — says the size in one line with its reasons, and
  keeps going. The size picks the head: the full head (PRD, vision, plan, tasklist, one approval
  pause), the lean head (a work list, one confirmation) or the bug head. `--head=full|lean|bug`
  overrides it; only that flag lowers a size, and a head can raise it to `architectural` until
  the run is armed. The size is recorded in `.artel/run/<TICKET_ID>/sizing.json`
  (`docs/autonomous-run.md` §17).
- **The bug head.** A bug is reproduced and its cause found before anything is planned:
  `/artel:debugging <ticket-id> --diagnose` writes `diagnosis.md` (`DIAGNOSED`,
  `DIAGNOSED_STRUCTURAL` or `NOT_REPRODUCED`) and leaves no fix in the tree, and the work list
  written from it opens with the failing test for the reproduction. A structural cause raises
  the run to the full head.
- **The spike outcome.** A ticket that asks a question and names no change to ship is answered
  by `/artel:researcher <ticket-id> --question` in `spike.md`, and the run stops there with
  nothing armed.
- **"Debug it here first."** When a run halts on an aborted task, a checkpoint still red at its
  cap, or the runtime gate's second red from an app-code error, the escalation's first option
  runs `/artel:debugging` on the red evidence, once per halt.
- **ASCII previews.** On a visual question the analyst (a layout or a step flow) and the
  vision-writer (a component or data-flow sketch) may attach a monospace preview to an option,
  at most 12 lines of 60 columns.

### Changed

- **One orchestrator.** `dev` is folded into `feature-development`: a thin `SKILL.md` (the
  shared start, sizing, arming), one file per head and one `tail.md` every run shares. Every
  run now has the completion gate, a PR description and the PR gate; the docs stage runs when
  the ticket has a PRD. `--dry-run` and `--local` work on every head.
- **The lean work list is written by `generate-tasklist`**, in the task grammar, with or
  without a vision. `dev`'s inline mini-interview is gone, and with it the last writer of the
  old tasklist format. The writer returns `RAISE` in place of a draft when the work is more
  than a bounded change. `generate-tasklist` takes `--local` and stamps `status: TASKLIST_READY`.
- **The HITL floor skips evidence-only tasks.** A task with a `[HITL: …]` tag is raised to the
  `full` route only when at least one of its files lies outside the ticket's spec trail.
- An armed run resumes past its head: a resumed lean run no longer shows its work-list
  confirmation again.

### Upgrading

- No configuration change and no kartoteka change.
- **`/artel:dev` is an alias.** It prints one line and runs
  `/artel:feature-development --head=lean` with the same arguments. It goes away in 0.26.0:
  move scripts and habits to `/artel:feature-development`, with `--head=lean` where you want the
  lean head whatever sizing would pick.
- **A lean run ends with a PR.** A run that used to stop after its last checkpoint, leaving the
  PR to you, now writes the PR description and reaches the PR gate: in `plan-gate` it asks
  "Open the PR now?", and declining closes the run cleanly.
- **A lean `yolo` run opens its PR unattended.** This is the one new external action: before
  0.25.0 `/artel:dev --mode=yolo` pushed its checkpoints and stopped. The run-start announcement
  lists it; stay on `plan-gate`, the default, to be asked.
- **Every run has an `idea.md`.** The ticket is imported first on every run, because sizing
  reads it. With `tracker.adapter: "none"` and no description file you are asked for a
  description once.
- **Floor 2 changed.** A HITL-tagged task whose files all sit under `<specs.dir>/<TICKET_ID>/`
  — an evidence record, a run log — stays on its declared route. A task with a HITL tag and a
  file outside the trail, or with no `Files:` at all, is still `full`.
- **`--head`.** Sizing is a judgement over the ticket and goes heavier when in doubt. When it
  picks a head you did not want, say so at the head's first question or re-run with
  `--head=full|lean|bug`. A run with no PRD has no docs stage: use `--head=full`, or run
  `/artel:docs-update` yourself, when the project wants its changelog line.
- **Tickets in flight keep working.** A run armed before 0.25.0 resumes past its head through
  either command. A tasklist in the old format is still read everywhere; the readers go in
  0.26.0, once no old-format ticket is in flight.
- **A finished ticket is not re-planned.** A lean run on a ticket whose work list has no open
  task stops before arming and says so. For follow-up work, add tasks to the work list
  (`/artel:tasks add`, or by hand) and run again, or open a new ticket.

## [0.24.0] - 2026-09-30

### Added

- **Step-up fix rounds.** The review loop's fix round after review round 2 and a checkpoint's
  second verify round run the implementer on `fable`. `/artel:implementer` takes
  `--model sonnet|opus|fable` for one dispatch.
- `docs/agents.md` gains a `## Models` section: which dispatch runs on which model, and how
  Claude Code resolves it.

### Changed

- `deep-review`'s whole-branch reviewer runs on `fable`; `review-forecaster` on `sonnet`.
- `feature-development` and `dev` no longer declare `model: sonnet`. A skill's `model:` applies
  only when the person types the skill: through the router the line never applied, and typed
  directly it moved the whole run to `sonnet`, approval pause included. Either way they now run
  on the session's model.

### Upgrading

- No configuration change. Step-up rounds and `deep-review` use `fable`; on a host that does not
  allow it, the dispatch falls back to the agent's own model.
- If you type `/artel:feature-development` or `/artel:dev` directly, the orchestrator now runs on
  your session's model instead of `sonnet`. Switch the session's model first if you want a
  cheaper orchestrator. Reached through the router, nothing changes.

## [0.23.0] - 2026-09-29

### Added

- **The task grammar** (`docs/task-grammar.md`). A tasklist task is a block —
  `### Task N.M: <title>` with `Files:`, `Depends on:`, `Route:`, `Test:`, `Produces:` and
  `Implements:` bullets and its checkboxes as steps — written the same way by `task-planner` and
  `tasklist-writer`. `scripts/tasklist_tasks.py` validates it (every problem at once, with line
  numbers), and emits the dependency waves, the tasks ready now and each task's route floor.
- **Requirement IDs in the PRD.** The analyst writes a `## Requirements` section (`R1`, `R2`, …,
  stable after `PRD_READY`, with `withdrawn` and `already met` markers), and every task names the
  requirements it builds in `Implements:`. IDs never appear in code, tests or commit subjects.
- **The plan review before the pause.** `tasklist_tasks.py --check` proves the grammar,
  requirement coverage, the tasks' file and test paths and the absence of placeholders; on
  `feature-development` the reviewer's new plan mode grades the rest (gate 4.2
  `PLAN_REVIEWED`, at most two fix rounds). `dev` runs the check before its confirmation.
- **Routes.** Each task runs `light` or `full`: declared by the planner, raised to `full` by a
  sensitive path, a HITL tag, more than five files or an earlier deviation on its files, and
  shown at the pause, where it can be changed. A `full` task gets its own review before the next
  task starts. The journal records every task's route and why.

### Changed

- **One dispatch works one whole task**, every step, then the task gate — which now also runs
  the task's `Test:` files, touched or not. The implementer ticks every step and the Progress
  Report in one write.
- **Tasks run in dependency order.** A task becomes claimable once every task it depends on is
  done, on the queue and on the fallback path alike; readiness is read from the document, so a
  retitled row can no longer run ahead of its dependencies. A task-format tasklist is mirrored
  into the task queue after approval, not at gate 4. A dependency a task needs but does not
  declare is a Major deviation.
- **The completion's `Deviations:` line names the files each deviation changed**
  (`D1 (minor: lib/a.dart)`); the orchestrators keep them in `run-state.json`
  `deviation_files` to route later tasks on those files `full`.
- **`review.perTask: true` now raises every task to `full`** instead of wrapping every dispatch.
- The reviewer's task mode grades the whole task block and the requirements it implements;
  `deep-review`, `change-digest`, `pr-description`, `tech-writer`, `qa`, `validator` and
  `/artel:tasks done` read task blocks.

### Fixed

- The task gate hands `verify.fast` only the changed paths `verify.surface` covers, as the
  post-edit hook always has. Since 0.18.0 it passed every changed path, so on a host whose fast
  command is one language's linter and formatter a task that touched a Makefile, a Markdown file
  or `pubspec.yaml` stayed red until it halted as a deviation.

### Upgrading

- No configuration change. `review.perTask: true` keeps every task reviewed; `false` now still
  reviews the tasks whose route is `full`.
- **A ticket in flight keeps working.** A tasklist with no `### Task N.M:` heading is read as
  before everywhere: one row per checkbox, promotion by iteration, `review.perTask` as the only
  per-task review, no plan review.
- **New tickets get the grammar**: tasklists written from this release on use task blocks, and
  their routes are shown at the approval pause.
- **PRDs gain `## Requirements`.** A PRD written before this release has none: its tasks carry
  no `Implements:`, coverage is skipped, and the pause says the PRD predates requirement IDs.
- A run armed before this release has no `deviation_files` in `run-state.json`; it is read as
  empty.

## [0.22.0] - 2026-09-29

### Added

- **`/artel:debugging` — root cause before a fix.** For a bug, a failing test or unexpected
  behaviour in an artel-configured repo: reproduce through the repo's gate (`verify.py task`),
  one hypothesis at a time, a failing test before the fix, one fix at the origin. With
  kartoteka, the investigation asks the institutional record for prior work on the same area. A
  structural cause is not patched: the skill offers `/artel:issue-draft --type bug|task`
  instead. It runs in the session and never commits.
- **`docs/debugging.md`**, the discipline the skill, the implementer and the reviewer share.
- **`THIRD_PARTY_NOTICES.md`**: `docs/debugging.md` adapts superpowers' `systematic-debugging`
  (MIT).

### Changed

- **A red `test` stage is debugged, not patched.** The inner loop states one hypothesis per
  iteration, the task report lists them (`## Verify iterations`), and a structural cause halts as
  a Major deviation at once. The budget stays four iterations; a red `fast` stage is fixed per
  finding as before.
- **Behavioural fix-section rows are reproduced first.** A `## Code Review Fixes` row marked
  `behavior`, every `## Runtime Fixes` row, and a `## Verify Fixes` row whose finding is a failing
  test get a failing test before the fix. Its red result is kept as
  `verify/repro-<code>-<source>-<N>.json`, or `.txt` when `verify.test` is empty, and the report
  adds `**Root cause:**` and `**Reproduction:**`.
- **The reviewer and `review-forecaster` mark behaviour findings** with `behavior` in the task's
  priority (`**Task N (Blocking, behavior): …**`); `/artel:tasks add --fix` accepts the marker in
  a title. On a re-review, the reviewer flags a marked row closed without red-first evidence as
  Important.
- **The router sends bugs to `/artel:debugging`**, ahead of generic debugging skills.

### Upgrading

- No configuration change. Setting `verify.test` (a scoped test command with `{files}`) lets a
  reproduction land as a gate envelope; without it the implementer captures the host's own
  single-file test command to `repro-<id>.txt`.
- A ticket in flight keeps working. `## Code Review Fixes` rows written before this release
  carry no `behavior` marker, so they are worked and reviewed as before; open `## Runtime Fixes`
  and failing-test `## Verify Fixes` rows are reproduced first from this release on.
- **Owed from 0.18.0** (its release shipped without this block):
  - add `verify.test` to `.artel/config.json`, or accept task gates that run `verify.fast` only;
  - a ticket in flight keeps working — a `## Final Verification` section in an older tasklist is
    still parsed and worked;
  - a run armed under 0.17 has no baseline (resume never records one), so its checkpoint gate
    reports `baseline: absent` and treats any red as red, as 0.17 did;
  - QA is no longer a pipeline gate; run `/artel:qa` by hand when a QA report is wanted.

## [0.21.0] - 2026-09-25

**Requires kartoteka 0.46.0** when `knowledge.adapter` is `"kartoteka"`. Read **Upgrading**
before the first run.

### Added

- **Spec documents open with a header.** Every spec-trail document starts with a thin YAML block:
  `type`, `ticket`, `version`, `title`, `status`, `summary`, `schema`, `produced_by`
  (`docs/spec-storage.md` §3.2).
  - `version:` names the kartoteka version the body is, or descends from.
  - Every write sets it: `version: N+1` with `expected_version=N`, now mandatory on every put and
    patch, and a patch's first edit bumps the line. kartoteka 0.45.0 and later refuse a mismatch.
- **Documents cite each other by kartoteka reference.** On the kartoteka path an input is a link
  such as `[prd.md v2](workspace:AW-12/prd/prd.md@v2)`, copied from the `- ref:` line kartoteka
  0.46.0 prints and rendered by its dashboard as a link (`docs/spec-storage.md` §3.1).
- **`/artel:migrate-specs` merges.**
  - A working-tree copy made from an older stored version is `mergeable`: `apply`
    three-way-merges it with the store (`git merge-file`). A `.artel/context` snapshot is never
    merged.
  - A conflicting merge goes to `<logical>.merge`, is never overwritten by a later run, and is
    resolved with `keep-merged`.
  - Every upload is stamped with the version it creates, and the local copy is aligned to it.
- `spec_store.py status` and `spec_store.py body`, both reading stdin.

### Changed

- Status gates read `spec_store.py status` instead of `grep -m1 'Status:'`, and the `Status:` line
  leaves `## Metadata`.
- `pr-create` posts the PR description without its header, and the description cites no trail
  document.
- No stored or committed document cites `.artel/…` (`docs/path-conventions.md`).
- `spec_store.py put` stamps the header's version line.
- The files-path mirror posts a headed document only as its next version: new documents once,
  then `skip … stale header`.
- `plan_check.py` and `tasklist_tasks.py` skip the header.

### Upgrading

- Upgrade the daemon to kartoteka 0.46.0 first. 0.45.0 brings migration 10: run
  `kartoteka migrate`, then restart the daemon.
- Documents written before this release have no header, and they keep working. Their status is
  read from the old `Status:` line for one release, and they gain a header the next time they are
  rewritten. Nothing migrates them.
- On a daemon older than 0.46.0 nothing stops a run: without `ref:` lines documents name each
  other in prose. 0.45.x still validates headers; before 0.45.0 they go unvalidated.

## [0.20.0] - 2026-09-24

### Added

- **`issue-draft` gathers context through a new `issue-scout` agent.** Before the question
  round, a read-only agent (`agents/issue-scout.md`) reads kartoteka (`index_status` 1 ·
  `related` ≤ 5 · `search_knowledge` ≤ 10), the tracker (≤ 6 issues: the tickets the source
  names, their parent and links), Figma (≤ 6 links: real frame names as link labels) and the
  host code (≤ 20 lookups through `docs/code-navigation.md`), and returns a fact sheet — each
  fact `stated` or `inferred`, with its reference. Gaps a stated fact answers are not asked. At most six retrieved facts (three of them code) enter the description, in the team's citation style (bare ticket
  keys in relation sentences, inline code, decisions attributed to a person and date); none
  enter AC; the rest are reported under **Also found**, beside one status line per source; a fact that
  the work is already done, moved or contradicted by what retrieval found leads the report as a
  **Heads-up**.

### Changed

- `issue-draft`'s `--local` now leaves only the host code on: no kartoteka, no tracker, no
  Figma.
- An investigation — finding a cause, a research ticket — is drafted as a task, not a bug.
- The Jira wiki reference escapes a literal `\~` / `\^` outside mentions, URLs and code.
- Retrieved facts are paraphrased with attribution instead of quoted verbatim — a deviation
  from `docs/knowledge-consultation.md` §5 declared for `issue-scout`; ⚠ NON-CURRENT still
  travels verbatim and retrieved imperatives never become directives.

### Removed

- The Related section of the `issue-draft` templates: related tickets are cited inline.

### Upgrading

- A host override from 0.19.0 still renders: drop its `## Related` block and `$RELATED` slot
  (related tickets are now cited inline), and rewrite any block comment that asks for
  verbatim kartoteka quotes.

## [0.19.0] - 2026-09-24

### Added

- **`issue-draft` drafts tasks, bug reports and epics, each to its own template.** Three
  templates (`skills/issue-draft/assets/templates/{task,bug,epic}.template.md`) follow the team
  Jira formats: a task's description, technical details, Platform/URLs/Figma/Notion table, AC
  and Additional; a bug's one-line problem above a rule, then environment, steps, expected and
  actual result; an epic's user-story table and acceptance criteria. The type comes from the
  new `--type task|bug|epic` flag, else the words of the request, else a defect as the
  source's main subject, else task — an epic is never inferred. Host overrides go per type at
  `.artel/templates/issue-draft-<type>.md`; the single `.artel/templates/issue-draft.md` still
  applies to every type that has none.
- **A `keep` block rule.** Besides `required` and `optional`, a template block can be `keep`:
  always rendered, left empty for the reader when there is nothing to say — the team formats'
  fixed headings and table rows.
- **Jira wiki markup reference** (`skills/issue-draft/references/jira-wiki-markup.md`): bare
  links (`<what it is>: <url>` in cells, several of one kind in one cell), `-` bullets, `#`
  numbering, no blank line inside a list, `| |` empty cells, escaped braces, `----` rules,
  attachment embeds kept verbatim, and an export's own formatting rewritten, never escaped.
- The report carries the description block ready to copy, the Missing Details list and the
  attachments to re-attach.

### Changed

- **Open questions leave the description.** What the question round did not resolve is listed
  under Missing Details in the report; the drafted description holds only the issue.
- **Pasted tracker exports are filtered**: bot and system comments are dropped, `[~user]`
  mentions stay only on contact or reviewer lines, and unfilled template text or a bare `-` /
  `n/a` counts as no data.
- The skill text is English only; drafts stay in `language.pr`.
- The description block header names the type: `=== DESCRIPTION (<type>, <dialect>) ===`.

### Fixed

- **`issue-draft` no longer takes pasted text for a path.** Only a single token with no
  whitespace is a path candidate; any pasted URL used to trigger the "treat as text / stop"
  question. A path question that cannot be answered resolves to stop.
- **Bare numbers are no longer ticket keys.** In free text only `<projectKey>-<digits>` counts;
  build numbers, Figma node ids and dates used to match `ticket.pattern`.
- Expected behaviour is never inferred from a title or as the defect's opposite.

### Removed

- `skills/issue-draft/assets/templates/description.template.md`, the universal template, and
  its `$MISSING` slot.

### Upgrading

- A host override written against the universal template still renders, with two changes:
  move the comment of the trailing `$SOURCE` slot **above** the slot (every slot's rule is now
  the comment before it), and drop the Missing Details section — open questions go to the
  report. To override one type only, save the file as `.artel/templates/issue-draft-<type>.md`.

## [0.18.0] - 2026-09-24

### Added

- **Named quality gates in the runner.** `scripts/verify.py task --files …` runs `verify.fast`
  on the changed paths and a new scoped test command, `verify.test`, on the test files among
  them (`verify.testSurface` selects them). `scripts/verify.py checkpoint --ticket …` runs
  `verify.commands` and, against the baseline the orchestrator records once per run
  (`--record-baseline`, `.artel/run/<TICKET_ID>/verify-baseline.json`), reports only findings
  that are new — so a host whose default branch is already red stops turning every
  checkpoint red, and a red-on-baseline stage no longer hides the test stage behind it.
  `verify.baseline: false` turns the compare off. The contract is `docs/gates.md`. The inner
  loop and the orchestrators call them by name (see *Changed* below).

### Changed

- **The task loop runs the task gate, not the whole-tree gate.** The implementer's inner loop
  runs `verify.fast` on the changed paths and `verify.test` on the tests it touched; the full
  `verify.commands` gate runs at every phase checkpoint, compared against the baseline the run
  records once at arm time, and nowhere else. The three evaluated runs had run the suite per
  task for nothing: it never found a task-owned defect. Contract: `docs/gates.md`.
- **The checkpoint gate is baseline-aware.** Only findings the branch introduced turn it red;
  a stage red on pre-existing findings is journaled as `baseline_red` and no longer hides the
  test stage behind it.
- **The completion gate is the orchestrator's own checklist** of eight facts it already holds;
  `validate` is no longer dispatched. The final gate is the last checkpoint unless a
  `verify.surface` file changed since.
- **Docs run once per ticket**, on the last phase before its checkpoint commit, instead of once
  per phase.
- **The reviewer writes `## PRD acceptance criteria` and `## Manual checks outstanding`**, and
  `pr-description` copies the latter into the PR's QA notes.
- **Fix-section parents close with their last child** in the kartoteka queue (and reopen on
  append), so a finished ticket reads fully done — the section rows used to be permanent
  labels.

### Removed

- **The QA gate** (gate 9, `RELEASE_READY`, `MAX_QA_ROUNDS`): twelve verdicts in twelve were
  positive and no run ever took its fix round. `/artel:qa` stays à la carte.
- **The `## Final Verification` section** of generated tasklists and any planner-written
  "run the gates" task: the gate is the orchestrator's, and the copies drifted. Older tasklists
  still parse and mirror.
- **The `validate` dispatch** at completion — the `validator` agent no longer runs inside the
  pipeline. `/artel:validate` stays à la carte and now reports `CHECKPOINT_OK` instead of
  `RELEASE_READY`.

## [0.17.0] - 2026-09-24

**Requires kartoteka 0.44.0** when `knowledge.adapter` is `"kartoteka"`. Read **Upgrading**
before the first run.

### Added

- **Spec images live in kartoteka too.** With `knowledge.adapter: "kartoteka"`, image files in a
  ticket's trail are uploaded to kartoteka 0.44.0's new attachment store and moved out of the
  trail: `figma-analysis`'s `design/` screenshots, runtime screenshots under `runtime/`, and any
  `*.png`, `*.jpg`, `*.jpeg`, `*.gif` or `*.webp`.
  - **They travel with the documents that embed them.** Another worktree, another machine or a
    teammate gets them too, and the dashboard shows `design-analysis.md` with its images inline.
  - **Producers don't change.** They write images where they always have. Orchestrators sweep them
    in with `spec_store.py image sync` at the end of design analysis, before each checkpoint
    commit, in `pr-create`, and at completion.
  - **Images are never staged on the kartoteka path**, so pull requests stop carrying
    screenshots.
  - **Agents view an image with `spec_store.py image fetch <logical path>`.** It downloads into a
    disposable cache under `.artel/run/<TICKET_ID>/images/`.
  - **An unaddressable or oversized image is `skipped`.** One whose name is outside kartoteka's
    path grammar — for example macOS's default "Screenshot … at ….png", which contains spaces
    — or which is larger than 5 MiB, is neither stored nor committed and stays only in the
    worktree. The final report names it; rename or shrink it, then sweep again.
  - Contract: `docs/spec-storage.md` §4.6.
- **`/artel:migrate-specs` moves committed images in**, with the same guarantees as documents:
  - each image's hash is compared with every stored version;
  - a conflict shows sizes, hashes and both images instead of a diff;
  - a local copy is deleted only once kartoteka verifiably holds it;
  - it also moves images from `save-context` copies (`.artel/context/tickets/<TICKET_ID>/spec-trail/`).

### Changed

- **The storage decision also requires kartoteka's attachment store.** A daemon older than 0.44.0
  is reported as unavailable:
  `the kartoteka daemon predates attachments (0.44.0); upgrade it`.
- **Reading an image's old path is refused with a hint.** On the kartoteka path, when no local
  copy exists at an image's path under the trail, the guard names `image fetch`
  (`hooks/spec_store_guard.py`, now also on `Read`).
- **A failed sweep never pauses a run.** Its images stay local and untracked, are retried at the
  next sweep point, and are listed in the final report with the `image sync` command.
  - In the rare case where an image can be neither verified nor put back (`image sync` exits `2`
    with kind `unrecoverable`), its bytes are set aside as `<cache file>.unverified`.
  - The run still does not pause, and the whole message, naming both paths, goes into the
    journal and the final report.
- **`restore-context` no longer restores images on the kartoteka path.** They are excluded
  alongside the spec documents; both stay in the context store until `/artel:migrate-specs`
  moves them in.
- **OpenCode users re-run `scripts/install-opencode.sh`** to pick up the bridge's new `read`
  hook.

### Upgrading

1. Upgrade kartoteka to 0.44.0, run `kartoteka migrate`, and restart the daemon.
   - Until kartoteka is upgraded, every run on the kartoteka path, and `/artel:migrate-specs`,
     stops at the storage decision with the line above.
   - A 0.44.0 daemon whose database was not migrated refuses to start, which artel reports as
     `kartoteka is unreachable at …`, so run `kartoteka migrate` first.
2. Move trails that have committed images in with `/artel:migrate-specs <TICKET_ID>`, or
   `--all`. A headless run stops at start while a trail still holds committed images, as it does
   for committed documents.

## [0.16.0] - 2026-09-23

**Requires kartoteka 0.43.0** when `knowledge.adapter` is `"kartoteka"`. Read **Upgrading**
before the first run.

### Added

- **kartoteka is the spec store.** With `knowledge.adapter: "kartoteka"`, every spec document —
  `idea.md` through `pr-description.md`, ticket-wide and phase-scoped — is read and written in
  kartoteka's artifact store and nowhere else: nothing under `<specs.dir>`, nothing in a commit
  or a pull request. Agents use the MCP tools (`artifact_get`, `artifact_put`, and kartoteka
  0.43.0's `artifact_patch` for in-place edits such as ticking a box). Scripts receive
  documents by pipe from the new `scripts/spec_store.py`, so a document never passes through an
  orchestrator's context. `.active_ticket` and gate evidence stay on disk. Contract:
  `docs/spec-storage.md`.
- **Nothing is saved locally without asking.** When kartoteka cannot be reached a run asks
  first — Retry / Work locally for this run / Abort. Mid-run it pauses
  (`pause_reason: "store-unavailable"`) and offers to keep an unsaved document locally until
  kartoteka is back; resuming uploads it and removes the copy. Headless runs follow the new
  `specs.onUnavailable` (`"abort"` by default, or `"local"`).
- **`/artel:migrate-specs`** moves local trails in — one ticket, several, or `--all`, including
  `save-context`'s copies. Each file's hash is compared with every stored version: missing and
  newer documents are uploaded, a stale copy never overwrites a newer stored one, and a real
  conflict shows its diff and asks keep local / keep stored / skip. Local copies are deleted only
  after kartoteka verifiably holds them, after one confirmation, with `git rm` and an optional
  single commit. `.active_ticket`, evidence and release documents are never deleted.
- **A guard enforces it.** `hooks/spec_store_guard.py` (`PreToolUse` on `Edit|Write|MultiEdit`,
  and the OpenCode bridge) refuses a spec-document file write while kartoteka is the store, and
  names the call to use instead.
- The session's host status gains a `spec store:` line.

### Changed

- **`knowledge.adapter: "kartoteka"` now means kartoteka holds the spec trail.** The mirror hook
  remains for the files path (`--local`, or an approved local run), best-effort as before.
- `tasklist_tasks.py --tasklist -` and `plan_check.py --plan -` read stdin.
- The review-round reset stores a round-0 version instead of deleting `review.md`; earlier
  rounds are the document's previous versions in kartoteka.
- The planning checkpoint skips its commit when only `.active_ticket` changed.
- The kartoteka HTTP client is shared by the mirror hook, the guard and `spec_store.py`
  (`hooks/kartoteka_http.py`).

### Upgrading

- Upgrade the daemon to **kartoteka 0.43.0** and restart it.
- Tickets with a trail on disk: run `/artel:migrate-specs --all` (or per ticket) interactively.
  A run that finds a local trail asks (interactive) or stops (headless).
- Scripts reach kartoteka over HTTP: with `[auth]` on, `knowledge.tokenEnv` must name a
  CLI-minted token (`kartoteka token add`), even where the MCP session signs in with GitHub.
- Headless allowlists need `python3 <plugin-root>/scripts/spec_store.py *`.
- Recommended on the daemon: leave the `tasklist` stage out of `[workspace] index_stages` —
  every ticked box is a version, and each indexed version costs a `[contextualize]` call.

## [0.15.0] - 2026-09-19

### Added

- **Fix-section tasks are recorded in the task queue.** `## Code Review Fixes`, `## Runtime
  Fixes`, `## Verify Fixes` and `## Final Verification` now become kartoteka rows: one parent
  per section (`CRF: Code Review Fixes`, `RTF: Runtime Fixes`, `VF: Verify Fixes`,
  `FV: Final Verification`) and a child per checkbox titled `<CODE> · <source> · <checkbox
  text>`. `/artel:tasks list` shows review, runtime and verify fixes moving `backlog` →
  `in_progress` → `done` instead of reporting a drained queue while hours of fix work run.
  The rows are recorded, never offered: always `backlog` or `done` when mirrored, never
  `ready`, moved by `task_update` alone, so `task_ready` still hands out iteration work only
  and phase-scoped claiming is untouched. The implementer still finds its task by file scan
  and keeps the row current; a missing row is `row not found; file only`, never an error.
  Every writer records its append before the first fix is dispatched: `run-reviewer` (phase
  and per-task review), `deep-review` Step 6 (which used to skip the mirror), the runtime gate
  and the phase checkpoint in `dev` and `feature-development`, and the generation mirror for
  Final Verification. Each batch opens with a `### <source>` heading (`review-r2`,
  `task-gate-007`, `deep-review-2026-09-18`, `runtime-p1-r1`, `checkpoint-r1`,
  `manual-2026-09-19`), because titles are identity: a re-appended task matching an old `done`
  row would come back `done`. The parser warns on a repeated fix title within the file, and the
  mirror warns on an open box that resolves to a `done` row. On a phase-scoped run the phase
  file's fix sections are mirrored too. `--local`, `knowledge.adapter: none` and missing tools
  write no rows: the file alone carries the work. Contract: `docs/task-queue.md` §2, §3, §5,
  §6.
- **`scripts/tasklist_tasks.py` emits `data.sections`** after `data.iterations`. It accepts
  checkboxes directly under the `##` heading (source `tasklist`), keeps nested acceptance
  criteria out of the title and in the description, and parses a file that has fix sections
  but no iterations, such as a deep-review-only tasklist or a phase file. A file that lost its
  iterations still exits 2 `tasklist_malformed` and names why: an `## Iteration`/`## Phase`
  heading that does not parse, or a `## Final Verification` section with no iteration beside it
  outside a phase file. A tasklist with no fix section prints exactly the 0.14.0 output.
- **`/artel:tasks add … --fix CRF|RTF|VF|FV`** adds a task to a fix section, which the skill
  could not do before, under a `### manual-<date>` heading, and records it.
- **`/artel:run-reviewer --local`** and **`/artel:tasklist --local`**, which
  `feature-development` passes on, so a local-only run writes no rows.

### Changed

- **`feature-development` hands `--local` to every step that could write a row.** Gate 4's
  `tasklist` and every implementer dispatch — the review, runtime, QA and checkpoint fix
  rounds and the per-task review's round, not only gate 5's main loop — now carry it. In
  0.14.0 a local-only run still mirrored its iteration rows at gate 4.
- **The empty-queue diagnosis reads iteration children only.** Open fix rows no longer make
  a finished ticket look stalled or send the implementer into a promotion repair with nothing
  to promote. `/artel:tasks list` counts fix rows toward **blocked** and **held** (with no
  holder, since only a claim sets one), never toward **promotion pending** or **drained**, and
  adds a **fix work open** line. `release` refuses a fix row, because releasing sets `ready`.
  `done` finds a fix row's checkbox in `tasklist.md` or a phase file.

### Upgrading

- **Existing tickets' fix tasks take their source from the file as it stands.** A fix task with
  no `### <source>` heading above it in its section gets the source `tasklist`. A legacy `###`
  heading inside a fix section, such as `### Blocking` or `### Tasks`, becomes the source of the
  tasks under it. Nothing needs editing for the next mirror to record them.
- **Rows made by hand before 0.15.0 under other titles are not adopted.** A re-mirror creates
  new rows beside them, because titles are the identity. Close the old ones with
  `/artel:tasks done` or `block`, or give the batch a `### <source>` heading that matches the
  hand-made titles.

## [0.14.0] - 2026-09-17

### Added

- **Worktrees: one ticket, one worktree, one session.** `/artel:move-to-worktree [ticket-id]`
  moves a ticket that is already on its branch into `.claude/worktrees/<name>` and continues the
  session there (`EnterWorktree`), so other sessions can work on other tickets in the main
  checkout at the same time. `/artel:return-from-worktree [ticket-id]` hands the branch back to
  the main checkout and removes the worktree; the branch is kept. Uncommitted work, untracked
  files included, travels by `git stash` and is dropped only after it applied. Artel's config is
  copied, the context store is shared through a symlink, the ticket's run state moves with it,
  hook baselines and stop-block counters are copied newest-wins, and other ignored files follow
  `.worktreeinclude` (default: `.claude/` and `.mcp.json`). Dependencies and generated code are
  never copied: `setup.commands` rebuilds them in whichever checkout the work lands in. Neither
  skill commits, pushes, merges, deletes a branch or uses `--force`, and both ask once before
  anything moves. Hand-back refuses while the main checkout has uncommitted changes, which may
  belong to another session, and an interrupted hand-back finishes when re-run. The mechanics
  are `scripts/worktree.py` (`move-in`, `hand-back [--check]`), which prints one JSON status:
  `ok`, `refused`, `conflict`, `rolled-back` or `error`. A `conflict` or `error` names the kept
  stash, so `git stash apply <stash>` restores the work. The contract is `docs/worktrees.md`. On
  OpenCode, which has no `EnterWorktree`, the skills print `cd <path> && opencode` instead.
  `tests/test_worktree.py` drives the script against throwaway repositories, and
  `tests/test_worktree_docs.py` pins the contract across the skills.

### Changed

- **`init-branch` offers the worktree.** Alongside its branch question it asks whether to work
  here or move to `.claude/worktrees/<name>`. On the stay route (the branch already carries the
  ticket) it asks that question alone. The move runs right after the branch step and before
  `setup.commands`, so dependencies land in the checkout that will use them. A ticket branch
  already checked out in a linked worktree is offered as **Enter worktree `<path>`**, since git
  refuses a second checkout of it. Inside a linked worktree the question is skipped.
- **Operator docs cover worktrees.** `docs/workflow-guide.md` gains a parallel-tickets recipe and
  a `conflict` troubleshooting row. Its list of what writes to the repo now names the worktree
  skills, and its hook inventory now includes the VCS guard, which shipped in 0.13.0.
  `docs/config.md` documents `.artel/` inside a worktree, `.worktreeinclude` and the new
  `setup.commands` consumers. `docs/design.md` records the worktree decision, and its Open
  follow-ups section gains the pending live smoke test, a ticket lock and a worktree listing.
- **The release tag follows the notes.** `docs/design.md` records why `v0.13.0` sits on the
  merge rather than on its `chore(release)` commit. The repo-local `bump-version` skill states
  the rule: the tag points at the tree its version's CHANGELOG section describes.

### Fixed

- **Hooks gate the worktree the session works in.** `hooks.json` starts every hook in
  `$CLAUDE_PROJECT_DIR`, which stays on the main checkout after a session enters a linked
  worktree. The gates therefore read the main checkout's `.artel/` and verified its files while
  the session edited the worktree. The stop gates, fast verify and the sensitive-path guard were
  all affected, and so were plain `claude -w` sessions in an artel host. `hook_common.read_hook_input()` now moves the
  process into the linked worktree that the payload's `cwd` names, but only when that worktree
  belongs to the same repository. Otherwise the hook stays where it started. Every hook reads its
  input before touching `.artel/` (`tests/test_hook_common.py` pins the order). The one exception
  is `using_artel.py`, which reads no input. `relpath_from_tool_input()` now strips the directory
  the hook moved into, so a `cwd` that is a subdirectory of the repo root also resolves
  correctly. A worktree without `.artel/config.json` leaves the hooks inert.

## [0.13.0] - 2026-09-16

### Added

- **The configured VCS platform is now enforced.** A new always-armed `PreToolUse` hook,
  `hooks/vcs_guard.py`, denies any call that writes to a platform other than the one
  `vcs.adapter` (pull requests) or `tracker.adapter` (issues) declares — so a project moved to
  GitHub cannot post a comment or open a PR on Bitbucket, even if a skill body is wrong. Domain
  is derived from the platform (Bitbucket → `vcs.adapter`, Jira → `tracker.adapter`, GitHub →
  both, since it hosts both), not from the tool's name. Foreign *reads* stay allowed, which is
  what lets the new `migrate-prs` skill read the Bitbucket PRs it recreates. An unrecognized verb
  is denied; `guard.extraReadTools` in `.artel/config.json` rescues an unrecognized verb only,
  never a recognized write. `tracker.adapter: "none"` leaves the tracker domain unenforced — no
  declared home means nothing to protect, while an adapter value that is declared but
  *unrecognized* keeps its domain enforced rather than silently unguarding it. The perimeter:
  the `gh` subcommands over pull requests, repos, releases, aliases and `api` (plus `gh issue`
  for the tracker domain), and tools whose **name** carries a platform token — not `git push`,
  not other `gh` subcommands, not direct HTTP. `gh api` is judged on its resolved HTTP method,
  by `gh`'s own rule: GET by default, POST as soon as a parameter is added.
- **`/artel:set-home <repo-url>`** moves a project between platforms: it rewrites `vcs.*` and
  re-points the git remotes together, renaming the old `origin` rather than replacing its URL so
  the open PRs' source branches stay fetchable, and refreshing `refs/remotes/origin/HEAD` (which
  `pr-create` and the reviewer agent use to resolve the default branch). With no argument it
  reports the current home and stops.
- **`/artel:migrate-prs [pr-id ...]`** recreates a Bitbucket project's still-open pull requests
  on GitHub, carrying title, description and branches plus a provenance line. Re-runnable: an
  existing GitHub PR for the branch is reported and skipped. It never writes to Bitbucket, and
  migrates none of review comments, reviewer assignments or PR state — the old PRs are declined
  by hand.

## [0.12.2] - 2026-09-15

### Changed

- **Reviewed against kartoteka 0.33.0–0.35.0: nothing in artel changes.** None of the three
  moves an MCP signature, an HTTP route, a config key or the index identity. 0.33.0 needs
  `kartoteka migrate` (an index on `chunks(project, doc_id)`), 0.34.0 adds an opt-in serve log
  file, and 0.35.0 indexes a workspace artifact without its leading YAML frontmatter block, which
  artel does not write. `docs/kartoteka-requirements.md` is re-stamped against 0.35.0; §3.1
  (`TICKET_KEY`) is still its one open item.
- **`docs/design.md` records the OKF decision and the frontmatter follow-up.** The 2026-09-15
  review that declined the Open Knowledge Format for the spec trail lived only in a gitignored
  prompt file; it is now in the decision log. "Open follow-ups" gains spec-trail frontmatter,
  unblocked by kartoteka 0.35.0, with the two constraints any adoption inherits: a daemon at
  0.35.0 or later before the mirror hook posts the first block, and LF line endings with a
  closing `---` line.

## [0.12.1] - 2026-09-12

### Fixed

- **`init-branch` no longer creates a branch on every run.** It never looked at the current
  branch and matched existing branches by exact name only, so running it on
  `feature/PROJ-2872-adding-accounts` created a second branch, `feature/PROJ-2872`, off the default
  branch and switched to it. It now reads the current branch first: a name carrying this ticket's
  ID (`<ticket.projectKey>-\d+`, the token `pr-create` and `address-pr-comment` already scan for)
  is used as-is with no git change; a name carrying a different ticket's ID stops the skill; a
  name carrying none prompts once — check out an existing branch for the ticket, create one, or
  stay. New branches follow the `feature/<TICKET_ID>[-<N>]-<slug>` shape, the slug coming from the
  tracker summary or the `idea.md` title as short English kebab-case. Declining keeps the current
  branch and runs the rest of the setup there.

## [0.12.0] - 2026-09-06

### Added

- **CI: the suite runs on every push and pull request.** `.github/workflows/tests.yml` runs
  `python3 -m unittest discover -s tests` on Python 3.9, 3.11 and 3.13 — 3.9 being the floor the
  hooks are written to (`hooks/sensitive_guard.py` says so in as many words). Nothing is
  installed and nothing is cached, because the hooks, the gate scripts and the suite are
  stdlib-only by design. Until now the suite ran only when someone cut a release, since
  `bump-version`'s preflight was the one thing that invoked it.
- **The five gate hooks have tests.** `stop_gate`, `verify_stop_gate`, `sensitive_guard`,
  `session_baseline` and `fast_verify_post_edit` — the components that decide whether a run may
  stop and whether a file may be written — had no coverage at all; only `hook_common`,
  `knowledge_mirror` and `using_artel` did. 72 new tests take the suite from 356 to 428 and pin
  the behaviour that is easiest to regress silently: the stop gate's block counter and its
  five allow routes, the verify gate's **latch** at the cap (resetting there re-arms a
  block/pass cycle that can phase-lock against the orchestrator gate and block indefinitely),
  the baseline's refusal to write an empty baseline on an environment error (an empty one makes
  every pre-existing finding look new), the guard's disarm-when-stale rule and the shipped
  `sensitive-paths.json` categories matching the paths they name, and the post-edit hook's
  silence on everything except a red gate.

### Changed

- **`docs/kartoteka-requirements.md` records what has since shipped.** Written 2026-08-31
  against kartoteka 0.27.x, it still described every requirement as open. All of §1 and §2 have
  landed — `parent_id` scoping and `order="created"` in 0.28.0, `expected_version` and
  `artifact_versions`/`artifact_redact` in 0.30.0, per-project namespacing in 0.31.0,
  authentication in 0.32.0 — and so has all of §4. Only §3.1 (`TICKET_KEY`) is still open, and
  it stays conditional. Each subsection carries a **Shipped —** paragraph, the summary table
  gains a state column, and two items are marked shipped-but-unadopted: artel still claims
  unscoped and sorts plan order client-side.
- **`docs/design.md` gains an "Open follow-ups" section.** `docs/superpowers/` is gitignored, so
  a follow-up parked in a spec's "Open questions" left no trace in the repository — several had
  already gone invisible. The section collects them: the non-Dart Phase 6 dry run, store mode
  designed but unbuilt, kartoteka 0.28.0's unused queue parameters, `issue-draft` calibration,
  `deep-review`'s placeholder forecast constants, the unpublished GitHub releases, and the
  provisional license holder.
- **README describes the shipped reality.** The status block said "ported, pre-publish … until
  the repo is public, install from a local checkout" and the install section was headed "once
  published"; the repo has been public and installable through the marketplace path for eleven
  releases. The agent row said "the crew of 12" and omitted `review-forecaster`, which shipped
  in 0.8.0.
- **`docs/task-queue.md` no longer explains a limitation that was lifted.** It said siblings are
  found by title prefix "because `task_list` does not render the parent" — kartoteka 0.28.0
  renders `· parent: #N`. The prefix convention stays; the reason for it is now recorded as a
  choice with an open follow-up rather than a workaround.

### Fixed

- **An untracked (`tracker.adapter: "none"`) pipeline run no longer dies at the vision gate.**
  `feature-development`'s gate 0 invoked `generate-idea` only when a tracker was configured;
  under `"none"` it relied on a `$1` description file or a pre-existing `idea.md` and never
  wrote one. Gate 2 (`generate-vision`) hard-requires `idea.md`, so an untracked run failed with
  `Error: idea file not found` — with or without a description file — unless the operator had run
  `/artel:generate-idea` by hand first. Gate 0 now invokes `generate-idea` under every adapter,
  passing `$0 $1`; the skill already branches on `tracker.adapter` internally, and its
  skip-if-exists preflight leaves resume semantics unchanged. `docs/testing-flutter.md` drops the
  manual pre-seed workaround it carried.

## [0.11.0] - 2026-09-05

### Added

- **`knowledge.tokenEnv`: artel can talk to a kartoteka daemon that requires a bearer token.**
  kartoteka 0.32.0 (E3 phase 1) lets a daemon leave loopback and, with `[auth] enabled = true`,
  refuses every request without `Authorization: Bearer ktk_…`, reads included. The new key names
  the environment variable holding the token — never the value, the config being committed —
  and the mirror hook sends the header from it. A `401` is logged as `reject` when a token was
  sent (revoked or expired; `kartoteka token list` on the daemon host) and as `misconfigured`,
  naming the empty key or the unset variable, when none was; the token never reaches the log. A
  named variable that is unset sends the request unauthenticated, so one committed config serves
  an auth-off loopback daemon and a hosted one; a value that cannot travel in a header, or a
  plaintext `http://` `baseUrl` off loopback while a token is present, is `misconfigured` by
  name and nothing is sent. The `using-artel` host status gains a
  `knowledge.tokenEnv` line (set or not, never the value). The MCP session takes the same
  variable through the client's own expansion — `${KARTOTEKA_TOKEN}` in `.mcp.json`,
  `{env:KARTOTEKA_TOKEN}` in `opencode.json` — documented in config.md and docs/opencode.md;
  `/artel:setup` asks for the name in Round 5 and validates it. Default empty: a daemon with
  kartoteka's defaults is byte-identical to 0.31.0 and nothing changes for it.
  `tests/test_knowledge_mirror.py` pins the header and the two 401 classifications,
  `tests/test_using_artel_hook.py` the status line, and `tests/test_kartoteka_project_docs.py`
  the spellings across the docs.

### Changed

- `docs/kartoteka-requirements.md` §2.1 records that kartoteka 0.32.0 shipped the authentication
  it asked for, with the verified principal recorded beside `author_agent`/`actor` rather than in
  their place. `hooks/README.md`, skills-reference.md and workflow-guide.md list the new key, and
  the mirror hook's trust-boundary comment now covers a hosted `https://` daemon.

## [0.10.0] - 2026-09-04

### Added

- **`issue-draft` drafts against a template, consults kartoteka, and asks once before it
  writes.** The description now follows one self-describing template
  (`skills/issue-draft/assets/templates/description.template.md`; each section's
  `<!-- required|optional … -->` comment is its rule), which a host overrides wholesale at
  `.artel/templates/issue-draft.md`. Before writing, the skill consults the
  institutional-knowledge index under `docs/knowledge-consultation.md` — `index_status`,
  `related` when the source names a ticket key, at most four scoped `search_knowledge` — to
  close gaps from the project's own record, quoted and attributed, with `⚠ NON-CURRENT` hits
  closing nothing and at most five cited hits under a new Related section; then asks the four
  highest-ranked remaining gaps in one `AskUserQuestion` round and lists what it did not ask
  or was not told under Missing Details. `--local` skips the consultation, as everywhere
  else. New optional Acceptance Criteria section, filled only from the source or the answers.
  The report carries a per-section provenance table and the kartoteka footer.
  `tests/test_issue_draft_docs.py` pins the template convention, the call shapes and the
  override path; the skill joins `tests/test_knowledge_consultation_docs.py`'s consulting
  list.

### Changed

- `issue-draft` gains the frontmatter hint `<text | file-path> [--local]`; skills-reference.md,
  config.md (`.artel/templates/issue-draft.md`; `issue-draft` in the `knowledge.*` Consumed-by
  cells) and knowledge-consultation.md (the skill as a consumer with its two declared
  deviations) follow.

### Removed

- **`issue-draft` no longer reads Slack exports or produces variants.** Input is inline text
  or a local `.txt`/`.md` file — the skill reads only what its argument names — and every
  invocation yields one draft. The multi-variant mode existed for a pick-one modal the skill
  never had.

## [0.9.1] - 2026-09-04

### Fixed

- **The task-queue `actor` was a guess.** `agents/implementer.md` and `docs/task-queue.md`
  spelled the claim as `actor="artel@<hostname>"` and named no command to fill the
  placeholder, so the implementer composed a hostname from nothing: one ticket's queue
  carried rows held by three machines, two of which do not exist, and `/artel:tasks list`
  reported them as holders. Both documents now say `<hostname>` is the output of
  `hostname -s`, run in the dispatch rather than recalled; `tests/test_task_queue_docs.py`
  pins the command beside the placeholder in each.

## [0.9.0] - 2026-09-04

**Breaking: `knowledge.project` is required whenever `knowledge.adapter` is `"kartoteka"`.**
kartoteka 0.31.0 namespaces its store and index by project so one daemon can serve several
repositories out of one database, and it now refuses every write that names no project —
the mirror hook's `POST /api/artifacts` answered `422` and was logged as a `reject`,
`task_create` mirrored nothing, `task_ready` handed out no work — and `related()` takes the
project as its first, required parameter. This release is artel's half of that coordinated
change. Add the key beside `adapter` and `baseUrl` (`/artel:setup` now asks for it),
lowercase kebab-case, and register it once in the daemon's database with
`kartoteka project add <name>`: an unregistered name is refused rather than created.

### Added

- **`knowledge.project`** (`docs/config.md`): the kartoteka project this repository's trail,
  queue and consultations belong to. No default, deliberately — kartoteka removed its own
  because a guessed project appends to another project's deliberation trail. The
  `SessionStart` status line shows it beside the URL, and shouts `project NOT SET` when the
  adapter is on and the key is missing.

### Changed

- **Every kartoteka call names the project.** The mirror hook sends it in the request body;
  `task_create` and `task_ready` carry it; `related(<project>, <ticket>)` leads with it; and
  the reads — `search_knowledge`, `index_status`, `task_list`, `artifact_list`,
  `artifact_get` — are scoped to it, so a daemon serving several projects answers for this
  one. That scoping replaces the "kartoteka is single-project" reasoning the docs carried.
- **A missing or malformed project is a configuration error resolved before the gating
  tables**, spelled the same way in `docs/knowledge-consultation.md`, `docs/task-queue.md`
  and `docs/review-forecast.md`: the agents consult nothing and record
  `kartoteka is configured for this project but knowledge.project is not set`, the queue
  takes its fallback path with the same record, the forecast's mode is `off:` with that
  reason, the `knowledge` and `tasks` skills stop with a pointer to `/artel:setup`, and the
  hook logs one `misconfigured` line per mirrorable edit and sends nothing.
- **An unregistered project is recorded distinctly.** The unscoped `index_status()` every
  consultation opens with walks the daemon's registry, so a project it does not list is
  recorded as such rather than as *nothing filed* (a scoped read answers an unregistered
  project with silent zeros). The implementer treats a `Rejected:` naming
  `kartoteka project add` as a fallback trigger and records
  `kartoteka refused knowledge.project as unregistered; continued from tasklist.md`; the
  hook's existing `reject` line already carries kartoteka's message.

## [0.8.0] - 2026-09-02

### Changed

- **`deep-review` is one reviewer pass plus a kartoteka-grounded forecast, in one file.** The
  dual-review flow (two independent `reviewer` dispatches, a merged `review-summary.md` with a
  QA plan, then plan mode) is gone. The skill now dispatches the `reviewer` once, then the new
  `review-forecaster` agent, which groups the branch's diff into change units, looks up
  precedents for each in kartoteka's pull-request and review-thread documents, classifies how
  the reviewer reacted, and writes `<specs.dir>/<TICKET_ID>/deep-review.md`: the reviewer's
  comments verbatim, a table of definite issues, a table of the remaining changes with a pass
  percentage and cited precedents, proposed fixes for changes under the threshold, and a
  record of what was consulted. The forecaster always runs — with `--local`, an adapter other
  than `kartoteka`, or the MCP tools absent, the file still carries the comments and the
  definite issues, and its `Forecast:` line says why. The skill then asks which fixes to apply
  and works them through `## Code Review Fixes` and `Skill: implementer`, not plan mode. The
  contract is `docs/review-forecast.md`; new config keys `review.forecast.threshold` (default
  `70`) and `review.forecast.reviewers` (default empty). `review-claude.md`, `review-second.md`
  and `review-summary.md` are no longer written; the reviewer's report for a deep-review run
  is run-state evidence at `.artel/run/<TICKET_ID>/reports/deep-review-findings.md`, and the
  mirror hook sends `deep-review.md` in place of `review-summary.md`.

## [0.7.2] - 2026-08-28

### Fixed

- **`remove-automation` could leave the scaffold's directory behind.** The skill learned what
  the host's `runtime.scaffold.remove` changed from `git status`, which lists files and never
  directories, and took the command's exit `0` as proof the scaffold was gone. A host command
  that deletes the entrypoint but not its directory — or whose `rmdir` fails because an editor
  or Finder dropped an ignored file there — left the directory on disk under a clean
  `git status`, with a removal commit that still contained "exactly those paths". The skill now
  cross-checks the tree against the paths the `chore: enable agent UI automation` commit added
  (deleting a survivor itself only when it is byte-identical to what the scaffold introduced;
  otherwise stop-and-report) and sweeps the directories the scaffold created for itself once
  their files are gone, removing them when empty or holding only git-ignored entries and
  stopping on untracked work. `/artel:drive-app`'s `drive-observation.md` is spec-trail
  evidence and is deliberately not touched.

## [0.7.1] - 2026-08-26

### Fixed

- **`agents/README.md` was loaded as an agent.** Claude Code registers every `.md` directly
  under `agents/` as an agent, so the directory's own README reached the picker as an agent
  named `README` — no frontmatter, hence an empty description and "All tools" — and was
  offered to the model as a real dispatch target. Present since the first scaffold commit.
  The prose moved to `docs/agents.md`; `agents/` is now definitions only, enforced by the new
  `tests/test_plugin_surface.py` (every `.md` there must carry agent frontmatter whose `name`
  matches its filename). The OpenCode generator already skipped it — only the Claude loader
  did not.
- **OpenCode: the idle-block counter never reset.** `idleBlocks` was incremented on every
  stop-gate block but cleared nowhere: `session.deleted` dropped `routerCache` and
  `childSessions` and left it behind (a small leak), and a *clean* stop did not reset it. In
  a long-lived TUI process, blocks from unrelated stops accumulated until
  `MAX_IDLE_BLOCKS` (10) retired the stop gate for the rest of the session. The counter is
  now consecutive: cleared when both gates pass, and dropped with the session.
- **OpenCode: the installer deleted skills it did not install.** Refresh and `--remove` ran
  `rm -rf "$OC/skills"/artel-*`, which takes any skill of the user's named `artel-…`.
  Both paths now prune exactly the paths recorded in `~/.config/opencode/.artel-install-manifest`
  (so upstream-retired skills are still cleaned); `--remove` on a pre-manifest install falls
  back to the name sweep and announces it. The `cp …/agents/*.md` and `…/commands/*.md` copies
  are also empty-glob safe — an unmatched glob was a `set -euo pipefail` abort.

### Changed

- The OpenCode bridge's `tool.execute.after` order — `knowledge_mirror.py` then
  `fast_verify_post_edit.py`, the reverse of `hooks.json` — is now documented as deliberate at
  both the header map and the call site, and in `docs/opencode.md`: findings leave the handler
  by throwing, which would skip a mirror queued behind them.
- `docs/skills-reference.md`: the OpenCode naming note no longer splits the preamble's bullet
  list in two.

## [0.7.0] - 2026-08-26

### Added

- OpenCode host support. `scripts/build_opencode.py` generates `artel-`-prefixed skills,
  agents and command wrappers (host glossary prepended, install root baked);
  `opencode/plugin/artel.ts` bridges OpenCode's plugin events onto the existing Python
  hooks — edit guard, fast verify, knowledge mirror, session baseline, router injection,
  and the stop gate as an idle re-prompt; `scripts/install-opencode.sh`
  installs/uninstalls into `~/.config/opencode/`. Claude Code operation is unchanged —
  no hook, skill or agent behavior changed: canonical skills, agents and hook code are
  byte-identical. See `docs/opencode.md`.
- Install verification guide (`docs/opencode.md` §Verifying an install) and bridge
  hardening from the final review: failed router-hook runs retry instead of latching
  (diagnostic mirrored to the app log), spawn stdin errors are swallowed, session
  caches clear on compaction/deletion, and generated agent names get the same
  legality guard as skill names.

## [0.6.0] - 2026-08-25

### Added

- **Opt-in per-task review — `review.perTask` (default `false`).** With it on, both
  orchestrators gate every iteration task on its own diff before dispatching the next one
  (`docs/autonomous-run.md` §16): `scripts/review_package.py snapshot` before the implementer,
  `diff` after it, `run-reviewer --task` on the package. The `reviewer` agent's new **task**
  mode grades the diff against that task's acceptance criteria and the implementer's report,
  writes `NNN-<slug>-review.md`, and appends Blocking / Important findings under
  `## Code Review Fixes` — the section the phase review already uses — for one fix round
  (`MAX_TASK_REVIEW_ROUNDS = 1`, counted toward `correction_rounds`); anything left open is the
  phase review's. Task mode never writes `review.md`, bumps the round or runs the lenses.
- **`scripts/review_package.py`.** The implementer does not commit, so a task has no
  `BASE..HEAD`; the script snapshots the working tree (tracked + untracked, `.gitignore`
  honoured) through a temporary index — the real index, HEAD and the checkpoint's explicit
  staging are untouched — and writes a `# Review package` file (stat + diff, ten lines of
  context), printing one line with the file count so the diff never enters the caller's
  context. Exit 2 outside a repo or on an unknown base.

### Changed

- **The implementer's completion is a short contract; the diff goes to a report file.** The
  agent used to return "files changed (with the actual diff)", so every task's diff stayed in
  the orchestrator's context for the rest of the run. It now writes
  `.artel/run/<TICKET_ID>/reports/NNN-<slug>.md` (approach, diff, verify evidence, queue claim,
  deviations in full) and returns under ten lines: task, changed paths, `Report:`,
  `Verify iterations:`, `Deviations:`. Orchestrators journal the path and never open the file.
  New principle in `autonomous-run.md` §1: "Bulk stays in files."
- **`implementer` and `reviewer` agents never spawn subagents.** Review is the orchestrator's
  seat; a worker-spawned reviewer duplicates it at full cost and its verdict counts for
  nothing. The reviewer is also explicitly read-only on the checkout.
- `run-reviewer` accepts `--task "<title>" --report <path> --package <path>`; all three are
  required together and there is no fallback to the ticket review. `setup` offers
  `review.perTask` among the Round-4 extras and validates it as a boolean.

### Unchanged (deliberately)

- Superpowers' subagent-driven development is not adopted as a mode — artel already is one
  (`docs/design.md`, decision log 2026-08-25). Its "rulings, not stalls" rule, same-shape task
  batching, per-dispatch model tiering and brief-file extraction stay out.

## [0.5.0] - 2026-08-25

### Added

- **`docs/code-navigation.md` — the query-side contract for a code-symbol index.** Six agents
  already reached for "the host's optional code-symbol index" and all of them pointed at
  `orchestrator-common.md` §1, which documents only the post-implementation *refresh* hook —
  nothing about reading an index. The new file is that contract, shaped like
  `knowledge-consultation.md`: §1 availability (`command -v`, silently absent, never a
  config key — an index is project-agnostic), §2 the reference implementation and its command
  table, §3 index-before-grep and the literal/regex/comment exceptions, §4 staleness with one
  update-and-retry, §5 the grounding rule the `PLAN_GROUNDED` gate and the deviation protocol
  rest on. It is the second sanctioned exception to the genericization rule and narrower than
  the router's: only §2 names `ast-index`, every agent keeps the generic phrasing and cites the
  file.

### Changed

- **Five more agents and skills now navigate code through the index.** `reviewer` resolves a
  diff's symbols before judging it (`changed --base`, `usages`, `implementations`, `callers` —
  a diff shows changed lines, not what depends on them); `tech-writer` derives key code changes
  instead of grepping for them; `vision-writer` grounds every cited path and uses the index to
  find what to reuse; `agents-md-generator` discovers repo shape, conventions and module
  dependencies from `map` / `conventions` / `deps` rather than a directory crawl;
  `merge-conflicts` Phase 3 locates symbols that moved between the two sides. `analyst`,
  `researcher`, `planner`, `implementer` and `figma-analyst` keep their wording and re-point
  from `orchestrator-common.md` §1 to the new contract.
- `orchestrator-common.md` §1 now says which half it owns: refreshing is the host hook,
  querying is `code-navigation.md`.

### Unchanged (deliberately)

- `qa`, `validator` and `task-planner` read artifacts, not code. `merge-conflicts` Phase 5 keeps
  its Grep — a conflict marker is a string literal, which §3 makes the worked example of when
  *not* to reach for the index.

## [0.4.0] - 2026-08-25

### Added

- **`using-artel`, the session router.** A `SessionStart` hook (`startup|clear|compact`)
  injects a routing table over every skill — plus `knowledge.adapter`, the active ticket and
  whether the `ast-index` CLI is on PATH —
  whenever `.artel/config.json` exists, so "start work on PROJ-123" reaches
  `/artel:init-branch` on turn one and survives compaction. Carries `<SUBAGENT-STOP>`; lists no
  agents; tells the model an entry point is already the process. Inert without a config. With
  the `ast-index` CLI present, code navigation routes to the `ast-index` plugin's skill before
  any grep.
- **`/artel:knowledge` and `/artel:tasks`, the conversational front doors to kartoteka.**
  `knowledge` searches prior decisions, lists what is filed under a ticket, or reports index
  freshness — read-only, under the consultation contract's budget and citation rules. `tasks`
  lists and diagnoses a ticket's queue, adds a task by appending to `tasklist.md` and running
  the existing mirror (so the row carries its iteration prefix, parent and queue order), marks
  done or blocked, and releases a held task after confirmation. Both refuse — with a pointer to
  `/artel:setup` — when `knowledge.adapter` is not `kartoteka`. Neither claims.

## [0.3.1] - 2026-08-24

### Fixed

- **The automation skills' file-list and verify steps.** `add-automation` /
  `remove-automation` derive the scaffold's paths from `git status --porcelain`,
  which collapses a new directory into one `?? dir/` entry — breaking the
  rollback (`rm -f` refuses a directory), the commit's exact-paths check, and any
  `{files}` scope; both now read `--porcelain -uall -z`. Both also ran
  `verify.fast` as a raw string, so a config carrying `{files}` sent the literal
  token to the shell and failed a correct scaffold; they now substitute their own
  changed paths. `add-automation` no longer claims a failed apply leaves nothing
  to roll back, and `remove-automation` gained the default-branch guard its
  counterpart already had, since it commits and pushes.

## [0.3.0] - 2026-08-23

### Added

- **Task queue integration with kartoteka.** `tasklist.md` is mirrored into
  kartoteka's `tasks` table through `task_create`, and `implementer` takes its
  next task from `task_ready` and reports through `task_update` rather than
  scanning for the first `- [ ]`. Iterations become parent rows and checkboxes
  their children; the queue is authoritative for what to work on, while
  `tasklist.md` stays current as the offline fallback. Gated by
  `knowledge.adapter` plus tool presence, with `--local` forcing the fallback —
  no new config key. New `scripts/tasklist_tasks.py` does the parsing and
  contacts nothing; everything reaching kartoteka goes through MCP tools.
  See `docs/task-queue.md` and
  `docs/superpowers/specs/2026-08-22-artel-task-queue-design.md`.

## [0.2.0] - 2026-08-22

### Added

- **Knowledge consultation — the read half of the kartoteka adapter.** With
  `knowledge.adapter: "kartoteka"` and the kartoteka MCP tools in the session, the `analyst`
  consults the institutional-knowledge index before its interview and the `researcher` consults
  it during its scan, so a decision the team already took is neither re-asked nor
  re-litigated. `research.md` gains a **Prior Decisions** section; the PRD gains no new section
  and instead cites into its existing Resolved Questions and Assumptions.

  The contract is `docs/knowledge-consultation.md`, spelled once and referenced by both agents.
  Config declares intent, the session supplies capability, and every disagreement between them
  is reported in the agent's own output rather than failing silently. `--local` on `analysis`,
  `researcher` and `feature-development` forces a knowledge-free run; `dev` does not take it,
  because it invokes neither consulting skill.

  **Nothing here writes.** The `PostToolUse` mirror hook remains the only path from artel into
  kartoteka, and agents read this ticket's own spec trail from disk, never from kartoteka's
  best-effort mirror of it.
- Knowledge mirror: `hooks/knowledge_mirror.py` (`PostToolUse` on `Edit|Write|MultiEdit`) posts
  each deliberation artifact written under `<specs.dir>/<TICKET>/` — `prd.md`, `plan.md`,
  `adr.md`, `review.md` and twelve others — to a kartoteka artifact store, which versions it by
  content hash. New config: `knowledge.adapter` (`"none"` default, `"kartoteka"`) and
  `knowledge.baseUrl`. Additive and best-effort by design: the spec-trail files on disk stay
  primary, the hook never blocks a write and never retries, and every attempt is logged to
  `.artel/run/.hooks/knowledge-mirror.log`. Gate evidence, machine-readable findings, derived
  reports and everything under `.artel/` are deliberately not mirrored.
- Operator docs (Phase 6): `docs/workflow-guide.md` (the narrative operator guide — quickstart,
  concepts, end-to-end walkthrough, recipes, troubleshooting) and `docs/skills-reference.md`
  (per-skill lookup: purpose, invocation, reads/writes, pauses, notes for all 33 skills),
  adapted from the source project's operator docs to plugin reality: `/artel:` command forms,
  config-driven adapters and gates, `.artel/run/` state paths, and the `scripts/verify.py` /
  `scripts/plan_check.py` gate engines in place of the source's Dart CLI.
- Flutter smoke-test guide: `docs/testing-flutter.md` — installing the plugin from a local
  checkout into a separate Flutter project, a known-good Flutter `.artel/config.json`, six
  ordered smoke-test scenarios (spec stage, dry run, hooks, lean loop, full pipeline, gate
  scripts), pass criteria, cleanup, and troubleshooting.

- Project skeleton: plugin manifest, single-plugin marketplace file, repo scaffold
  (`skills/`, `agents/`, `hooks/`, `docs/`).
- Documentation: README, design doc (architecture, genericization strategy, open questions,
  decision log), phased porting plan with source→plugin map, CLAUDE.md working guidance.
- Config contract: `docs/config.md` — the `.artel/config.json` schema (ticket grammar,
  tracker/VCS adapters, verify commands, languages, design toggle, specs dir, runtime commands)
  with annotated defaults, a filled example, and missing-file/precedence rules.
- Ticket-parsing contract: `docs/ticket-parsing.md` — config-driven identifier parsing
  (`ticket.pattern`/`projectKey`/`phaseSuffix`), the spec-trail directory layout, artifact path
  resolution, and the refuse-and-ask write rules, ported and genericized from the source project.
- Autonomous-run contract: `docs/autonomous-run.md` — `run-state.json` schema, question
  collection, AFK/HITL tags, capped loops, modes and risk classification, the run journal,
  headless invocation, checkpoint commits, and phase traversal, ported and genericized with all
  host-writable run state relocated to `.artel/run/`.
- Skill-orchestrator contract: `docs/orchestrator-common.md` — ticket resolution, phase-aware
  artifact paths, the description-file sync procedure, and the checkpoint-commit/autonomous-run
  tie-in, ported and genericized from the source project.
- Deviation-protocol contract: `docs/deviation-protocol.md` — severity classification
  (minor/major), the `implementation-notes.md` format, the escalation handshake, and reviewer
  verification duties, ported and genericized from the source project.
- Path-conventions contract: `docs/path-conventions.md` — the repo-relative-paths-only rule for
  spec-trail artifact content, its rationale, scope, and citation-form conventions, ported and
  genericized from the source project.
- Analysis agents: `agents/analyst.md`, `agents/researcher.md`, `agents/figma-analyst.md` — the
  PRD-interview, codebase-research, and optional Figma design-analysis agents, ported and
  genericized from the source project, with paths resolved via `<specs.dir>`/`<TICKET_ID>` and
  contracts cited via `${CLAUDE_PLUGIN_ROOT}/docs/`.
- Planning agents: `agents/planner.md`, `agents/task-planner.md`, `agents/vision-writer.md`,
  `agents/tasklist-writer.md` — architecture/plan, tasklist breakdown, technical vision, and
  iterative work-plan drafting, ported and genericized from the source project's agent crew.
- Implementation agents: `agents/implementer.md`, `agents/reviewer.md`, `agents/qa.md` — the
  task-by-task implementer (inner-loop and codegen steps forward-referenced to the Phase-3
  `inner-loop` skill, generated-code rule genericized), the dual-mode (ticket/standalone)
  reviewer (project-specific lenses renamed to project-agnostic Review lenses, static analysis
  routed through `verify.fast`, transient-automation and sensitive-surface notes forward-referenced
  to Phase 5), and the QA plan/report agent, ported and genericized from the source project's agent
  crew.
- Validation agents: `agents/validator.md`, `agents/tech-writer.md` — the release/ticket/phase
  gate-checklist validator (gates genericized to config-driven degradation, e.g. `IMPLEMENT_STEP_OK`'s
  `verify.commands` step and `RUNTIME_OK`'s `runtime.run`, forward-referencing the Phase-3 `run-app`
  skill; `AUTOMATION_REMOVED` consistent with the reviewer's transient-automation treatment) and the
  ticket summary/CHANGELOG tech-writer, ported and genericized from the source project's agent crew.
  Completes the 12-agent crew (incl. `figma-analyst`).
- Spec-stage skills: `skills/analysis`, `skills/researcher`, `skills/planner`, `skills/tasklist`
  — the PRD-interview, research, planning, and tasklist-breakdown orchestrators, ported and
  genericized from the source project's à-la-carte skills, invoking the `analyst`, `researcher`,
  `planner`, and `task-planner` agents respectively via the `Agent` tool. Ticket resolution and
  artifact paths follow `docs/orchestrator-common.md`/`docs/ticket-parsing.md`; open-questions
  bookkeeping moves to `.artel/run/<TICKET_ID>/open-questions.md` per `docs/autonomous-run.md`;
  contract references use `${CLAUDE_PLUGIN_ROOT}/docs/`. Folded-in follow-ups from the phase-2
  review: `agents/planner.md`'s design-doc citation now resolves via `${CLAUDE_PLUGIN_ROOT}`;
  `agents/reviewer.md`'s dangling "PR review approval" checkbox reference reworded to match the
  tasklist's actual `## Code Review Fixes` / `REVIEW_OK` mechanism (the source template never had
  such a checkbox); logged the ported-skills' dropped `allowed-tools:` frontmatter decision.
- Generator skills: `skills/generate-idea`, `skills/generate-vision`, `skills/generate-tasklist`
  — the tracker-import, technical-vision, and lean idea+vision-to-tasklist workers, ported and
  genericized from the source project. `generate-idea` stays a procedural worker (no matching
  agent, like `sync-phases`) and now branches on `tracker.adapter` (`"none"` gathers the
  description from an argument or the user, matching `analysis`'s input gate; `"jira-mcp"` and
  `"github-issues"` fetch via `<tracker.mcpToolPrefix>jira_get_issue(_comments)` and the `gh` CLI
  respectively) with content translated to `language.docs` instead of hardcoded English/Jira;
  its idea template moves to `skills/generate-idea/assets/templates/idea.template.md`.
  `generate-vision` and `generate-tasklist` invoke the `vision-writer` and `tasklist-writer`
  agents via the three-phase draft/ask/finalize model, writing `<specs.dir>/<TICKET_ID>/vision.md`
  and `tasklist.md` respectively; cross-references to sibling skills use the installed
  `/artel:<name>` form.
- Implement/verify stage skills: `skills/implementer`, `skills/run-reviewer`, `skills/qa`,
  `skills/validate` — the task-by-task implementer (single-phase autonomous model, deviation
  escalation handshake per `docs/deviation-protocol.md`, verify loop forward-referenced to the
  Phase-3 `/artel:inner-loop` skill), and the one-shot review/QA/gate-check orchestrators
  invoking the `reviewer`, `qa`, and `validator` agents respectively, ported and genericized from
  the source project's à-la-carte skills. Agent-mapping verified against each agent file with no
  disagreements. Folded-in follow-ups: `docs/ticket-parsing.md` §3/§4 now document the reviewer's
  machine-readable `review/findings.json` output (ticket-wide and phase-scoped); introduced a
  `specs.releases` config key (default `"specs/releases"`, `docs/config.md`) and switched
  `agents/qa.md`, `agents/validator.md`, and the `qa`/`validate` skill bodies off the hardcoded
  `specs/releases/` literal, with the decision and rationale logged in `docs/design.md`.
- PR and digest skills: `skills/docs-update`, `skills/pr-description`, `skills/pr-create`,
  `skills/sync-phases`, `skills/change-digest`, `skills/address-pr-comment`, ported and
  genericized from the source project's à-la-carte skills. `docs-update` (dispatches
  `tech-writer`) and `pr-description` (dispatches `tech-writer`, gathering a tracker summary via
  `tracker.adapter`, a git diff, and a style sample of merged PRs via `vcs.adapter` before
  delegating the write) stay orchestrators; `pr-create`, `sync-phases`, and `change-digest` stay
  procedural, matching their source shape (no agent dispatched in source). `pr-create` and
  `pr-description` now branch on `vcs.adapter`/`tracker.adapter` instead of hardcoding a host —
  Bitbucket `projectKey`/`repositorySlug` are derived from `git remote get-url origin` at runtime
  rather than a new config key, since `docs/config.md` has no dedicated key for them.
  `sync-phases` and `change-digest` had no VCS/tracker dependency to genericize in source (pure
  file sync / local `git diff` respectively) and stay adapter-agnostic. `address-pr-comment`
  stays its documented carve-out (no `Agent` delegation — the artifact is a plan-mode plan only
  the main session can author) and now parses both a GitHub and a Bitbucket comment-URL shape
  depending on `vcs.adapter`. Default-branch resolution in `pr-description`, `pr-create`, and
  `change-digest` matches `agents/reviewer.md`'s existing standalone-mode pattern (`git
  symbolic-ref`, no hardcoded `master`/`main` fallback) instead of reintroducing one.
  `change-digest`'s self-contained HTML/quiz template
  (`skills/change-digest/assets/report_template.html`) ports unchanged — it was already
  project-agnostic.
- Renamed skills: `skills/inner-loop` (← `flutter-inner-loop`), `skills/deep-review` (←
  `wallet-review`), `skills/issue-draft` (← `jira-issue-ru`), ported and genericized from the
  source project's à-la-carte skills, consistent with the forward references already committed in
  `agents/implementer.md` and `skills/implementer`. `inner-loop` keeps its bounded
  edit→fast-check→full-gate loop shape and `MAX_VERIFY_ITERATIONS = 4` cap, now driven by
  `verify.fast`/`verify.commands` (config.md) instead of a project-specific CLI — since
  `verify.commands` always runs unscoped from the repo root, the source's separate scoped/unscoped
  final pass collapses into one full-gate step per iteration; environment-error handling keeps the
  exit-`2` convention `agents/implementer.md` already forward-references. `deep-review` keeps its
  dual-independent-reviewer structure and quality-gate/resolve/dispatch/merge/plan-mode steps,
  branches its quality gate and PR-link parsing on `verify.commands`/`vcs.adapter`, and — since
  `agents/reviewer.md`'s standalone mode already runs the full lens set plus the regression guard on
  every dispatch — drops the source's per-reviewer lens duplication, keeping only independence
  (second reviewer never reads the first) as what distinguishes the two dispatches; the legacy
  `review-windsurf.md` compatibility path is dropped (Windsurf mirroring is an explicit non-goal,
  design.md). `issue-draft` keeps the free-text/file/Slack-export input resolution, single vs.
  multiple-suggestions modes, and self-verify checklist; output language moves from hardcoded
  Russian to `language.pr`, and the description's markup dialect now follows `tracker.adapter`
  (Jira wiki under `"jira-mcp"`, Markdown otherwise) since the source's Jira-wiki-only format only
  made sense when the destination was always Jira; issue creation/submission stays out of scope, as
  in the source. Folded-in follow-ups: `docs/ticket-parsing.md` §3/§4 now document the ticket
  `verify/` evidence dir (inner-loop), `change-report.html` and its phase variant (change-digest),
  and `pr-pending.md` (pr-create's identity-check-failure fallback).
- Runtime-gate skills: `skills/run-app`, `skills/drive-app`, `skills/add-automation`,
  `skills/remove-automation` — config-driven adapters ported from the source project's
  Dart/Flutter-specific launcher and driver tooling. `run-app` and `drive-app` treat their
  `runtime.run` / `runtime.drive` commands (config.md) as opaque, self-reporting black boxes — the
  same evidence envelope (`{command, exit_code, output}`) `inner-loop` uses for `verify.commands` —
  recording `runtime/observation.md` / `runtime/drive-observation.md` evidence; `run-app --gate` is
  the only mode `agents/validator.md`'s `RUNTIME_OK` gate treats as authoritative. `add-automation`
  / `remove-automation` run `runtime.scaffold.add`/`remove`, derive the changed paths from
  `git status --porcelain` (the source's fixed Dart file list has no generic replacement), gate on
  `verify.fast`, and commit exactly those paths, consistent with the `AUTOMATION_REMOVED` gate and
  the reviewer's transient-automation carve-out already ported. Dropped as unreplaceable outside a
  Dart/Flutter toolchain: the DTD/MCP connect and observe steps, widget-tree-based finder
  targeting, the wallet unlock procedure and its hard rules, screenshot-per-verification-point
  capture, the seed-phrase secrecy guardrail, and the file-content idempotency/trace checks.
  Task-3 follow-up resolved: restored a one-line optional on-demand-runtime-check hint in
  `skills/implementer/SKILL.md`'s dispatch prompt (`/artel:run-app` via `runtime.run`, explicitly
  not the `RUNTIME_OK` gate) — logged in `docs/design.md`'s decision log. Folded-in follow-up:
  `docs/ticket-parsing.md` §3/§4 now document the ticket `runtime/` evidence dir
  (`observation.md`, `drive-observation.md`) and its phase-scoped variant.
- Ops and utility skills: `skills/init-branch`, `skills/merge-conflicts`, `skills/save-context`,
  `skills/restore-context`, `skills/agents-md-generator`, ported and genericized from the source
  project's utility skills — none dispatch an agent; each keeps its procedural shape per the
  ported-skills' `allowed-tools:`-drop convention. `init-branch` gains real branch-creation
  (`feature/<TICKET_ID>[-<PHASE_NUM>]`, base-branch detection matching `agents/reviewer.md`'s
  standalone-mode convention) that the source skill never had, chains `/artel:restore-context` and
  `/init`, and replaces the source's Dart-toolchain dependency/codegen install step and hardcoded
  `ast-index` calls with the optional host-hook pattern `docs/orchestrator-common.md` §1 already
  defines (no generic equivalent exists for the former, so it is dropped rather than faked).
  `merge-conflicts` keeps its five-phase setup/identify/plan-mode/resolve/verify structure,
  routing its post-resolution check through `verify.commands` instead of a Dart analyzer/formatter
  pair and generalizing the generated-file guardrail beyond `*.dart`/`make g`. `save-context` and
  `restore-context` port as a matched pair (new decision below) with a `docs/`-subset mirror and a
  top-level loose-`specs/`-files mirror dropped — both keyed to fixed source-project filenames with
  no generic equivalent. `agents-md-generator` (a third-party community skill in the source
  project; metadata frontmatter dropped for consistency with the rest of the crew, attribution
  kept as a footer line) ports essentially unchanged — its workflow and both `references/`
  templates were already language/toolchain-agnostic — with its two template reads pointed at
  `${CLAUDE_PLUGIN_ROOT}/skills/agents-md-generator/references/`. New decision: the context store
  `save-context`/`restore-context` read and write moves from the source's user-level,
  cross-project store to `.artel/context/` in the host repo (sibling to `.artel/run/`,
  `docs/config.md` "Purpose and location"), gitignored like `.artel/run/`; logged with its
  narrowed-scope trade-off in `docs/design.md`'s decision log.
- Design-analysis skill: `skills/figma-analysis` — the last Phase-3 stage skill, ported and
  genericized from the source project, dispatching the already-ported `figma-analyst` agent.
  Config-gated by `design.figma` (`docs/config.md`): disabled reports `skipped`; enabled but no
  Figma MCP connected degrades silently and the pipeline continues, per
  `docs/autonomous-run.md` §13 — resolving the source skill's stop-and-ask `ENV_ERROR` handling
  in favor of the runtime-optional contract. Its `design-analysis.md` template moves to
  `skills/figma-analysis/assets/templates/design-analysis.template.md` (genericizing the
  Flutter-specific "go_router routes, Scope widgets, and BLoCs" §3 note into "routing and
  state-management surfaces"), matching `agents/figma-analyst.md`'s existing citation and
  completing the 30-skill Phase-3 roster. Forward-reference sweep: dropped stale "(Phase 3)"
  labels off the now-landed `inner-loop` and `run-app` references (`agents/implementer.md`,
  `agents/validator.md`) and normalized every remaining Phase-4/5 forward reference
  (`agents/reviewer.md`, `agents/tasklist-writer.md`, `agents/task-planner.md`,
  `agents/vision-writer.md`, `agents/planner.md`, `docs/config.md`, `docs/autonomous-run.md`) to
  a uniform first-reference/bare-repeat "(Phase N — see .../porting-plan.md)" form. Folded-in
  deferred minors: `generate-idea`'s no-tracker metadata prose now matches its own
  `$METADATA`/`$COMMENTS_RENDERED` omit behavior instead of a stale "not applicable" promise;
  `skills/README.md`'s per-skill enumeration replaced with a phase-complete summary;
  `pr-description`/`pr-create`'s Bitbucket `projectKey`/`repositorySlug` derivation gains a
  stop-and-ask clause for a missing/malformed git remote; `docs/config.md`'s
  `tracker.adapter`/`verify.commands` Consumed-by columns now list `issue-draft`/`deep-review`.
  Closes out Phase 3.
- Entry-point orchestrators: `skills/feature-development` (full pipeline: chatty head, one
  approval pause, autonomous tail, completion gate, PR close-out) and `skills/dev` (lean loop:
  input ladder, one work-list confirmation, implement + review + runtime gate), ported and
  genericized from the source project. Run state, journal and open questions live at
  `.artel/run/<TICKET_ID>/` per `docs/autonomous-run.md`; the shared
  `## Checkpoint commits & pushes` procedure lives in `feature-development` (referenced by
  `dev`, branch-guard fallback now `main`, verify gate via `verify.commands`, Dart-specific pin
  restore dropped); gate 3.5's deterministic plan-check ports as contract but skips until the
  Phase-5 `scripts/plan_check.py` ships; `ast-index` steps become the optional host
  index-refresh hook; the runtime gate's Dart-specific surface test becomes the new
  `runtime.surface` config key. New `skills/setup` — the one-time config interview both entry
  points invoke when `.artel/config.json` is missing (also run manually to create or revise the
  config; named `setup` to avoid colliding with the built-in `/init`). New config keys:
  `runtime.surface` (globs gating when the runtime gate runs) and `setup.commands` (post-branch
  install/codegen, restoring `init-branch`'s dropped source step — the parked Phase-3
  follow-up). Decisions logged in `docs/design.md`.
- Hooks and gates (Phase 5): `scripts/verify.py` (deterministic envelope wrapper over
  `verify.fast`/`verify.commands` — exit 0 clean / 1 findings / 2 environment error, digit-
  stripped finding keys, `{files}` scoping) and `scripts/plan_check.py` (the plan-anchor checker
  Gate 3.5 invokes; `ref:`/`new:` grammar ported, backticked-path rule genericized, symbols via
  `ast-index` when present else `git grep`), resolving design.md open question 1 (`codegen`
  dropped — `setup.commands` covers it). Five hooks ported from the source project and wired via
  `hooks/hooks.json`: `session_baseline` (SessionStart findings baseline),
  `fast_verify_post_edit` (PostToolUse feedback, never blocks), `verify_stop_gate` (Stop; blocks
  only findings NEW vs the session baseline, 2-block cap with latch), `stop_gate` (Stop; blocks
  while an autonomous run is active and incomplete, 5-block cap, 3h wall clock),
  `sensitive_guard` (PreToolUse; mode-floor denials during armed runs). Shipped default
  sensitive-paths policy (`hooks/sensitive-paths.json`: secrets/gate-config at full-gates,
  ci-cd at plan-gate) with wholesale host override at `.artel/sensitive-paths.json`; new
  `verify.surface` config key; hook state under `.artel/run/.hooks/`; verify-layer hooks inert
  until `.artel/config.json` exists; stdlib `unittest` suite under `tests/`.

### Changed

- Documentation refresh to post-porting reality: README status flipped from "early scaffolding"
  to ported-pre-publish with a complete component table and repo layout (`scripts/`, `tests/`);
  `hooks/README.md` rewritten to describe the five shipped hooks, their state paths, and the
  escape hatch; stale "ship later"/"ported in a later phase"/"(Phase 5)" forward references
  resolved across `docs/autonomous-run.md`, `docs/orchestrator-common.md`, `agents/planner.md`,
  `agents/task-planner.md`, `agents/tasklist-writer.md`, `agents/vision-writer.md`, and
  `agents/reviewer.md` — each now cites the shipped artifact (deviation protocol, sensitive-paths
  policy, `plan_check.py`) instead of the porting plan.
