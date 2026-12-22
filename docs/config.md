# Configuration — `.artel/config.json`

*Status: draft v0.1 · 2026-08-01*

Every project-specific fact artel needs — ticket grammar, tracker, VCS host, verify commands,
output languages, spec-trail location — lives in one JSON file in the **host
repo**. Skills, agents and hooks read it instead of hardcoding literals; see
[design.md](design.md#genericization-strategy).

## Purpose and location

- **Path** — `.artel/config.json` at the host repo root.
- **Format** — strict JSON (no comments, no trailing commas), UTF-8.
- **Owner** — the host project: commit it, it is shared team configuration.

The `.artel/` directory is artel's whole footprint in the host repo:

- `.artel/config.json` — this file, committed.
- `.artel/sensitive-paths.json` — optional host override of the sensitive-paths policy the
  `sensitive_guard` hook enforces (categories of globs with mode floors,
  [autonomous-run.md](autonomous-run.md) §10). When present it replaces the plugin's shipped
  default policy (`hooks/sensitive-paths.json`) wholesale. Committed, like the config; the
  `artel-setup` skill offers to scaffold it from the shipped defaults. The same policy, resolved
  identically, is what `deep-review`'s `prepare` uses to compute the run's dangerous-change flag.
  A host policy may list the run's own bookkeeping under `.artel/run/<TICKET_ID>/`
  (`run-state.json`, `run-journal.md`, `open-questions.md`, `runtime-observation.md`,
  `.stop-gate-blocks`), but those five files are **exempt** for the run's own writes — the
  guard never blocks them, so the run always records its completion. A matching policy only
  warns at arm time (`scripts/sensitive_policy_check.py`, `autonomous-run.md` §10); it never
  refuses an arm.
- `.artel/templates/issue-draft-<type>.md` (`<type>` is `task`, `bug` or `epic`) and
  `.artel/templates/issue-draft.md` — optional host overrides of the description templates the
  `artel-issue-draft` skill renders (`skills/artel-issue-draft/assets/templates/<type>.template.md` in the
  plugin). A per-type file replaces that type's shipped template wholesale; the single
  `issue-draft.md` replaces all three where no per-type file exists. Presence is the switch,
  as with the sensitive-paths policy, and there is no config key. An override keeps the
  template's convention: every `$NAME` slot sits under an HTML comment whose first word is its
  rule — `required` (always rendered, never empty), `keep` (always rendered, left empty for
  the reader when there is nothing to say) or `optional` (omitted when empty). Committed, like
  the config. **Precedence:** the host's per-type override, then the single host override, then
  the skill's team-shaped asset; within the asset, a heading or table label missing from
  `assets/templates/headings.json` for `language.pr` keeps the template's own literal and the
  report says so.
- `.artel/run/` — host-writable run state, journals and the per-task worker reports (contract
  defined separately, alongside the autonomous-run rules). Not committed; add it to the host
  `.gitignore`.
- `.artel/context/` — the `save-context`/`restore-context` store: a durable, host-repo-local
  mirror of root docs (`AGENTS.md`, `CHANGELOG.md`) and the spec trail (`<specs.dir>/<TICKET_ID>/`,
  `<specs.dir>/.active_ticket`), used to declutter or archive the working tree and bring it back
  later. Not committed; add it to the host `.gitignore`, same as `.artel/run/`.
- `.artel/worktree.json` — only inside a ticket worktree under `.opencode/worktrees/`: the manifest
  `scripts/worktree.py move-in` writes (ticket, branch, main checkout, what was copied). Hand-back
  leaves its copy at `.artel/run/<TICKET_ID>/worktree.json` with a `handBack` marker — `pending`
  until it finishes, then `done`. Not committed.

In a ticket worktree ([worktrees.md](worktrees.md)) the committed or ignored files above are
copies of the main checkout's, `.artel/context/` is a symlink to the main checkout's store, and
`.artel/run/<TICKET_ID>/` is the ticket's own run state, moved there. Which *other* ignored files
a worktree receives is set by `.worktreeinclude` at the repo root (gitignore syntax; without it,
`/.opencode/`, `/opencode.json` and `/opencode.jsonc`) — the host's file, not an artel key.

Nothing host-writable is ever written into the plugin install or cache directory. The plugin
ships read-only skills, agents and hooks; everything a run produces lands in the host repo.

## Reading rules

1. **Resolution is per key, not per section.** A missing key falls back to its default even when
   its section object is present. `{"verify": {"fast": "npm run lint"}}` still yields
   `verify.commands: []`.
2. **Unknown keys are ignored.** Forward compatibility: a config written for a newer artel must
   not break an older one.
3. **Invalid values stop the run.** An adapter name outside its allowed set, a non-list
   `verify.commands`, or a `specs.dir` that escapes the repo is a configuration error: the skill
   reports it and stops instead of silently substituting a default.
4. **Read once, at run start.** A skill resolves config when it starts and uses that snapshot for
   the whole run.

## The default config

This is the complete set of defaults. A config file that omits everything behaves exactly like
this one. `ticket.projectKey` is the single value with no meaningful default — `"PROJ"` is a
placeholder the init interview replaces.

```json
{
  "version": 1,
  "ticket": {
    "projectKey": "PROJ",
    "pattern": "^(?:{projectKey}-)?(\\d+)(?:-p?(\\d+))?$",
    "phaseSuffix": true
  },
  "tracker": {
    "adapter": "none",
    "mcpToolPrefix": ""
  },
  "vcs": {
    "adapter": "github-cli",
    "mcpToolPrefix": "",
    "commitEmailPattern": "",
    "reviewers": []
  },
  "verify": {
    "commands": [],
    "fast": "",
    "test": "",
    "testSurface": ["*_test.*", "test_*.*", "**/test_*.*", "*.test.*", "*.spec.*"],
    "baseline": true
  },
  "review": {
    "perTask": false,
    "advisor": false
  },
  "parallel": {
    "seats": 1
  },
  "models": {
    "opencode": {}
  },
  "guard": {
    "extraReadTools": []
  },
  "setup": {
    "commands": []
  },
  "language": {
    "docs": "en",
    "pr": "en"
  },
  "design": {
    "figma": false
  },
  "docs": {
    "dartdoc": {
      "enabled": false,
      "paths": [],
      "analyzeCommand": "fvm dart analyze --fatal-warnings --fatal-infos",
      "docCommand": "fvm dart doc --validate-links",
      "requireOnPublicDeclarations": false
    }
  },
  "specs": {
    "dir": "specs/.current",
    "releases": "specs/releases",
    "onUnavailable": "abort"
  },
  "knowledge": {
    "adapter": "none",
    "baseUrl": "",
    "project": "",
    "tokenEnv": ""
  },
  "bratishka": {
    "dashboardUrl": "",
    "repo": "",
    "botLogin": "bratishka-bot",
    "baseRef": "",
    "teams": {
      "codeReview": "",
      "qa": ""
    },
    "qaLogins": [],
    "excludeTitlePatterns": [],
    "fixCommand": "/agent",
    "spawn": {
      "adapter": "manual",
      "tokenEnv": "",
      "mcpToolPrefix": "",
      "promptFile": ""
    },
    "testingPr": {
      "titleTemplate": "Testing {dd}-{mm}-{yy}",
      "branchTemplate": "feature/testing-{dd}-{mm}-{yy}",
      "ticketKey": "",
      "deleteBranchOnCancel": false,
      "bodyFile": ""
    },
    "delegate": {
      "startStatus": "",
      "handoffStatus": "",
      "reviewerLogin": "",
      "branchPrefix": "auto",
      "maxBatch": 5,
      "acField": "",
      "promptRules": [],
      "fallbackAgentComment": false
    },
    "return": {
      "status": "",
      "addLabels": ["human-only"],
      "removeLabels": [],
      "commentLanguage": ""
    }
  }
}
```

The defaults are deliberately inert: no tracker calls, no quality gate, no
design stage, per-task review only on the tasks a tasklist routes `full`. Out of the box artel runs the pipeline and records every unconfigured gate as
`skipped` rather than `green`. Configuring a key is what turns its gate on.

`version` (integer, default `1`) identifies the config format, not the plugin version. v0.1
accepts only `1`; it exists so later formats can migrate rather than guess.

## Key reference

### Top-level

| Key | Type | Default | Allowed values / notes | Consumed by |
|---|---|---|---|---|
| `version` | integer | `1` | Identifies the config format, not the plugin version. v0.1 accepts only `1`. | Config loader, init interview (format migrations) |

### `ticket` — identifier grammar

| Key | Type | Default | Allowed values / notes | Consumed by |
|---|---|---|---|---|
| `ticket.projectKey` | string | `"PROJ"` (placeholder) | Letters and digits, no separators. Uppercase is canonical. For `check-pr-metadata` the PR-title key must match `[A-Z]+-[0-9]+`: use uppercase ASCII letters only in GitHub-host projects (`artel-pr-create` validates the title). | Ticket canonicalization, branch names, PR titles, commit subjects, Jira project key for `tracker.adapter: "jira-mcp"` |
| `ticket.pattern` | string (regex) | `"^(?:{projectKey}-)?(\\d+)(?:-p?(\\d+))?$"` | Must expose the ticket number as **capture group 1** and the optional phase as **capture group 2**. The literal token `{projectKey}` is replaced with `ticket.projectKey` before the regex is compiled. Matched case-insensitively. | Every phase-aware skill and agent; hooks that resolve the active ticket; `issue-draft`, to recognise ticket keys the source cites (passed on to `issue-scout`) |
| `ticket.phaseSuffix` | boolean | `true` | `true` \| `false` | Phase-scoped runs and artifact paths |

Positional capture groups (not named groups) are the contract, so the same pattern compiles
unchanged in Python, JavaScript and PCRE. Engines that support names may add them.

With the default pattern and `projectKey: "PROJ"`:

| Input | Ticket ID | Number | Phase |
|---|---|---|---|
| `PROJ-123` | `PROJ-123` | `123` | none |
| `PROJ-123-2` | `PROJ-123` | `123` | `2` |
| `PROJ-123-p2` | `PROJ-123` | `123` | `2` |
| `123` | `PROJ-123` | `123` | none |
| `123-2` | `PROJ-123` | `123` | `2` |

The canonical ticket ID is always `<projectKey>-<group 1>`, whatever form the caller typed. The
phase is capture group 2 or `null`.

**Phase suffix.** Tickets may carry a phase suffix meaning "phase N of this ticket": `PROJ-123-2`
is phase 2 of `PROJ-123`. Phase-scoped artifacts then live under
`<specs.dir>/<TICKET_ID>/phase-<N>/`, ticket-wide ones at `<specs.dir>/<TICKET_ID>/`. Set
`ticket.phaseSuffix: false` for projects that never split a ticket into phases: identifiers
carrying a suffix are then rejected as malformed instead of being read as a phase, and every run
is ticket-wide. Projects needing a different suffix spelling express it in `ticket.pattern`'s
second capture group; `phaseSuffix` only switches the feature on and off.

### `tracker` — where tickets come from

| Key | Type | Default | Allowed values / notes | Consumed by |
|---|---|---|---|---|
| `tracker.adapter` | string | `"none"` | `"none"` \| `"github-issues"` \| `"jira-mcp"` | Ticket fetch at pipeline start, status comments, PR↔ticket linking, `issue-draft`'s markup-dialect selection and its live ticket reads (`issue-scout`) |
| `tracker.mcpToolPrefix` | string | `""` | Required when `adapter` is `"jira-mcp"`. Full MCP tool prefix including trailing separator, e.g. `"tracker_"`. | The `jira-mcp` adapter's tool addressing, `issue-scout`'s `jira_get_issue` included |

- **`none`** — artel never talks to a tracker. The ticket description is a local file the operator
  writes (or the `artel-generate-idea` skill produces) at `<specs.dir>/<TICKET_ID>/idea.md`. Steps that
  would comment back or transition a ticket report `skipped (no tracker)`.
- **`github-issues`** — the ticket number is the issue number in the host repo; issues are read
  and commented through the `gh` CLI, which must be installed and authenticated. This is
  independent of `vcs.adapter` — `gh` is required for issues even when the VCS adapter is not
  `github-cli`.
- **`jira-mcp`** — tools are addressed as `<tracker.mcpToolPrefix>jira_get_issue`,
  `<prefix>jira_add_comment` and so on, so no server name is hardcoded anywhere in the plugin.
  `ticket.projectKey` doubles as the Jira project key. If the prefix is empty or the tools are not
  connected, the skill reports the failure and falls back to `<specs.dir>/<TICKET_ID>/idea.md` when
  that file exists; otherwise it stops and asks.

### `vcs` — where pull requests go

| Key | Type | Default | Allowed values / notes | Consumed by |
|---|---|---|---|---|
| `vcs.adapter` | string | `"github-cli"` | `"github-cli"` \| `"bitbucket-mcp"` | PR creation and update, PR description publishing, PR-comment handling |
| `vcs.mcpToolPrefix` | string | `""` | Required when `adapter` is `"bitbucket-mcp"`, e.g. `"vcs_"`. | The `bitbucket-mcp` adapter's tool addressing |
| `vcs.commitEmailPattern` | string (regex) | `""` | Optional. When set, `artel-pr-create` checks `git config --get user.email` against this regex and stops before committing when it does not match (e.g. `@adguard\.com$` for organisation repos that require corporate commit identity). Empty = no check. | `artel-pr-create` pre-flight |
| `vcs.reviewers` | array of strings | `[]` | Optional GitHub reviewer logins requested on PR creation and re-requested after the PR becomes ready or is updated. Empty = request nobody. | `artel-pr-create` |

- **`github-cli`** — the hosting platform's API is reached through the `gh` CLI, which must be
  installed and authenticated.
- **`bitbucket-mcp`** — tools are addressed as `<vcs.mcpToolPrefix>bitbucket_create_pull_request`
  and so on, so no server name is hardcoded anywhere in the plugin.

Branching, committing and pushing always use plain `git`, whatever the adapter. The adapter only
covers the hosting platform's API.

**When the adapter is unusable.** There is no local-file fallback for VCS work — a pull request
cannot be written to disk — so both failure modes stop rather than degrade:

- **Empty `vcs.mcpToolPrefix` with `adapter: "bitbucket-mcp"`** is a configuration error in the
  sense of reading rule 3: the skill reports the missing prefix and stops. Because the value is
  knowable at run start, entry-point skills check it there and refuse to start the pipeline,
  rather than failing hours later at the PR stage.
- **Adapter tools unreachable at call time** (MCP server not connected, `gh` missing or
  unauthenticated) — the skill reports what it tried to call and stops, then asks the user to fix
  the connection. Nothing already done is discarded: the branch, its commits and the spec trail
  stay in place, so the run resumes at the same stage once the adapter works, or the user opens
  the PR by hand.

### `verify` — the quality gate

| Key | Type | Default | Allowed values / notes | Consumed by |
|---|---|---|---|---|
| `verify.commands` | array of strings | `[]` | Ordered shell commands forming the full gate. Run from the host repo root; the gate stops at the first non-zero exit. | The checkpoint and final gates ([gates.md](gates.md) §1, through `verify.py checkpoint`), `deep-review`'s step-0 quality gate, `merge-conflicts`' post-resolution check |
| `verify.fast` | string | `""` | One quick command for per-edit feedback (lint/analyze of the touched scope, not the whole test suite). | Fast per-edit and verify stop-gate hooks, the task gate's fast half (`verify.py task`, the inner loop) |
| `verify.surface` | array of strings | absent | Repo-relative glob patterns (`fnmatch` semantics — `*` crosses `/`); a `!`-prefixed pattern excludes (generated files). A path counts when it matches ≥ 1 positive and 0 negative patterns; a list with only excludes implies `*` as the positive set. Absent → every changed file counts. | The per-edit and stop-gate hooks' changed-file filter |
| `verify.test` | string | `""` | One scoped test command with `{files}`, run by the task gate on the test files a task changed or added (`docs/gates.md` §1). Empty → the test half of the task gate is `skipped`. Without `{files}` it runs unscoped — the suite per task, which this key exists to avoid — and the envelope says `scoped: false`. | `verify.py task` (the inner loop) |
| `verify.testSurface` | array of strings | `["*_test.*", "test_*.*", "**/test_*.*", "*.test.*", "*.spec.*"]` | Globs (`fnmatch` semantics — a leading `*` crosses `/`, so `*_test.*` covers nested and top-level files alike, while `**/` needs a directory component; a `!` prefix excludes; only excludes imply `*`) selecting which of a task's changed paths are test files. The default names test files, never directories: `test/**` would hand helpers, fixtures, goldens and generated mocks to a runner that cannot run them. Add `!**/*.mocks.dart` or similar for generated test code. An empty list or a non-list means the default. | `verify.py task` |
| `verify.baseline` | boolean | `true` | Compare the checkpoint gate against the baseline the orchestrator records at arm time (`.artel/run/<TICKET_ID>/verify-baseline.json`, `docs/gates.md` §1); `false` → any red stage is red. Any value other than a JSON boolean is a configuration error under reading rule 3. | `verify.py checkpoint` |

Commands must be non-interactive, exit non-zero on failure, and be safe to re-run. An empty
`verify.commands` degrades the gate to `skipped` — it is never reported as `green`. An empty
`verify.fast` makes the per-edit hook a no-op.

Any command may contain the literal token `{files}`: callers that pass an explicit file scope
(the hooks; `scripts/verify.py --files`; `scripts/verify.py task`, whose `test` stage passes only
the test paths) replace it with the space-joined, shell-quoted paths, so
`"eslint {files}"` checks only what changed. A command without the token always runs unscoped. A
caller that has a scope and skips the substitution passes the literal token to the shell — a
failure that looks like findings but is an invocation bug. Exit codes `126`/`127`, a spawn
failure, or a timeout classify as an environment error (exit 2 — fix the toolchain); any other
non-zero exit is findings (exit 1).
`verify.surface` filters which changed files the hooks act on, e.g.
`["lib/**/*.dart", "!*.g.dart", "!*.freezed.dart"]` for the source project's behavior.

`setup` derives that list instead of asking for globs: it scans the project's own exclusion
settings — the linter/analyzer's exclusion settings (a Dart project's `analyzer.exclude`, an
ESLint project's ignore file or `ignorePatterns`, a TypeScript project's `tsconfig` `exclude`),
the formatter's ignore settings where the ecosystem has one (`.prettierignore`), and
generated-code signals under the source tree (gitignored generated outputs, generated-file
headers, the host's conventions doc) — proposes positives for the files the configured
`verify.fast`/`verify.test` commands cover with `!`-excludes for what those settings exclude,
and confirms the result before writing. Re-running `setup` (Revise) re-derives and shows the
diff; the setup report names the sources. With no such settings found it falls back to the
free-form question. The same scan seeds `verify.testSurface` `!`-excludes when the project has
generated test code.

### `review` — the review gates

| Key | Type | Default | Allowed values / notes | Consumed by |
|---|---|---|---|---|
| `review.perTask` | boolean | `false` | `true` raises every iteration task to the `full` route ([autonomous-run.md](autonomous-run.md) §16) — every task is then `full`, so every task's model resolves from `implementer.full`. A review of its diff runs right after its implementer returns — the `artel-reviewer` agent in task mode, Blocking / Important findings written under `## Code Review Fixes`, one fix round, no per-task re-review. `false` leaves each task on its own route — declared by the planner, raised to `full` by a sensitive path, a HITL tag on a task that reaches outside the spec trail, more than five files or an earlier deviation on its files — so `full` tasks are reviewed either way. Adds one reviewer seat per `full` task; the phase review still runs. | `feature-development`, gate 5 (`tail.md`) |
| `review.advisor` | boolean | `false` | `true` runs the gate-7 advisor adjudication after the phase/ticket review writes its fix tasks and before they are recorded ([autonomous-run.md](autonomous-run.md) §18): one `artel-advisor` dispatch per review round resolves `agents.advisor`, dispositions every open task `fix` / `defer` / `reject`, and marks deferred or rejected tasks checked with their reason. `fix` tasks stay open for the implementer; an `escalate` decision stops gate 7 for the person. Ticket-mode review only — task-mode and plan review are unchanged. | `feature-development`, gate 7 (`tail.md`) |

The phase review (`run-reviewer` after every task in the phase is done) is not configurable
here — it always runs. `review.perTask` only decides whether every task is also gated on its
own before the next one is dispatched, or only the tasks whose route is `full`.
`review.advisor` only adds the advisor decision seat inside that phase review. Any of these
values other than a JSON boolean is a configuration error under reading rule 3.

### `parallel` — concurrent worker seats

| Key | Type | Default | Allowed values / notes | Consumed by |
|---|---|---|---|---|
| `parallel.seats` | integer | `1` | A positive integer: the most worker sessions the coordinator runs at once. A boolean is not an integer, and zero, a negative number, a string or a float is a configuration error under reading rule 3 rather than a silently substituted default. Absent or `1` keeps the serial procedure exactly as it is. | The OpenCode parallel coordinator ([opencode-parallel.md](opencode-parallel.md)) |

Only the parallel path reads this key; the serial procedure never consults it. `1` is not a
degraded parallel mode but the serial one: no coordinator state, no per-task worktree, no
worker session. An unsupported OpenCode capability fails preflight before any claim or worker
is created — parallel mode is never silently pretended to be enabled
([opencode-parallel.md](opencode-parallel.md) §12).

`parallel.seats` is **worker concurrency** — how many pinned worker sessions the coordinator
runs at once — and OpenCode runs the tail inline. The parallel coordinator loop
([opencode-parallel.md](opencode-parallel.md) §13.11) reads this key at the gate and stops
before any claim or worktree when it is invalid or the capability gate refuses. What the
loop was validated against, and what remains unproven:
[opencode-parallel.md](opencode-parallel.md) §14.

### `models` — the OpenCode dispatch models

Every dispatch artel covers resolves its model from this block through `scripts/models.py`
([agents.md](agents.md) `## Models`). A site left unset passes no model, and the dispatch
inherits the caller's model. Unlike the rest of the config (reading rule 4),
the resolver reads this block at call time: a mid-run edit is picked up by the next resolve.

| Key | Type | Default | Allowed values / notes | Consumed by |
|---|---|---|---|---|
| `models.opencode` | object | `{}` | The dispatch sites; every site below is optional. Any other key under `models` is ignored, as any unknown key (reading rule 2). | `scripts/models.py` |
| `models.opencode.implementer.light` | string | `null` | An iteration task whose effective route is `light`. | `scripts/models.py`, site `implementer.light` |
| `models.opencode.implementer.full` | string | `null` | An iteration task whose effective route is `full`. | `scripts/models.py`, site `implementer.full` |
| `models.opencode.implementer.fix` | string | `null` | A fix list, first round. | `scripts/models.py`, site `implementer.fix` |
| `models.opencode.implementer.stepUp` | string | `null` | A fix list round after a failed one, and a task's one retry after its gate stayed red past `MAX_VERIFY_ITERATIONS` ([autonomous-run.md](autonomous-run.md) §5). An unset `stepUp` leaves the first-round rule (`implementer.fix`) in effect and runs no task retry. | `scripts/models.py`, site `implementer.stepUp` |
| `models.opencode.reviewer.task` | string | `null` | A task review (`full` tasks only). | `scripts/models.py`, site `reviewer.task` |
| `models.opencode.reviewer.phase` | string | `null` | A ticket / phase review, round 1. | `scripts/models.py`, site `reviewer.phase` |
| `models.opencode.reviewer.reReview` | string | `null` | A re-review after a fix round. An unset `reReview` leaves ticket mode's `reviewer.phase` in effect. | `scripts/models.py`, site `reviewer.reReview` |
| `models.opencode.reviewer.plan` | string | `null` | Plan review (gate 4.2). | `scripts/models.py`, site `reviewer.plan` |
| `models.opencode.reviewer.deepReview` | string | `null` | `deep-review`'s standalone whole-branch review. | `scripts/models.py`, site `reviewer.deepReview` |
| `models.opencode.planner.default` | string | `null` | The shared fallback for every planning dispatch: a `planner.<kind>` site that is unset resolves this one. An unset `default` leaves the dispatch inheriting the caller's model. | `scripts/models.py`, site `planner.default` |
| `models.opencode.planner.plan` | string | `null` | Drafting the architecture / implementation plan (`planner`; the `full` head of `feature-development`). | `scripts/models.py`, site `planner.plan` |
| `models.opencode.planner.tasklist` | string | `null` | Breaking the plan into tasks and drafting the tasklist (`task-planner`, `tasklist-writer`). | `scripts/models.py`, site `planner.tasklist` |
| `models.opencode.planner.research` | string | `null` | Research and context gathering for a ticket (`researcher`, `issue-scout`, `figma-analyst`). | `scripts/models.py`, site `planner.research` |
| `models.opencode.planner.analysis` | string | `null` | Requirements and framing documents (`analyst`'s PRD, `vision-writer`'s vision). | `scripts/models.py`, site `planner.analysis` |
| `models.opencode.pr-description` | string | `null` | The PR-description dispatch — `tech-writer` writing `<specs.dir>/<TICKET_ID>/pr-description.md` (`pr-description`, and `pr-create` through it). | `scripts/models.py`, site `pr-description` |
| `models.opencode.agents.<name>` | string | `null` | Every other agent dispatch, by agent name (`[a-z0-9-]+`). An entry for a name that has a site of its own — `implementer`, `reviewer`, or any analytical agent (`planner`, `task-planner`, `tasklist-writer`, `researcher`, `analyst`, `vision-writer`, `figma-analyst`, `issue-scout`) — is ignored; those resolve by that site. | `scripts/models.py`, site `agents.<name>` |

The `planner` family is the one place a site falls back inside the block rather than to the
caller's model: `planner.<kind>` resolves the kind's own value, and an unset kind resolves
`planner.default`. So `"planner": {"default": "tokenguard/gpt-6.1-sol"}` puts all of the
planning work on one model, and naming a kind on top of it carves out the exceptions. The
other sites take only their own value. The resolver applies the fallback, so a dispatch makes
one call whatever the kind — unlike `implementer.stepUp` and `reviewer.reReview`, whose
first-round rules the calling skill applies by passing no `--model`
([agents.md](agents.md) `## Models`).

Every value is a concrete `provider/model` with an optional `#variant`: exactly one `/`, no
whitespace, non-empty halves, at most one `#` after the model half with a non-empty variant —
`tokenguard/opus-5.5`, `tokenguard/deepseek-flash#xhigh`. A malformed value is a configuration
error under reading rule 3, caught when that site resolves.

**`#variant` is the effort lever.** OpenCode's variants are named options for one model — "often
used for reasoning effort or token budgets" (OpenCode V2, Models) — and OpenCode selects one per
run, session, agent or command, never on the root default. A site value is exactly such a
selection for one dispatch, so per-agent and per-dispatch effort needs no key of its own: name
the variant in that site's model and nothing else changes. Variant names come from the selected
model's catalog metadata, and `low` / `high` / `max` do not exist on every model. An unknown
variant is a model-resolution error, so check the name against the catalog: the parallel adapter
refuses it as `unresolved_model` and names the installed variants, while an ordinary dispatch is
refused by OpenCode and then re-dispatched once without the model
([agents.md](agents.md) `## Models`, step 4) — it runs on the caller's model, not at the effort
that was asked for.

### `guard` — the platform guard's escape hatch

| Key | Type | Default | Allowed values / notes | Consumed by |
|---|---|---|---|---|
| `guard.extraReadTools` | array of strings | `[]` | Tool-name substrings the `vcs_guard` hook treats as reads even when their verb is unrecognized. Matched case-insensitively. Covers both the VCS and the tracker domain. A non-list value is ignored — the hook coerces it to `[]`; unlike a skill, a hook cannot stop a run. | `hooks/vcs_guard.py` |

The `vcs_guard` hook denies any call that **writes** to a platform other than the one
`vcs.adapter` (for pull requests) or `tracker.adapter` (for issues) declares. It classifies a
call by extracting its verb positionally — the first recognized verb among an MCP tool name's
`_`-separated segments after the platform segment, or the subcommand following the noun for
`gh`. A verb it does not recognize is **denied**, so a tool name nobody anticipated cannot
become the hole in the guarantee. `guard.extraReadTools` is the escape: list a tool there and
the guard treats it as a read when its verb is unrecognized. It never rescues a recognized
write.

Each entry is matched as a **bare case-insensitive substring** of the call's label (an MCP tool
name, or `gh <noun> <verb>`) — there is no anchoring and no wildcard syntax, so entries should
be **full tool names**. A fragment as short as `"_"` matches every unknown call and retires the
fail-closed rule for all of them; it still cannot un-guard a call whose verb is a recognized
write.

**Where the guarantee stops.** The hook inspects `gh` subcommands over pull requests, repos,
releases, aliases and `api` (plus `gh issue` for the tracker domain), and tools whose **name**
carries a platform token (`bitbucket`, `github`, `jira`). It does not inspect `git push`, other
`gh` subcommands (`gist`, `secret`, `variable`, `label`, `workflow`, `project`), a `gh` alias
created before the guard existed, or direct HTTP (`curl` against a platform API). Those reach
the platform unguarded.

`tracker.adapter: "none"` — and an absent `tracker` section — leaves the tracker domain
unenforced: no declared home means nothing to protect. `vcs.adapter` has no `none` value, so
the VCS domain is always enforced. An adapter value that is **declared but unrecognized** (say
`"github"`, a typo for `"github-cli"`) does not unguard its domain: it matches no platform, so
every platform write in that domain is denied until the value is fixed. A guard that fails
closed on an unknown verb must not fail open on a malformed value of the key it enforces.

### `setup` — post-branch setup

| Key | Type | Default | Allowed values / notes | Consumed by |
|---|---|---|---|---|
| `setup.commands` | array of strings | `[]` | Ordered shell commands run once after a ticket branch is created (dependency install, code generation). Same execution rules as `verify.commands`: run from the host repo root, non-interactive, stop at the first non-zero exit. | `init-branch`'s post-branch setup step; `move-to-worktree` (in the new worktree) and `return-from-worktree` (in the main checkout) |

An empty list silently skips the step — a project whose toolchain needs nothing after a branch
switch simply leaves it unset.

### `language` — output languages

| Key | Type | Default | Allowed values / notes | Consumed by |
|---|---|---|---|---|
| `language.docs` | string | `"en"` | IETF BCP 47 code, e.g. `"en"`, `"es"`, `"de"` | Spec-trail artifacts under `specs.dir` |
| `language.pr` | string | `"en"` | Same | PR body, tracker comments, drafted issues |

Neither key affects commit messages or code identifiers — those follow the host repo's own
conventions.

The PR **title** is always English — `language.pr` never applies to it.

### `design` — optional design stage

| Key | Type | Default | Allowed values / notes | Consumed by |
|---|---|---|---|---|
| `design.figma` | boolean | `false` | `true` \| `false` | The Figma analysis stage and its agent; `issue-scout`'s frame-name reads for a drafted issue |

`true` enables the design-analysis stage. Even then it is runtime-optional: with no Figma MCP
connected the stage skips silently and the pipeline continues.

### `docs` — API documentation

The keys `/artel-dartdoc` reads ([dartdoc.md](dartdoc.md)). All optional; a host that documents no
public Dart API leaves the block out. Every key is read by the skill at call time; there is no
engine loader.

| Key | Type | Default | Allowed values / notes | Consumed by |
|---|---|---|---|---|
| `docs.dartdoc.enabled` | boolean | `false` | `true` starts the stage. Unset or `false`: `/artel-dartdoc` says the stage is not configured and stops. | `artel-dartdoc` |
| `docs.dartdoc.paths` | array of strings | `[]` | Repo-relative paths the inventory covers. Empty: the invocation's paths, or the package root. | `artel-dartdoc` |
| `docs.dartdoc.analyzeCommand` | string | `"fvm dart analyze --fatal-warnings --fatal-infos"` | The focused analyzer command, run once before the documentation command. A missing tool is reported blocked, never passed. | `artel-dartdoc`, `artel-dartdoc-writer` |
| `docs.dartdoc.docCommand` | string | `"fvm dart doc --validate-links"` | The documentation generation and link validation, run from the package root. Empty: skipped and reported as not configured. | `artel-dartdoc`, `artel-dartdoc-writer` |
| `docs.dartdoc.requireOnPublicDeclarations` | boolean | `false` | `true`: every public declaration in the inventory must carry a documentation comment; a getter and its setter count as one unit. | `artel-dartdoc`, `artel-dartdoc-writer` |

`verify.fast` is the repository's own focused gate and runs on the touched paths alongside these
commands. Analyzer rules such as `public_member_api_docs` are used only when the host configures
them; the stage never changes lint policy itself.

### `specs` — the spec trail

| Key | Type | Default | Allowed values / notes | Consumed by |
|---|---|---|---|---|
| `specs.dir` | string | `"specs/.current"` | Repo-relative path, no leading `/`, no `..` segments | Every artifact read and write |
| `specs.releases` | string | `"specs/releases"` | Repo-relative path, no leading `/`, no `..` segments. Sits alongside `specs.dir`, not inside it — release scope spans multiple tickets. | Release-scope QA/validation runs (`R-<RELEASE_ID>` identifiers) — `qa` and `artel-validator` agents |
| `specs.onUnavailable` | string | `"abort"` | `"abort"` \| `"local"`. The headless answer when kartoteka is this project's spec store and cannot be reached: stop, or work locally and let `/artel-migrate-specs` move the documents in later. Interactive runs always ask instead. | Headless runs of every skill that resolves the spec store ([spec-storage.md](spec-storage.md) §5.4) |

The trail is `<specs.dir>/<TICKET_ID>/` for ticket-wide artifacts, `<specs.dir>/<TICKET_ID>/phase-<N>/`
for phase-scoped ones, and `<specs.dir>/.active_ticket` for the in-flight identifier.
Release-scope artifacts (`R-<RELEASE_ID>` identifiers) live under `<specs.releases>/` instead:
`<specs.releases>/<RELEASE_ID>.md` (the release definition) and `<specs.releases>/<RELEASE_ID>/qa.md`
(the combined QA report). With knowledge.adapter "kartoteka" the spec trail is not kept here at
all: kartoteka's artifact store holds it, and `<specs.dir>` keeps only .active_ticket and gate
evidence text ([spec-storage.md](spec-storage.md)).

### `knowledge` — the institutional-memory mirror

| Key | Type | Default | Allowed values / notes | Consumed by |
|---|---|---|---|---|
| `knowledge.adapter` | string | `"none"` | `"none"` \| `"kartoteka"` | The `knowledge_mirror` hook; the read half below (`analyst`, `researcher`, `issue-draft` through `issue-scout`); the task queue |
| `knowledge.baseUrl` | string | `""` | Required when `adapter` is `"kartoteka"`. Origin only, no trailing path — e.g. `http://127.0.0.1:8734`, or a hosted daemon's `https://` origin. | The `knowledge_mirror` hook's request addressing; `scripts/spec_store.py` |
| `knowledge.project` | string | `""` | Required when `adapter` is `"kartoteka"`. The kartoteka project this repository's trail, queue and consultations belong to: lowercase kebab-case, `^[a-z0-9][a-z0-9-]*$`, e.g. `adguard-wallet`. Must be registered in the daemon's database — `kartoteka project add <name>`, once, on the daemon machine. No default; see below. | Every kartoteka call: the `knowledge_mirror` hook's request body, `related`, the scoped reads, `task_create` / `task_ready`; the `issue-draft` consultation (`issue-scout`) |
| `knowledge.tokenEnv` | string | `""` | Optional. The **name** of the environment variable holding a kartoteka bearer token — never the token itself; `[A-Za-z_][A-Za-z0-9_]*`, conventionally `KARTOTEKA_TOKEN`. Needed when the daemon has `[auth] enabled = true` (kartoteka 0.32.0; every hosted daemon). Empty, or naming a variable that is unset, sends the request unauthenticated. See below. | The `knowledge_mirror` hook's `Authorization` header; the `using-artel` host status (set or not, never the value); `scripts/spec_store.py` — which needs a CLI-minted token even where the MCP session signs in with GitHub (kartoteka 0.42.0) |

- **`none`** — nothing is mirrored. The spec trail stays on disk, exactly as it always has.
- **`kartoteka`** — kartoteka's artifact store is this project's spec store
  ([spec-storage.md](spec-storage.md)): spec documents are written there and nowhere else,
  and `<specs.dir>` keeps only `.active_ticket` and gate evidence text. When kartoteka cannot be
  reached, a run asks before saving anything locally (headless: `specs.onUnavailable`), and
  `/artel-migrate-specs` moves local trails in. The `tool.execute.after` mirror hook still posts
  files written on the files path — `--local`, or a run the user allowed to work locally —
  best-effort as before: it never blocks and never retries.

Which artifacts are mirrored, and which are deliberately not, is fixed in the hook rather than
configured: the deliberation documents (`prd.md`, `plan.md`, `adr.md`, `review.md`, …) go, and
gate evidence, machine-readable findings, derived reports and transient adapter state do not.
Everything under `.artel/` is outside `<specs.dir>` and never leaves the machine.

**`knowledge.project` names the namespace.** Since kartoteka 0.31.0 one daemon can serve several
projects out of one database, and it refuses any write that does not say which project it
belongs to — a guessed project would append to another project's deliberation trail, and nothing
later undoes that. So there is deliberately no default: kartoteka removed its own for that reason
and artel does not reinvent one. The value travels on every call artel makes — the mirror hook's
request body, `related(<project>, …)`, `task_create` and `task_ready`, and as a scope on the
reads (`search_knowledge`, `index_status`, `task_list`, `artifact_list`), so that a daemon
serving several projects answers for this one. The name must be **registered** in the database
the daemon serves: `kartoteka project add <name>`, once, on the machine running it
(`kartoteka ingest` registers its own config's project already, so this matters for a project
kartoteka indexes nothing for — an artifact trail and a task list, no sources). An unregistered
name is refused, not created — a typo opens no namespace — with a message naming that command;
the hook logs the refusal as a `reject`, and the agents record it (`docs/task-queue.md` §1,
`docs/knowledge-consultation.md` §2).

An adapter of `"kartoteka"` with an empty `baseUrl`, or with a `project` that is empty or
outside the grammar, is a configuration error under reading rule 3, but the hook **reports it to
`.artel/run/.hooks/knowledge-mirror.log` and continues** rather than stopping the run. The
agents do the same on their side: they consult nothing and record
`kartoteka is configured for this project but knowledge.project is not set`
(`docs/knowledge-consultation.md` §1), and the queue takes its fallback path with the same
record (`docs/task-queue.md` §1).

**`knowledge.tokenEnv` names the credential and never holds it.** Since kartoteka 0.32.0 a
daemon may leave loopback, and when it does — or whenever its operator sets
`[auth] enabled = true` — every request on its port needs `Authorization: Bearer ktk_…`, reads
included; a missing, revoked or expired token answers `401`. The token is one machine's
credential and this file is committed team configuration, so the config carries only the name
of the environment variable that holds it. The operator mints one per host that runs artel, on
the daemon machine — `kartoteka token add <principal> --note "artel hook"`, printed once — and
each host exports it: `export KARTOTEKA_TOKEN=ktk_…`. The hook then sends the header, and every
artifact it writes records that principal beside the (still null) `author_agent`. What a `401`
becomes in the mirror log depends on what the hook had: with a token, `reject … HTTP 401`, naming
the variable — the token was refused, so `kartoteka token list` on the daemon host; with none,
`misconfigured`, naming `knowledge.tokenEnv` when it is empty or the unset variable when it is
not. A named variable that is unset is **not** an error by itself: the request goes out without
a header, and a daemon with `[auth]` off accepts it — so one committed config serves a laptop
talking to a loopback daemon and a host talking to a hosted one. The token never reaches the
log or the session context on any path, and two more `misconfigured` lines guard that promise:
a value with whitespace or control characters (a file exported with its second line) is reported
by the variable's name before any header exists, and a token is never sent over plaintext
`http://` to a host that is not loopback — kartoteka refuses a non-loopback bind without TLS, so
such a `baseUrl` is a proxy's upstream port reached directly; use the `https://` origin. Both
send nothing.

The MCP session takes the same variable through the client's own expansion: a remote server
under `mcp.servers` in `opencode.json` carries
`"headers": {"Authorization": "Bearer {env:KARTOTEKA_TOKEN}"}`, reads the export at session
start, and so shares one variable with the hook — the full entry is
[opencode.md](opencode.md#kartoteka-behind-a-token). `tokenEnv` itself is read by the hook and
the `using-artel` host status only; nothing in the read half or the task queue consults it —
those go over MCP, whose token is wired where the server is.

#### The read half

`knowledge.adapter` gates three things, not one. Beyond the mirror above, it declares that this
project's agents may **consult** kartoteka before working: the `analyst` before its interview,
the `researcher` during its scan, and `issue-draft` before it drafts, through the `artel-issue-scout` agent — the
full contract is `docs/knowledge-consultation.md`. The third is the task queue —
`#### The task queue` below.

Reading goes over kartoteka's **MCP tools** (`search_knowledge`, `related`, `index_status`),
not over `baseUrl`. There is no MCP URL in this config: the host wires the kartoteka MCP server
into its own session — with its bearer header in the server's `headers`, when the
daemon has `[auth]` on — and `knowledge.adapter` says whether this project wants it used. So the
config declares intent and the session supplies capability, and the two can disagree:

| `--local` | `knowledge.adapter` | kartoteka MCP tools | Behavior |
|---|---|---|---|
| **yes** | either | either | No consultation. Recorded as `local-only run requested` |
| no | `none` / absent | absent | No consultation, silently |
| no | `none` / absent | present | No consultation, silently — an undeclared capability is not used |
| no | `kartoteka` | present | **Consult and cite** |
| no | `kartoteka` | **absent** | No consultation, and the agent records that it was configured but unavailable |

The fourth row is the working configuration; the fifth is the one worth knowing about, because
it is how a correct `.artel/config.json` still produces no citations — the MCP server is not
wired into the session, or is wired without the token a daemon with `[auth]` on requires, so
the session never connects. The agent says so in its own output rather than leaving you to
guess.

The third row is why the adapter still matters when the tools are present: kartoteka's daemon
may serve several projects out of one database, and `knowledge.project` is what names this one
on every call. A project that has not declared the adapter has declared no project either, so
an index wired up for some other checkout is never consulted for this one.

**Nothing in the read half writes**, and agents never read this ticket's own `prd.md` or
`plan.md` back from kartoteka — those are read from disk, because kartoteka's copy is a
best-effort mirror that can lag.

#### The task queue

The same key gates a third thing, and this one does write. With the adapter on and the
tools present, the tasklist is mirrored into kartoteka's task store as it is written, and
`implementer` claims its next iteration task from there instead of scanning `tasklist.md`.
The full contract is `docs/task-queue.md`; its §1 resolves the gate exactly as the read
table above does, with the two `none` rows collapsed into one.

Four more **MCP tools** carry it, wired into the session the same way and named nowhere in
this config:

| Tool | Used for |
|---|---|
| `task_create` | mirroring one tasklist row into the queue (idempotent on title) |
| `task_ready` | claiming the next ready task for this actor |
| `task_update` | reporting a task `done`, `blocked` or released back to `ready`; moving a fix-section row `in_progress` |
| `task_list` | reading the ticket's rows, for promotion and for an empty-queue report |

Absent tools degrade the same way the read half's do: the run continues from `tasklist.md`
and records that it did. Only iteration work is ever offered: gate-remediation sections
and `## Final Verification` are recorded as rows but always worked from the file
(`docs/task-queue.md` §6).

#### The conversational front doors

The same key admits two skills a person invokes from the conversation rather than the pipeline:
[`knowledge`](skills-reference.md#knowledge) (read: `search_knowledge`, `related`,
`index_status`, a non-active ticket's `artifact_list` / `artifact_get`) and
[`tasks`](skills-reference.md#tasks) (write: `task_list`, `task_create`, `task_update`). Both
resolve the table above without its `--local` row — a person invoking them has asked for
kartoteka — and both **refuse** rather than degrade: adapter `none` stops with a pointer to
`/artel-setup`, absent tools stop with the "configured but not available" message. There is no
override flag, for the third row's reason. `issue-draft` is a third skill a person invokes from
the conversation and consults the same key, but it is the exception to both of those rules: it
takes `--local` and resolves the table above in full, and where these two refuse, it degrades — kartoteka is reported off and the scout's other sources
still run — because a person asked it for a draft, not for the index.
The `using_artel` `session.hook("context")` hook reads the key too, only to tell the injected
router whether those two routes are live.

### `bratishka` — the review-duty service

| Key | Type | Default | Allowed values / notes | Consumed by |
|---|---|---|---|---|
| `bratishka.dashboardUrl` | string | `""` | Origin only, no trailing path — e.g. `https://bratishka.example.internal`. Empty: no live task view. Read-only and internal; an unreachable origin is reported and the run continues. | The board's live-task section; task correlation in `request-fix` and `testing-pr` |
| `bratishka.repo` | string | `""` | `owner/name`. Empty: resolve from `gh repo view --json nameWithOwner`. The queue is repo-scoped — the bot account's PRs elsewhere are not this project's work. | Every skill and `scripts/bratishka.py` |
| `bratishka.botLogin` | string | `"bratishka-bot"` | The PR author the queue is built from. | Queue classification, testing-PR detection |
| `bratishka.baseRef` | string | `""` | Empty: the repo's default branch from `gh repo view`. | Testing-PR planning, `update-branch`, merge notes |
| `bratishka.teams.codeReview` | string | `""` | Team slug whose `APPROVED` review counts as a code review. Empty: any `APPROVED` not from the bot and not from a configured QA login. | Approval classification |
| `bratishka.teams.qa` | string | `""` | Team slug whose `APPROVED` review counts as QA approval. | Approval classification, `merge-approved` |
| `bratishka.qaLogins` | array of strings | `[]` | Fallback when the QA team cannot be read (`read:org` missing). Empty with `teams.qa` set and unreadable: the testing-PR plan reports `qa_team_unreadable` and the QA state is never called "not approved". | Approval classification |
| `bratishka.excludeTitlePatterns` | array of strings | `[]` | Case-insensitive substrings, or regexes prefixed `re:`, that drop a bot PR from the queue — for a repo that shares the bot account with scheduled automation (dependency bumps). | Queue construction |
| `bratishka.fixCommand` | string | `"/agent"` | The command word the bot recognizes. | `request-fix` |
| `bratishka.spawn.adapter` | string | `"manual"` | `"manual"` \| `"client-api"` \| `"mcp"` — how the testing-PR coder task is started. `"client-api"` needs `spawn.tokenEnv`, `"mcp"` needs `spawn.mcpToolPrefix`; without them it falls back to `"manual"`. | `testing-pr` |
| `bratishka.spawn.tokenEnv` | string | `""` | The **name** of the env var holding a client-API token with `tasks:write,tasks:read`; never the token itself. Required for `client-api`. | `testing-pr` |
| `bratishka.spawn.mcpToolPrefix` | string | `""` | MCP tool prefix for `spawn_task` / `get_task` / `get_task_result`, including any trailing separator. Required for `mcp`. | `testing-pr` |
| `bratishka.spawn.promptFile` | string | `""` | Path to a Markdown override for the coder prompt — absolute, or relative to the engine's working directory. Empty: the built-in shape. Rendered with a closed `{placeholder}` vocabulary ([the contract](../skills/artel-bratishka-testing-pr/assets/coder-prompt.md)); an unknown one is `invalid_config`, an unreadable file `missing_config`, and the text must carry `Run id: {run_id}`. | `testing-pr` |
| `bratishka.testingPr.titleTemplate` | string | `"Testing {dd}-{mm}-{yy}"` | Tokens: `{dd}`, `{mm}`, `{yy}` (two-digit year), `{yyyy}`. Rendered with the local date. | `testing-pr`, `cancel-testing-pr`, `status` |
| `bratishka.testingPr.branchTemplate` | string | `"feature/testing-{dd}-{mm}-{yy}"` | Same tokens. | `testing-pr`, `cancel-testing-pr` |
| `bratishka.testingPr.ticketKey` | string | `""` | Optional Jira key (`^[A-Z]+-[0-9]+$`). When set, the rendered title is prefixed with the key (`AW-1 Testing 03-11-26`) and the branch gains it after its path prefix (`feature/AW-1-testing-03-11-26`), so `check-pr-metadata` and Jira-keyed preview matching pass. Empty keeps the bare date-templated title; hosts whose metadata check requires a key set it. | `testing-pr`, `testing-pr-local/open/verify`, `cancel-testing-pr`, `status` |
| `bratishka.testingPr.deleteBranchOnCancel` | boolean | `false` | Current practice leaves the branch; deletion is opt-in (`cancel-testing-pr --delete-branch`). | `cancel-testing-pr` |
| `bratishka.testingPr.bodyFile` | string | `""` | Path to a Markdown override for the testing-PR body, resolved like `spawn.promptFile`. Empty: the built-in eight-part shape. Same closed vocabulary and failure kinds ([the contract](../skills/artel-bratishka-testing-pr/assets/testing-pr-body.md)). | `testing-pr` |
| `bratishka.delegate.startStatus` | string | `""` | The status name meaning "work has started", matched **exactly** against the available transitions. Empty: resolve the `start` intent from the alias lists in [tracker-status.md](tracker-status.md). An explicit value never falls back to an alias. | `delegate` |
| `bratishka.delegate.handoffStatus` | string | `""` | The status name meaning "ready for review". Empty: resolve the `handoff` intent from the same alias lists. A project with no such status is asked about, never guessed. | `delegate` |
| `bratishka.delegate.reviewerLogin` | string | `""` | GitHub login requested as reviewer on every delegated pull request. **Empty (the default): no reviewer is requested and no login is resolved** — never `gh api user`, never the ticket's reporter or assignee. A configured login is the only source; a missing one is a gap closeout reports. After the PR becomes ready or a send-back task lands, the skill re-requests the same login. | `delegate` |
| `bratishka.delegate.branchPrefix` | string | `"auto"` | `"auto"` \| `"feature"` \| `"bugfix"` \| `""`. `"auto"` derives `bugfix` from a defect issue type and `feature` otherwise; an explicit value is used verbatim; `""` disables the prefix and keeps the `KEY-slug` name. The planned branch is `<prefix>/<KEY>-<slug>[-v<N>]` and `delegate-closeout --branch` checks the bot's head against it. | `delegate` |
| `bratishka.delegate.maxBatch` | integer | `5` | A batch larger than this is reported with its count and asked about before spawning: each issue is a full agent run. | `delegate` |
| `bratishka.delegate.acField` | string | `""` | Jira custom-field id holding the acceptance criteria, e.g. `customfield_10000`. Empty: the description's `## AC` / `## Acceptance criteria` section is used instead. Neither present → no `Acceptance criteria` block in the prompt; criteria are never invented. | `delegate` |
| `bratishka.delegate.promptRules` | array of strings | `[]` | Repository-convention bullets appended verbatim to every delegated task's constraints, one bullet each. Empty by default; a host ships its own rules here rather than the engine hardcoding any. | `delegate` |
| `bratishka.delegate.fallbackAgentComment` | boolean | `false` | Opt-in fallback when the task surface is unavailable but an open pull request for the key exists: post the prompt as a line-anchored `/agent` comment on that PR and poll for the bot's summary comment. It cannot create a PR and cannot move the ticket. | `delegate` |
| `bratishka.return.status` | string | `""` | The status name a handed-back task goes to, matched **exactly** against the available transitions. Empty: resolve the `return` intent from the alias lists in [tracker-status.md](tracker-status.md). An explicit value never falls back to an alias. | `return-to-human` |
| `bratishka.return.addLabels` | array of strings | `["human-only"]` | Labels the hand-back adds to the ticket: the marker that stops the task being read as bot work. A label the ticket already carries is reported and not re-added; a blank label is `invalid_config`. | `return-to-human` |
| `bratishka.return.removeLabels` | array of strings | `[]` | Labels the hand-back removes, for a host whose bot owns a work label of its own. A label the ticket never carried is reported and not removed; naming the same label in both lists is `invalid_config`. | `return-to-human` |
| `bratishka.return.commentLanguage` | string | `""` | `"en"` \| `"ru"` \| `""`. The language of the **ticket** comment the hand-back leaves; empty means `language.pr`, the key that already owns tracker comments. The pull request's close comment is always English, like the PR title. A value outside the pair is `invalid_config`. | `return-to-human` |

The block is optional, like [knowledge](#knowledge--the-institutional-memory-mirror), and
every key has a working default. `repo` and `baseRef` fall back to `gh repo view`; `botLogin`
has a real default. The team-dependent verdicts are `unknown` when a team is set but cannot be
read (no `read:org`), and `unknown` is never treated as approved: an empty `teams.qa` with no
`qaLogins` is likewise `unknown`, while an empty `teams.codeReview` falls back to any non-bot
approval that is not a QA login. `dashboardUrl` is a read-only observation channel: when it is
empty or unreachable, the skills lose the live task view and the task correlation, and
everything else works. `spawn.adapter` stays `manual` until a token or an MCP server is
configured: the prompt is printed and copied, `/spawn` is opened, and the task is found by its
`Run id:` marker. The full day contract — approval model, queue buckets, testing-PR body, fix
loop, merge rules, the hand-back — is [bratishka-duty.md](bratishka-duty.md).

`spawn.promptFile` and `testingPr.bodyFile` are **overrides**, not reserved keys. Empty, which is
the default, the engine composes the coder prompt and the testing-PR body in their fixed built-in
shape. A path to a Markdown file replaces that text: the engine renders it with a closed
`{placeholder}` vocabulary and the coder uses the result verbatim, an unknown placeholder fails as
`invalid_config`, and an unreadable file fails as `missing_config`. A prompt override must keep a
`Run id:` line, because the run is correlated with its pull request by that marker alone. Both
vocabularies ship as the contract under
[skills/artel-bratishka-testing-pr/assets](../skills/artel-bratishka-testing-pr/assets/coder-prompt.md).

### App automation — owned by the host project

There is no `runtime` block. Artel ships no launcher, no UI driver and no transient-scaffold
commands: app automation belongs to the host project, which carries its own automation skill and
commands (for example `.agents/skills/<name>/SKILL.md`, `.opencode/skills/<name>/SKILL.md`, its
`AGENTS.md`, and its project commands). When a run or an agent needs the app built, launched,
driven or screenshotted, it uses that skill and follows that skill's own evidence and verdict
contract; artel configures nothing and gates nothing on it. Each host project is expected to
provide its own automation surface — an absent one simply means the app is not driven.

This also means the pipeline has no `RUNTIME_OK` gate, no `runtime/observation.md` evidence and no
automation-removal step: a host automation skill that needs a scaffold owns its own add/remove
lifecycle, and its evidence stays under its own contract (for adguard-wallet, `.agent-run/`). A
host config that still carries the old `runtime` block is inert — the loader ignores unknown keys,
and nothing reads them.

## A filled example

A hypothetical TypeScript project tracked in Jira, shipped through GitHub:

```json
{
  "version": 1,
  "ticket": {
    "projectKey": "PROJ",
    "pattern": "^(?:{projectKey}-)?(\\d+)(?:-p?(\\d+))?$",
    "phaseSuffix": true
  },
  "tracker": {
    "adapter": "jira-mcp",
    "mcpToolPrefix": "tracker_"
  },
  "vcs": {
    "adapter": "github-cli",
    "mcpToolPrefix": "",
    "commitEmailPattern": "",
    "reviewers": []
  },
  "verify": {
    "commands": [
      "npm run lint",
      "npm run typecheck",
      "npm test -- --run"
    ],
    "fast": "npm run lint -- --cache",
    "surface": ["src/**", "!src/generated/**"]
  },
  "review": {
    "perTask": true,
    "advisor": true
  },
  "parallel": {
    "seats": 2
  },
  "models": {
    "opencode": {
      "implementer": {
        "light": "tokenguard/sonnet-5",
        "full": "tokenguard/opus-5.5",
        "fix": "tokenguard/opus-5.5",
        "stepUp": "tokenguard/fable-5#high"
      },
      "reviewer": {
        "task": "tokenguard/sonnet-5",
        "phase": "tokenguard/opus-5.5",
        "reReview": "tokenguard/sonnet-5",
        "plan": "tokenguard/opus-5.5",
        "deepReview": "tokenguard/fable-5"
      },
      "planner": {
        "default": "tokenguard/deepseek-flash",
        "plan": "tokenguard/gpt-6.1-sol",
        "tasklist": "tokenguard/gpt-6.1-sol",
        "analysis": "tokenguard/gpt-6.1-sol",
        "research": "tokenguard/gemini-3-pro"
      },
      "pr-description": "tokenguard/sonnet-5",
      "agents": {
        "qa": "tokenguard/sonnet-5",
        "advisor": "tokenguard/opus-5.5"
      }
    }
  },
  "guard": {
    "extraReadTools": []
  },
  "setup": {
    "commands": ["npm ci"]
  },
  "language": {
    "docs": "en",
    "pr": "es"
  },
  "design": {
    "figma": true
  },
  "specs": {
    "dir": "specs/.current",
    "releases": "specs/releases"
  },
  "knowledge": {
    "adapter": "kartoteka",
    "baseUrl": "http://127.0.0.1:8734",
    "project": "acme-web",
    "tokenEnv": "KARTOTEKA_TOKEN"
  },
  "bratishka": {
    "dashboardUrl": "https://bratishka.example.internal",
    "repo": "owner/repo",
    "botLogin": "bratishka-bot",
    "baseRef": "main",
    "teams": {
      "codeReview": "code-review-team",
      "qa": "team-slug"
    },
    "qaLogins": [],
    "excludeTitlePatterns": ["chore(deps):"],
    "fixCommand": "/agent",
    "spawn": {
      "adapter": "manual",
      "tokenEnv": "",
      "mcpToolPrefix": "",
      "promptFile": ""
    },
    "testingPr": {
      "titleTemplate": "Testing {dd}-{mm}-{yy}",
      "branchTemplate": "feature/testing-{dd}-{mm}-{yy}",
      "ticketKey": "",
      "deleteBranchOnCancel": false,
      "bodyFile": ""
    },
    "delegate": {
      "startStatus": "In Progress",
      "handoffStatus": "Code Review",
      "reviewerLogin": "",
      "branchPrefix": "auto",
      "maxBatch": 5
    }
  }
}
```

The command strings are illustrations, not requirements. A Makefile-driven project would write
`"commands": ["make verify"]` instead; any toolchain works as long as the commands are
non-interactive and exit non-zero on failure. The `models.opencode` values are illustrations too —
any `provider/model` the OpenCode host serves works.

## When the config is missing

There is no bundled fallback file — absence is a defined state, not an error.

- **The entry point** (`feature-development`) finds no `.artel/config.json` and invokes
  the `artel-setup` skill (`/artel-setup`), which interviews for ticket grammar, tracker, VCS, verify
  commands and languages (plus optional extras), writes `.artel/config.json`, and returns
  control so the requested run continues. The interview happens once per repo; afterwards the
  file is edited by hand, or revised via `/artel-setup`.
- **À-la-carte stage skills** never interview. They run against the defaults above and note in
  their report that no config was found, so a single stage invocation is never blocked by a
  missing file.

## Precedence

1. **Explicit user instruction in the session** — highest. "Skip verification this run", "open the
   PR against `release/3.2`", "write the PR description in English" override the config for that
   session only. Overrides are never written back to `.artel/config.json`; a durable change is an
   explicit edit the user asks for.
2. **`.artel/config.json`** — the project's standing answer.
3. **Built-in defaults** — the default config above, applied per key.
