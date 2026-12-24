# Artel — design

*Status: draft v0.1 · 2026-07-27*

## Context

A production Flutter project accumulated a complete autonomous feature-development setup inside
its `.claude/` directory: orchestrator skills, a crew of agents, quality-gate hooks, operator
documentation, and a deterministic CLI. The system was designed and hardened iteratively (specs
and plans preserved in that repo under `docs/superpowers/`). It works: a Jira ticket goes in, a
Bitbucket PR comes out, one approval pause in between.

Artel extracts the **project-agnostic core** of that system into a Claude Code plugin so any
project can install it from a GitHub marketplace repo.

## Goals

1. **One-command install** — `/plugin marketplace add <owner>/artel` → `/plugin install artel@artel`,
   works in any repo regardless of language or toolchain.
2. **Keep the workflow's shape** — the pipeline stages, the spec trail
   (`specs/.current/<TICKET>/`), the single approval pause, the quality gates, resumability.
3. **Genericize, don't fork** — project-specific facts (ticket grammar, tracker, VCS host,
   verify commands, language conventions) become **configuration**, not edits to skill bodies.

## Non-goals

- Porting the informational Flutter/Dart reference skills (the `flutter-*` / `dart-*` how-to
  and conventions guides) — those seed the **likbez** companion plugin (separate repo).
  Workflow skills that merely carry a Flutter/wallet name (`flutter-inner-loop`,
  `wallet-review`) **are** in artel's scope, in genericized form. App automation
  (`run-app`, `drive-app`, the scaffold add/remove pair) is not: each host project carries its
  own automation skill and commands.
- Windsurf mirroring (`move-to-windsurf` / `restore-from-windsurf`) — tooling quirk of the
  source repo.
- Building a hosted service or GUI. Artel is files in a plugin: skills, agents, hooks, docs.

## Architecture

The plugin follows OpenCode's plugin layout. The canonical source is the artifact: skills live
under `skills/artel-<name>/` and agents under `agents/artel-<name>.md`, carrying their installed
names, because OpenCode discovers them from flat config directories with no plugin namespace. A
bridge plugin (`opencode/plugin/artel.ts`) binds the Python hook layer to OpenCode's plugin
events, and the Markdown addresses the install root through the `${ARTEL_ROOT}` token, baked
into the installed copy at install time. Nothing is translated on the way in — layout, install
and bridge: [opencode.md](opencode.md); the hook wire format is artel's own ABI
([hooks/README.md](../hooks/README.md)).

### Components

| Layer | Contents | Source of truth ported from |
|---|---|---|
| Entry points | `artel-feature-development` (one orchestrator; sizing picks the head) | orchestrator skills |
| Stage skills | `artel-analysis`, `artel-researcher`, `artel-planner`, `artel-tasklist`, `artel-implementer`, `artel-run-reviewer`, `artel-qa`, `artel-docs-update`, `artel-validate`, `artel-pr-description`, `artel-pr-create`, `artel-sync-phases`, `artel-generate-idea`, `artel-generate-vision`, `artel-generate-tasklist`, `artel-figma-analysis`, `artel-inner-loop` (← `flutter-inner-loop`), `artel-deep-review` (← `wallet-review`), `artel-change-digest`, `artel-address-pr-comment` | orchestrator skills |
| Ops & utility skills | `artel-init-branch`, `artel-merge-conflicts`, `artel-save-context`, `artel-restore-context`, `artel-issue-draft` (← `jira-issue-ru`), `artel-agents-md-generator` | utility skills |
| Agents | the crew of 16 under `agents/artel-*.md`: analyst, figma-analyst, researcher, planner, task-planner, tasklist-writer, vision-writer, implementer, reviewer, qa, validator, tech-writer, issue-scout, collaborative-reviewer, dartdoc-writer, advisor | `.claude/agents/*.md` |
| Hooks | the Python layer under `hooks/`, bound by the bridge: session baseline, fast per-edit verify, stop gate (+ verify), sensitive guard, VCS/tracker guard, knowledge mirror, session router, spec-store guard | `.claude/hooks/*.py` |
| Contracts | autonomous-run contract, orchestrator-common, ticket-parsing rules, deviation protocol, path conventions | `.claude/docs/`, `.claude/agents/docs/` |
| Operator docs | workflow guide, skills reference | `.claude/docs/` |

### The skill–orchestrator contract (kept as-is)

Most workflow skills are **orchestrators, not workers**: they resolve ticket context, invoke the
matching agent via the `Agent` tool, and report results, never inlining the agent's work. A
self-declared subset of pure-procedure utility skills (e.g. `sync-phases`, `generate-idea`,
`merge-conflicts`) has no matching agent to invoke and runs its documented procedure inline
instead, keeping its procedural shape — each says so in its own body ("worker, not an
orchestrator"). For every skill that does dispatch an agent, this contract is the backbone of the
system and ports unchanged.

### The spec trail (kept as-is)

`specs/.current/<TICKET>/` with ticket-wide artifacts at the top and `phase-N/` subfolders for
phase-scoped ones; `specs/.current/.active_ticket` points at the in-flight ticket. This
convention is already project-agnostic and ports unchanged.

## Genericization strategy

Everything project-specific becomes per-project configuration that the installed plugin reads
from the **host repo** (not from the plugin): a single `.artel/config.json` at the host repo
root. Full key reference and defaults: [config.md](config.md).

| Hardcoded in source | Becomes config |
|---|---|
| Ticket grammar `AW-NNNN` / `AW-NNNN-P` | `ticket.pattern` (project key + phase-suffix rule) |
| Jira via `mcp__aiguard__jira_*` | `tracker.adapter`: `jira-mcp` \| `github-issues` \| `none` (+ tool prefix) |
| Bitbucket via `mcp__aiguard__bitbucket_*` | `vcs.adapter`: `bitbucket-mcp` \| `github-cli`, enforced by the `vcs_guard` hook |
| `make verify`, Dart MCP analyze/format | `verify.commands` (list of shell commands), `verify.fast` (per-edit) |
| Russian PR descriptions / Jira comments | `language.docs`, `language.pr` |
| Figma design analysis | optional module, enabled only when `design.figma: true` |
| `specs/.current/` location | `specs.dir` (default keeps `specs/.current/`) |
| Spec trail readable only on the machine that produced it | `knowledge.adapter`: `kartoteka` \| `none` (+ base URL) |
| Per-agent model choice (`model:` aliases, `--model sonnet\|opus\|fable`) | `models.opencode` dispatch sites, resolved at call time by `scripts/models.py` |

Skills and agents reference config values instead of literals. When no config exists, the
entry-point skills run a short one-time init interview and write the file.

## Open questions

1. ~~**The deterministic CLI.**~~ Decided 2026-08-07: Python rewrite of `verify` + `plan-check`
   under `scripts/`; `codegen` dropped (`setup.commands` covers install/codegen) — see decision
   log.
2. ~~**Config file name and shape.**~~ Decided 2026-08-01: `.artel/config.json` in the host repo,
   run state alongside it under `.artel/run/` — see decision log and [config.md](config.md).
3. ~~**Tracker adapters at v1.**~~ Decided 2026-08-01: v1 ships `none` + `github-issues` +
   `jira-mcp` — see decision log.
4. ~~**Run-state and journal paths.**~~ Decided 2026-08-01: `.artel/run/` in the host repo — see
   decision log and [autonomous-run.md](autonomous-run.md).
5. ~~**Figma analysis.**~~ Decided 2026-08-01: ships in v1, runtime-optional (skips silently
   when no Figma MCP is connected) — see decision log.

## Open follow-ups

Work that is known, deliberate and not yet done. This section exists because `docs/superpowers/`
is **gitignored** — a follow-up recorded only in a spec's "Open questions" section leaves no
trace in the repository, and several had already gone invisible by the time they were collected
here (2026-09-06). Anything parked for later belongs here as well as in its spec. Resolved items
move to the decision log.

- **The VCS guard does not cover `git push` or run an entry-point preflight** (from the
  2026-09-16 platform-migration design). A stale `origin` pointing at the old platform still
  pushes there; `set-home` moves it, but nothing enforces that it was run. Both were considered
  and deliberately declined for 0.13.0, so they are decisions rather than omissions — revisit if
  a stale remote ever causes a real push to the wrong host.
- **Spec images: parked follow-ups.** From the 2026-09-23 design, §15:
  - blobs out of SQLite if database size hurts backups;
  - an MCP `attachment_get` returning image content, once OpenCode support is known;
  - Jira attachments as sources — **blocked on the tracker adapter, not on artel** (checked
    2026-10-26): the Jira MCP server exposes `jira_add_attachment` (upload) and no tool that
    returns an attachment's bytes, and artel never holds the tracker's credentials, so a generic
    fetch needs either a new adapter tool or a config-declared download command. The other half
    of that item is **not** a gap: `image put <path> --file F` already takes any local file
    ([spec-storage.md](spec-storage.md) §7), so a screenshot a person supplies is a first-class
    source today;
  - phase-relative image links.

  Evidence files (`findings.json`, `observation.md`) moving into the store, and `.active_ticket`
  moving to `.artel/run/`, stay parked (2026-09-22 design, §16).
- **The license holder is provisional.** MIT under a personal name pending AdGuard's review of
  the plugin (decision of 2026-07-27, below). No record that the review has been requested —
  and on 2026-10-26 it was deliberately deferred: the project is still in development and has
  not been rolled out beyond its author, so the holder line stays as written until it is.
  Revisit at rollout, not before. The repo is already public under that line, so whenever the
  correction comes it is a visible licence change, not a draft being fixed.
- **Model selection: what stays parked** (2026-10-02 design,
  `docs/superpowers/specs/2026-10-02-model-distribution-design.md`, local). The distribution
  landed from superpowers 6.4.1's evaluations (decision log, 2026-10-02); the OpenCode
  `models` block followed on 2026-10-07 (decision log). Still parked: the `opus`-at-lower-effort
  arm stays parked as an unmeasured lever, and no A/B will be run for it (2026-10-26). Two items
  left this list on 2026-10-26 (decision log): the stronger-model retry after a red task gate,
  and `effort` per agent or dispatch — which needed no key at all, because `#variant` is
  OpenCode's effort lever and a dispatch site is already a per-dispatch selection. `tech-writer` and `issue-scout` stay `opus`: no superpowers
  equivalent argues for `sonnet`, and their only measurement points the other way.
- **Sub-project 2c: parallel seats.** Shipped behind `parallel.seats` (absent or `1` is the
  serial procedure); the frozen contract is [opencode-parallel.md](opencode-parallel.md),
  proven against OpenCode 2.4.5 (re-proved 2026-12-08; originally 2.0.29, then 2.0.32, then
  2.1.4 on 2026-10-26) and validated end to end on a real host fixture in local
  file-backed mode (2026-10-16: worker changes →
  scoped gate → task review → transport/apply/one-cycle commit → durable publication,
  `seats: 2` with pause/resume plus a `seats: 1` sample). Per-task worktrees ([worktrees.md](worktrees.md)) replace shared-tree
  workers, and the 2026-10-13 per-cycle commits replace wave-level commits, so the six
  shared-state collisions the earlier plan listed — the `NNN-` report counter, one actor name,
  the whole-tree review snapshot, every task patching one tasklist, the shared
  `implementation-notes.md`, whole-tree codegen — are resolved by construction rather than by
  serializing around them. The expensive-setup criterion is measured rather than unproven: on
  2026-10-26 a scratch host whose `setup.commands` is a real generator plus byte-compile
  (~21 s, 371 MB per root) paid it once per worker root — 21,857 ms and 21,681 ms for two
  `worktree create` calls, serialized, with both workers' verify green
  ([opencode-parallel.md](opencode-parallel.md) §14). The remote store and queue adapters are no
  longer unproven either: on 2026-10-26 a scratch host on a live kartoteka 0.64.1 daemon wrote
  and read a stored version through `spec_store.py`, and the coordinator's claim order ran
  against the real queue — `claim prepare`, a `task_ready` claim into `in_progress`, `claim
  record` mapping the row into the manifest, and a release back to `ready`
  ([opencode-parallel.md](opencode-parallel.md) §14). The default globally installed plugin
  path is no longer in this list either: the 2026-10-26 re-proof ran through it, with no wrapper
  and no scratch install root.
- **Parallel seats serialize setup cost.** Measured 2026-10-26 on a host whose `setup.commands`
  is a real generator plus byte-compile (~21 s, 371 MB per root): two `worktree create` calls
  took 21,857 ms and 21,681 ms back to back, so `seats: N` pays N × setup before the first
  worker starts (~43.5 s at two seats). The coordinator's create loop is the cause, not the
  setup command. Parallel mode exists to buy wall-clock and this spends it — at four seats on a
  five-minute codegen host it would be twenty minutes of dead time before any work begins.
  Not decided: overlapping the create loop, or launching the first worker while later roots
  build. Recorded rather than fixed because it only bites on hosts with expensive setup, and
  because changing the loop touches admission and publication ordering
  ([opencode-parallel.md](opencode-parallel.md) §14).
- **kartoteka's dashboard shows Mermaid as source.** Its 2026-09-17 dashboard design left Mermaid
  out (no stored document used it; about 3 MB of JavaScript), so `design-analysis.md`'s flow map
  renders as a diagram only on the files path. kartoteka's decision; recorded here because artel
  writes the diagram.

- **A `Stop`-hook safety net for uncommitted work was considered and declined** (from the
  2026-10-13 task-commits design). A hook that refused to hand back a session whose armed run had
  left the tree dirty would catch a missed task commit deterministically — but `PostToolUse` fires
  per edit and `Stop` only at session end, so neither can see a task completing, and it would fire
  on the person's own edits during an armed run. The orchestrator's `## Task commits` procedure and
  gate 5's boundary check are the mechanism; revisit only if a real run is ever seen to skip a
  commit.

## Decision log

- **2026-07-27 — Name: `artel`.** Chosen over `slipway`, `greenlight`, `baton`, `ticket-to-pr`.
  Short (matters for the `/artel:<skill>` prefix), the metaphor maps exactly onto the agent
  crew, distinctive and searchable. Repo and marketplace share the name — a single-plugin
  marketplace repo installable directly from GitHub.
- **2026-07-27 — Skeleton-first.** Repo scaffolded with manifest + docs before any porting, so
  further work happens inside the plugin repo itself.
- **2026-07-27 — License holder.** MIT under "Dmitry Seloustev" **deliberately** for now;
  switches to the AdGuard legal entity only after the company reviews and approves the plugin.
  Don't flag or change it before then.
- **2026-08-01 — Full workflow scope (user-approved).** Artel ports **every** workflow skill
  and agent from the source inventory ([source-inventory-workflow.md](source-inventory-workflow.md)):
  32 skills, 12 agents (incl. `figma-analyst`), all 5 hooks, the contracts and operator docs.
  Previously skipped/deferred items are now in scope: `init-branch`, `save-context`/
  `restore-context`, `add-automation`/`remove-automation`, `merge-conflicts`,
  `address-pr-comment`, `change-digest`, `agents-md-generator`, `figma-analysis`, `run-app`,
  `drive-app`. Renames: `flutter-inner-loop` → `inner-loop`, `wallet-review` → `deep-review`,
  `jira-issue-ru` → `issue-draft` (output language from config). Toolchain-bound skills
  (`run-app`, `drive-app`, `add/remove-automation`) port as adapter-shaped skills whose
  concrete commands come from `.artel/config.json` and degrade gracefully (e.g. RUNTIME_OK
  recorded as skipped) when unconfigured.
- **2026-08-01 — Companion plugin: `likbez` (user-approved).** The informational/reference
  skills ([source-inventory-informational.md](source-inventory-informational.md), 31 skills)
  become a second plugin named **likbez** (era-matched pair to "artel": the crew works, likbez
  educates it), seeded from the source project and extended later from the internet.
  `rules/ast-index.md` goes there too; orchestrator index-refresh steps in artel become an
  optional config hook. Separate repo; out of scope for this porting plan beyond this note.
- **2026-08-01 — Config lives at `.artel/config.json`** (open question 2). A dot-directory in the
  host repo rather than `artel.config.json` at the root or a section of the host `CLAUDE.md`: it
  keeps the host root clean, keeps machine-written configuration out of a human-authored doc, and
  gives the plugin one natural home for host-writable **run state** (`.artel/run/`, open question
  4) next to the config it belongs to. `.artel/config.json` is committed; `.artel/run/` is not.
  Nothing host-writable is ever placed in the plugin install/cache directory. Schema and defaults:
  [config.md](config.md).
- **2026-08-01 — v1 tracker adapters: `none` + `github-issues` + `jira-mcp`** (open question 3).
  `none` (ticket text from a local idea file) and `github-issues` (via the `gh` CLI) need no
  private MCP server, so artel is usable in any repo on day one; `jira-mcp` ports over from the
  source system almost unchanged and keeps parity for Jira shops, with the server addressed
  through a configurable `tracker.mcpToolPrefix` instead of a hardcoded tool name.
- **2026-08-01 — Run state and journals live under `.artel/run/`** (open question 4). The source
  system's `run-state.json`, `run-journal.md` and `open-questions.md` move from the spec trail
  into their own host-writable, gitignored tree next to `.artel/config.json`, keeping the spec
  trail under `specs.dir` purely human-readable documentation. `<specs.dir>/.active_ticket`
  stays where [ticket-parsing.md](ticket-parsing.md) already settled it — it is a phase pointer,
  not run bookkeeping. Schema and rules: [autonomous-run.md](autonomous-run.md).
- **2026-08-01 — Agent contract references via `${CLAUDE_PLUGIN_ROOT}`.** Agent bodies address
  plugin-shipped contracts as `${CLAUDE_PLUGIN_ROOT}/docs/<file>.md`: agents execute with the
  host repo as working directory, and the plugin-root variable is Claude Code's documented way
  to address bundled plugin files. Docs among themselves keep relative links.
- **2026-08-01 — Ported agents ship without a `tools:` frontmatter restriction.** With
  config-driven tracker/VCS/design adapters the required MCP tool names are unknowable at
  plugin-authoring time; the source project already hit this (its figma-analyst dropped its
  curated tool list because the list silently blocked MCP tools and ToolSearch). Agents inherit
  the full toolset; their prompts constrain behavior.
- **2026-08-01 — Ported agents keep their source `model:` frontmatter.** Per-agent model choices
  (opus for design-heavy agents, sonnet for mechanical ones) are portable cost/capability
  tuning, not project specifics; each ported agent keeps its source value. Companion to the
  `tools:`-drop decision already logged.
- **2026-08-01 — Ported skills drop `allowed-tools:` frontmatter.** Same rationale as the ported
  agents' dropped `tools:`: with config-driven tracker/VCS/design adapters, the required MCP tool
  names are unknowable at plugin-authoring time, and a curated `allowed-tools:` list silently
  blocks MCP tools and ToolSearch. Skills keep `model:` and `argument-hint:` — those are portable
  and don't name adapter-specific tools.
- **2026-08-01 — Introduced `specs.releases` config key (default `"specs/releases"`).**
  `agents/artel-qa.md` and `agents/artel-validator.md` kept a `specs/releases/<RELEASE_ID>` literal, each with
  a caveat noting config.md had no dedicated key for it yet. Per the genericization strategy
  ("everything project-specific becomes configuration"), added `specs.releases` to config.md's
  `specs` section — repo-relative, sibling to `specs.dir` rather than nested inside it, since a
  release spans multiple tickets. `agents/artel-qa.md`, `agents/artel-validator.md`, and the ported
  `skills/qa` / `skills/validate` bodies now reference `<specs.releases>` instead of the literal.
  Where a project keeps its release-scope QA/validation artifacts is project-specific state, not
  workflow-structural, so it belongs in configuration alongside `specs.dir`, not hardcoded.
- **2026-08-01 — Bitbucket `projectKey`/`repositorySlug` derived at runtime, not a config key.**
  `pr-description` and `pr-create` (Phase 3, PR/digest skills) need a Bitbucket Server
  `projectKey`/`repositorySlug` pair to address `bitbucket-mcp` PR-listing and PR-creation tools;
  the source skills hardcoded `flutter`/`adguard-wallet`, verified once by hand from `.git/config`.
  Unlike `specs.releases`, this did **not** become a new `docs/config.md` key: both values are
  mechanically derivable from `git remote get-url origin` (Bitbucket Server clone-URL shape
  `.../<projectKey>/<repositorySlug>.git`), mirroring the source's own verification method. The
  git remote is the single source of truth for where the repo actually lives — a config-file copy
  could drift from it after a repo move/rename/re-clone with nothing to catch the mismatch, whereas
  deriving it at call time never can. `skills/pr-description`, `skills/pr-create` derive
  `projectKey`/`repositorySlug` this way instead of hardcoding them or adding a new config key.
- **2026-08-01 — Restored the implementer's on-demand runtime-check hint (Task-3 follow-up,
  resolved with the run-app port).** The source `implementer` skill carried a brief, optional
  debugging hint distinct from the `RUNTIME_OK` completion gate: mid-task, when a change's effect
  isn't obvious from tests alone, the agent could launch the app to look. The Phase-3 implementer
  port (Task 3) dropped it — Dart/Flutter-specific launcher mechanics, no generic launcher to
  point at yet. Now that `run-app` exists with a config-driven `runtime.run`, restored as one
  sentence in `skills/artel-implementer/SKILL.md`'s Phase-1 dispatch prompt: "you may launch via the
  `/artel:run-app` skill flow to observe it; this is not the RUNTIME_OK gate." Not duplicated into
  `agents/artel-implementer.md` — source only ever carried the hint in the skill's dispatch prompt, and
  the agent already receives it whenever the skill invokes it; adding a second copy in the agent
  body would only risk drift between the two without adding capability.
- **2026-08-01 — Context store lives at `.artel/context/` (Task 7: `save-context`/
  `restore-context`).** The source system mirrored session context — root docs plus the spec
  trail — into a **user-level, cross-project** store keyed by checkout basename
  (`~/.claude/plugins/data/<tool>/<project>/`), so it survived branch switches, working-tree wipes,
  and even a full reclone. Artel drops the user-level store: like `.artel/run/`, the context store
  is host-repo-local, host-writable, and gitignored — `.artel/context/`, sibling to `.artel/run/`
  under the `.artel/` footprint (see [config.md](config.md#purpose-and-location)). What gets
  mirrored narrows to match: only the parts of the source store that correspond to concepts
  artel's ported docs already define — root `CLAUDE.md`/`CHANGELOG.md` and the ticket-scoped spec
  trail (`<specs.dir>/<TICKET_ID>/`, `<specs.dir>/.active_ticket` —
  [ticket-parsing.md](ticket-parsing.md)'s own vocabulary). Dropped: the source's curated
  mutable-`docs/`-subset mirror and its top-level loose `specs/`-file mirror, both keyed to fixed
  source-project filenames (`code_style_guide.md`, `conventions.md`, `mfa-locker.md`, …) with no
  generic equivalent in artel's config-driven model. Trade-off accepted knowingly: unlike the
  global store, `.artel/context/` does not survive a full reclone or a wipe of the working tree —
  the same cost already accepted for `.artel/run/`, and consistent with "host-writable state only
  under `.artel/`" ([porting-plan.md](porting-plan.md) global constraints). `docs/config.md`'s
  "Purpose and location" section now lists the new subtree alongside `.artel/run/`.
- **2026-08-01 — Figma analysis ships in v1, runtime-optional** (open question 5). Design
  analysis is not deferred to a later release: it ships now, config-gated via `design.figma`
  (`docs/config.md`, default `false`), and even when enabled it degrades gracefully rather than
  blocking — a silent skip when no Figma MCP is connected, per
  [autonomous-run.md](autonomous-run.md) §13. Implemented by the `figma-analysis` skill
  dispatching the `figma-analyst` agent.
- **2026-08-01 — Gate 3.5 (plan-check) ports as spec, skips until Phase 5.** The
  `feature-development` port keeps the full bounce contract (bounce-line bookkeeping,
  `MAX_PLAN_CHECK_BOUNCES = 2`, exit-code semantics) but the deterministic checker itself —
  `scripts/plan_check.py`, the open-question-1 Python rewrite — ships in Phase 5. Until it
  exists the gate journals `PLAN_GROUNDED: skipped (plan-check ships in Phase 5)` and proceeds:
  an unshipped tool degrades exactly like an unconfigured gate, and the absence of a recorded
  green means the gate re-runs for real once the tool lands.
- **2026-08-01 — Runtime-surface detection becomes `runtime.surface`.** The source
  orchestrators skipped the `RUNTIME_OK` launch when no `*.dart` under `lib/` /
  `packages/*/lib/` changed — a Dart-specific test with no generic equivalent. Added an
  optional `runtime.surface` config key (array of globs, config.md): set → the gate runs only
  when the run's diff matches, else `skipped (no runtime surface)`; absent with `runtime.run`
  configured → the gate always runs. The source behavior is expressible as
  `["lib/**/*.dart", "packages/*/lib/**/*.dart"]`.
- **2026-08-01 — `setup.commands` config key; init-branch regains its post-branch step**
  (Phase-3 Task-7 follow-up). The source `init-branch` ran dependency install/codegen after
  branch creation; the Phase-3 port dropped it for lack of a generic key. Added
  `setup.commands` (array, `verify.commands` execution rules, default `[]`) and restored the
  step in `init-branch` — fatal on failure, silently skipped when empty. The `setup` skill's
  interview offers it as an optional extra.
- **2026-08-01 — The init interview is `/artel:setup`, its own skill.** A self-declared
  procedural worker both entry points invoke when `.artel/config.json` is missing and users
  invoke manually to create or revise the config (revise pre-selects current values). Named
  `setup`, not `init`: Claude Code's built-in `/init` (CLAUDE.md generator) already exists and
  artel's own `init-branch` chains it, so an `artel:init` would collide cognitively; kinship
  with `setup.commands` is a bonus. Writes one complete explicit config file (the config.md
  "filled example" shape) as its last step — an aborted interview writes nothing — and
  maintains the `.gitignore` entries for `.artel/run/` and `.artel/context/`.
- **2026-08-07 — Open question 1: Python rewrite of `verify` + `plan-check`; `codegen` dropped.**
  `scripts/plan_check.py` was effectively pre-decided — feature-development's Gate 3.5 already
  calls it. `scripts/verify.py` wraps the configured `verify.fast`/`verify.commands` in the
  source CLI's one-line JSON envelope (exit 0 clean / 1 findings / 2 environment error, kinds
  `invalid_argument`/`timeout`/`spawn_failed`/`command_not_found`/`internal_error`), giving hooks
  one deterministic contract over arbitrary commands: exit 126/127, a spawn failure, or a timeout
  classify as environment errors, any other non-zero as findings. The source `codegen` verb is
  not ported — its auto-detection rules (freezed/arb/API annotations) are inherently
  Dart-specific and `setup.commands` covers install/codegen generically. `plan_check.py` keeps
  the source anchor grammar, genericizes the backticked-path rule (any repo-relative token with
  a `/` and a file extension, Dart root whitelist dropped), and resolves symbols via `ast-index`
  when it is on PATH **and usable** (an unindexed or non-JSON response falls back to
  `git grep -l -w` per symbol), else `git grep -l -w` — no hard tool dependency. Phase-3 skill
  bodies keep running config commands directly; `verify.py` is the hooks' engine, not a forced
  migration.
- **2026-08-07 — Finding keys are digit-stripped output lines.** The source stop gate diffed
  structured `file:line:rule` keys; generic commands emit arbitrary text. A key = a non-empty
  output line of a red stage, ANSI-stripped, digit-stripped, whitespace-collapsed, deduped,
  prefixed `s<stage-index>:`, capped at 200 per stage — stable against shifting line numbers and
  timing noise ("Done in 3.2s") at the accepted cost of deduping same-rule-same-file findings.
  Keys are computed once in `verify.py`; hooks read them from the envelope.
- **2026-08-07 — `verify.surface` config key + `{files}` placeholder.** Replaces the source
  hooks' hardcoded `is_code_dart` filter: optional fnmatch globs (`!`-prefix excludes; only-
  excludes implies `*`; absent → every changed file counts), deliberately separate from
  `runtime.surface` (runtime and lintable surfaces are different sets). `verify.fast`/
  `verify.commands` entries may carry `{files}`, replaced with the space-joined shell-quoted
  changed paths; a blank `--files` value is an `invalid_argument`, never a silent widening to
  unscoped.
- **2026-08-07 — Sensitive-paths policy: shipped defaults + wholesale host override.** The
  plugin ships `hooks/sensitive-paths.json` with three generic categories: `secrets`
  (full-gates), `gate-config` (full-gates — an armed run must not rewrite its own gates or the
  host's hook wiring), `ci-cd` (plan-gate). A host `.artel/sensitive-paths.json` replaces the
  default wholesale — no merge semantics, the effective policy is always exactly one readable
  file; the `setup` skill offers to scaffold it from the defaults. Broader nets (migrations,
  lockfiles, infra) were rejected: too many innocent matches across ecosystems.
- **2026-08-07 — Hook state at `.artel/run/.hooks/`; hooks inert until configured.** Session
  baselines and verify-stop counters live in a dot-prefixed dir inside the already-gitignored
  run tree (can never collide with a ticket dir); the per-ticket stop-gate counter stays at
  `.artel/run/<TICKET>/.stop-gate-blocks` for source parity. The verify-layer hooks return 0
  immediately when `.artel/config.json` does not exist, so an installed-but-unconfigured plugin
  leaves zero footprint in the host repo.
- **2026-08-24 — The automation skills derive their file list with `-uall -z`, and substitute
  `{files}` themselves.** Both skills learn what the host's scaffold command touched by diffing
  `git status --porcelain`, which turned out to be the wrong reading of that command for the job:
  it collapses a newly created directory into a single `?? dir/` entry, and `test_driver/` is
  exactly what the source project's scaffold creates. That one entry then breaks three downstream
  steps — `rm -f` refuses a directory, so the verify-failure rollback leaves the tree dirty; the
  per-file paths `git show --stat` prints never match it, so the commit's "exactly those paths"
  check cannot pass; and a `{files}` linter is handed a directory. `-uall` expands it, `-z` drops
  the quoting `--porcelain` applies to names with spaces. Separately, both skills ran `verify.fast`
  as a raw config string while holding the very file scope the `{files}` token wants: with the
  source project's own config (which carries the token twice) the literal reached the shell and
  failed a correct scaffold. Skill bodies run config commands directly (the 2026-08-07 decision
  above), so they own the substitution `scripts/verify.py` would otherwise do for them. Also
  closed here: `add-automation` claimed a failed apply left "nothing to roll back" because
  preflight had proved the tree clean, which says nothing about a command that fails part-way
  through writing; and `remove-automation` had no default-branch guard despite committing *and*
  pushing — the one realistic way to meet the scaffold on the default branch is a branch merged
  with `AUTOMATION_REMOVED` red, and the fix for that is a branch and a PR, not a push to main.
- **2026-08-22 — The kartoteka mirror is a hook, not a step in each producing skill.**
  artel's spec trail is unreachable to any later agent asking why a decision was made; the
  fix is to dual-write it into a kartoteka artifact store (that project's spec §11). The
  mirror could have been an `artifact_put` call in each of the nine producing skills and
  agents, which is how the consuming project's spec described it and which would have made
  `stage` intentional and populated `author_agent`. It is a `PostToolUse` hook instead,
  because an agent-executed side effect happens only when the agent remembers, and this one
  is *invisible* when skipped — nothing breaks, the trail is quietly incomplete. artel
  already puts must-not-be-skipped work in hooks. Two consequences accepted: a hook is a
  subprocess and cannot call MCP tools, so it posts to the HTTP facade of the same service;
  and `PostToolUse` input does not carry the subagent name, so `author_agent` is always null
  (the field is nullable and self-reported on that side). Design:
  the consuming project's `2026-08-22-artel-dual-write-design.md`.
- **2026-08-25 — The session router is a hook-injected skill, inert without a config.**
  `skills/using-artel` copies `superpowers:using-superpowers`' mechanism: a `SessionStart`
  hook (`startup|clear|compact`) injects a routing table over every skill, because a skill
  description in a list is not a rule the model reliably follows, and an autonomous run
  compacts several times. It is injected only when `.artel/config.json` exists — the
  2026-08-07 zero-footprint rule — since a repo artel does not run against has nothing to
  route, and the entry points already invoke `/artel:setup` themselves. Capped at 10 KiB by
  test, carries `<SUBAGENT-STOP>`, lists no agents (every agent is behind a skill that resolves
  ticket context first), and states that an entry point is a complete process not to be
  wrapped in generic brainstorming or plan-writing skills.
- **2026-08-25 — Conversational kartoteka access is two worker skills, read and write.**
  `knowledge` (search, `related`, `index_status`, a non-active ticket's artifact history) and
  `tasks` (`list`/`add`/`done`/`block`/`release`) rather than one `kartoteka <verb>` skill or
  procedure inlined in the router: the contracts are already organised as a read side and a
  write side, a fat router would charge every session for the queue rules, and a router
  executing `task_create` from prose is a meta-skill doing a worker's job. Both refuse — no
  override — when `knowledge.adapter` is not `kartoteka`, for the same reason the pipeline's
  row 3 exists: an undeclared adapter names no project.
- **2026-08-25 — `tasks add` goes through `tasklist.md` and the existing mirror; no
  conversational claim; `release` is user-confirmed.** Titles are the idempotency key,
  promotion finds siblings by the `I<N> · ` prefix, and `task_ready` claims in `task_id`
  order, so a hand-built row sits outside all three; `add` appends a sectioned checkbox and
  runs `scripts/tasklist_tasks.py` + create-only `task_create` exactly as the pipeline does.
  `--raw` creates `backlog` only and says artel will not claim it (a `ready` bare row would be
  claimed by an implementer with no checkbox to flip). There is no `claim` verb — claiming is
  the implementer's — and `release` shows holder and age and asks first, because
  `docs/task-queue.md` §5 makes clearing a claim the user's call.
- **2026-08-25 — The router names one other plugin: `ast-index`.** Cross-plugin routing stays
  out of scope in general (likbez is not routed), but the AST index is different in kind: artel
  already depends on its CLI — `scripts/plan_check.py` resolves plan anchors through it — the
  index is project-agnostic, and the requests it answers ("find usages of X", "what is the
  project structure") are the ones a session in an artel repo makes before every stage. So
  `using-artel` carries a code-navigation group pointing at `/ast-index:ast-index` and
  `/ast-index:initialize`, gated on a fourth host-status line the hook computes with
  `shutil.which('ast-index')` — the CLI on PATH is the practical prerequisite the ast-index
  skill itself states, and whether the plugin's skill is installed is not knowable from a hook.
  With the CLI absent the group is inert, exactly like the kartoteka group with
  `knowledge.adapter: none`. The pipeline's own agents are unchanged: the source project's
  mandatory-ast-index rule went to likbez (2026-08-01) and stays there.
- **2026-08-25 — Code navigation gets its own contract; the pipeline's agents do use the index
  after all.** The entry above closed with "the pipeline's own agents are unchanged." That was
  right about the *rule* — the source project's mandatory-ast-index policy is likbez's and stays
  there — and wrong about the mechanics. Six agents already reached for "the host's optional
  code-symbol index," and every one of them pointed at `orchestrator-common.md` §1, which
  documents only the post-implementation *refresh* hook. There was no contract anywhere for
  *querying* an index: no availability probe, no index-before-grep rule, no staleness handling,
  no command mapping. The pointer was dangling for the case it was cited for most.
  [code-navigation.md](code-navigation.md) is that contract, shaped like
  [knowledge-consultation.md](knowledge-consultation.md) — numbered sections agents cite as `§N`.
  It is also the second sanctioned exception to the genericization rule, and a narrower one than
  the router: §2 names `ast-index` and its commands because an index-first rule without commands
  is unactionable, every *other* section is tool-neutral, and a host with a different index
  answers §1 with its own probe and §2 with its own table. Agents keep saying "the host's
  optional code-symbol index" and cite the file; the concrete names live in exactly one place,
  which is what the test guards. Newly wired: `reviewer` (resolve a diff's symbols before
  judging it — `changed`, `usages`, `implementations`), `tech-writer`, `vision-writer`
  (grounding, and finding what to reuse), `agents-md-generator` (`map` / `conventions` / `deps`
  are built for repo-shape discovery) and `merge-conflicts` Phase 3 (locating moved symbols).
  Deliberately not wired: `qa`, `validator`, `task-planner` read artifacts, not code — and
  `merge-conflicts` Phase 5 keeps its Grep, because a conflict marker is a string literal, which
  §3 makes the worked example of when *not* to use the index.
- **2026-08-25 — Superpowers' subagent-driven development is not adopted as a mode; three of
  its mechanics are.** Assessed `superpowers:subagent-driven-development` (v6.3.0) against the
  pipeline. Its premise — a controller session that dispatches a fresh worker per task and
  reviews each one — is artel's founding shape already (`dev` / `feature-development` loop
  `Skill: implementer`, which spawns the agent and keeps its id for resumes), and its
  compaction ledger is weaker than `run-state.json` + the journal + the Stop hook. Its
  "rulings, not stalls" rule is the opposite of the deviation protocol's major → ask, and stays
  out. What it had and artel lacked: (1) the implementer returned "files changed (with the
  actual diff)" — every task's diff sat in the orchestrator's context for the rest of the run,
  the single biggest lever on how often a long run compacts; now the diff, evidence and
  reasoning go to `.artel/run/<TICKET_ID>/reports/NNN-<slug>.md` and the completion is a
  short contract (autonomous-run.md §1, "Bulk stays in files"); (2) nothing forbade a worker
  from spawning its own reviewer, which superpowers observed duplicating the controller's
  review at full cost every time — the implementer and reviewer agents now carry a no-subagent
  rule; (3) no review between tasks inside a phase, so a misread acceptance criterion could be
  built on by every later task before the phase review saw it — that became the opt-in gate
  below. Not borrowed: batching same-shape tasks (conflicts with one claim per task on the
  queue), per-dispatch model tiering (a cost knob, not a workflow change; the agents keep their
  frontmatter `model:`), and the brief-file extraction (the agent reads its task from the
  tasklist it already owns).
- **2026-08-25 — Per-task review is `review.perTask`, off by default, one fix round, no
  re-review, and it feeds the phase review rather than replacing it.** The gate reuses every
  existing shape: findings land under `## Code Review Fixes` in the phase-aware tasklist (the
  section the phase review, the implementer's fix-list rule and the `REVIEW_OK` validator
  already understand), the fix round is a normal fix-list implementer dispatch counted toward
  `counters.correction_rounds`, and whatever the round leaves unchecked is the phase review's
  from there — so there is no second loop, no second cap artifact and no per-task re-review
  (`MAX_TASK_REVIEW_ROUNDS = 1`). Off by default because it is one reviewer seat per task and
  `task-planner` is told to make tasks small. Two mechanics it needed that did not exist: the
  implementer does not commit, so a task has no `BASE..HEAD` — `scripts/review_package.py`
  snapshots the working tree through a throwaway index (`read-tree --empty`, `add -A`,
  `write-tree` under `GIT_INDEX_FILE`), so the real index and the checkpoint's explicit
  staging are never touched, and writes the diff package to a file the reviewer reads; and the
  `reviewer` agent gained a **task** mode that grades one task's diff against that task's own
  acceptance criteria, writes `NNN-<slug>-review.md` beside the implementer's report, and
  deliberately does not write `review.md`, bump `**Review round:**`, run the lenses or write
  `findings.json` — those are the phase review's, and a per-task gate that touched them would
  corrupt its counters.
- **2026-08-26 — OpenCode becomes the second host, via a generator — canonical files stay
  Claude-flavored.** `scripts/build_opencode.py` derives an OpenCode install
  (`artel-`-prefixed skills/agents/commands, a host glossary prepended to every generated
  body, `${CLAUDE_PLUGIN_ROOT}` baked to the install root) from the canonical `skills/`
  and `agents/`; a TypeScript bridge (`opencode/plugin/artel.ts`) adapts OpenCode's
  plugin events onto the existing Python hook stdin/stdout contracts; a bridge-agnostic
  `scripts/install-opencode.sh` copies the plugin to `~/.config/opencode/artel/` and the
  generated artifacts into OpenCode's flat discovery directories. Claude Code is preserved
  by construction: the generator never writes outside `--out`, and the hook layer is
  untouched. Known softenings, documented in docs/opencode.md: the Stop gate becomes an
  idle re-prompt (OpenCode has no blocking Stop hook), `SendMessage` resume-by-id becomes
  a fresh Task dispatch, and per-agent model tiers are dropped (subagents inherit the
  caller's model).
- **2026-08-28 — `remove-automation` verifies the removal from git alone: an add-commit
  cross-check and a directory sweep.** The skill learned what the host's
  `runtime.scaffold.remove` changed from `git status` and took the command's exit `0` as proof
  the scaffold was gone — but git lists files, never directories, and a host command that
  deletes the entrypoint without its directory (or whose `rmdir` fails on an ignored file an
  editor or Finder dropped there) leaves the directory on disk under a clean `git status`, with
  a removal commit that still contains "exactly those paths". Two generic checks close this
  without the plugin learning any host artifact: `add-automation` always commits under one
  fixed subject, so the paths it added are recoverable from git and each must be gone (a
  survivor byte-identical to the scaffold's version is deleted by the skill itself — a plain
  `rm`, never `git rm`, so step 5's `git add` of the path still resolves — anything modified
  since is stop-and-report); and a directory whose every tracked file is among this run's
  deletions is the scaffold's own, removed when empty or holding only git-ignored entries and
  left with a stop on untracked work. Rejected: making the host command responsible (the
  wallet's script already does `rmdir`, and the failure is invisible from the host's exit
  code), and a second run of `runtime.scaffold.remove` as the completeness check (a host
  `pub get` per run, and an idempotent no-op proves nothing). `drive-app`'s
  `drive-observation.md` stays: it is spec-trail evidence, like `run-app`'s `observation.md`.
- **2026-09-02 — `deep-review` is one reviewer pass plus a kartoteka-grounded forecast, in one
  file.** The dual-review flow — two standalone `reviewer` dispatches, a merged
  `review-summary.md` with a QA plan, then plan mode — bought independence, not a second
  checklist, and produced three files nothing else consumed. Replaced by one `reviewer`
  dispatch and a new `review-forecaster` agent that groups the diff into change units, finds
  precedents for each in kartoteka's `pr` / `review_thread` documents, classifies how the
  reviewer reacted, computes a pass percentage and drafts fixes under a threshold — all into
  `<specs.dir>/<TICKET_ID>/deep-review.md`, which replaces `review-summary.md` in the mirror
  set. Rejected: a precedent pass inside `reviewer`'s standalone mode (the agent serves the
  per-task and phase gates too, and a fourth mode to protect them is more surface than a new
  agent) and doing the forecast in the skill body (orchestrators, not workers). The reviewer's
  own report becomes run-state evidence under `.artel/run/<TICKET_ID>/reports/`, which also
  closes the store-mode draft's open question about `review-claude.md` / `review-second.md`.
  Design: `docs/superpowers/specs/2026-09-02-deep-review-forecast-design.md` (local —
  `docs/superpowers/` is untracked).
- **2026-09-02 — The forecast has its own lookup budget and always writes its mode.**
  [review-forecast.md](review-forecast.md) §3 allows `search_knowledge` ×16 and `related` ×4
  per run — the first deliberate deviation from [knowledge-consultation.md](knowledge-consultation.md)
  §3's four searches, because a forecast needs about one search per change unit and the unit
  count is bounded by the diff, not by curiosity. And §1's mode line is written even when the
  adapter is `none`, deviating from consultation §4's no-record rule: the forecast table is a
  fixed part of a document the person asked for, and a table of dashes with no reason is the
  ambiguity §4 exists to prevent. The number is a Laplace-smoothed rate over judged precedents
  (§5), shown with its evidence, a dash at zero precedents — a grounded prior, not a model;
  kartoteka holds no "author changed the code" signal, so a fix request is judged from the
  thread text. Threshold 70 over the proposed 60 (`review.forecast.threshold`): with two to
  five precedents the estimate moves ten or fifteen points on one reclassified thread. The
  reviewer roster is `review.forecast.reviewers` because it changes; unlisted participants
  weigh 0.5, a placeholder to revisit against real outcomes.
- **2026-09-02 — Applying a forecast's fixes goes through `## Code Review Fixes`, not plan
  mode.** After writing the file the skill asks which set to apply and appends the chosen task
  blocks to the ticket-wide `tasklist.md`, then `Skill: implementer` once per task and
  `verify.commands` once — the pipeline's own review-fix path ([task-queue.md](task-queue.md)
  §6: file-scan work, never mirrored until 2026-09-19, below). No re-review loop; re-running
  the skill refreshes the forecast.
- **2026-09-04 — `knowledge.project` names the kartoteka namespace, with no default.**
  kartoteka 0.31.0 namespaces its store and index by project so one daemon can serve several
  repositories out of one database, and it refuses any write — `POST /api/artifacts`,
  `task_create`, `task_ready` — and `related()` that name none. artel carries the name as
  `knowledge.project` beside `adapter` and `baseUrl`, the block kartoteka's own integration
  note suggested, and puts it on **every** call: required where kartoteka requires it and as a
  scope on the reads (`search_knowledge`, `index_status`, `task_list`, `artifact_list`), which
  is what retires the six places where the docs justified the gate by kartoteka serving one
  project only. No
  default, deliberately: kartoteka removed its own because a guessed project appends to
  another project's deliberation trail, and a slug derived from the directory name would be
  exactly such a guess. A missing or malformed value is a configuration error resolved
  *before* the gating tables rather than as a fifth row — it is not a capability question,
  the tables are pinned at four rows, and `deep-review` already handles a bad adapter value
  the same way — with one record line spelled identically in all three contracts. The
  unscoped `index_status()` that every consultation already opens with doubles as the
  registration check, because a scoped read for an unregistered project answers with silent
  zeros. Rejected: a fallback to `ticket.projectKey` lower-cased (a Jira key is not a
  namespace, and two repos sharing one is the case the namespace exists for), and carrying
  the project in `scripts/tasklist_tasks.py`'s output (the script contacts nothing and the
  orchestrator reads the config for the gate anyway). Released as 0.9.0 — a breaking config
  change, minor pre-1.0 — in step with kartoteka's coordinated release.
- **2026-09-04 — `issue-draft` drafts against a template, consults kartoteka, and asks once
  before it writes.** A reading of the corporate Slack↔Jira bridge (`slackjira-service`) found
  its issue text comes from one structured-output call whose prompt is, item for item, the
  generation rules the skill has carried since the `jira-issue-ru` port; there was no prompt
  to adopt, and its Slack-side context handling and AI routing step were not adopted — input
  is text or a local file, and no issue type is inferred. What carries over is the principle
  that a draft is always produced and its gaps are listed rather than guessed. The skill now
  renders one universal, self-describing template (each section's
  `<!-- required|optional … -->` comment is its rule; a host overrides the whole file at
  `.artel/templates/issue-draft.md`, presence being the switch, as with
  `.artel/sensitive-paths.json`), consults kartoteka under the read-side contract to close
  gaps before anyone is asked — quoted and attributed, `⚠ NON-CURRENT` closing nothing, with
  two declared deviations (a tool error stops the consultation, not the draft; nothing is
  recorded under `<specs.dir>`) — and then asks the four highest-ranked remaining gaps in one
  `AskUserQuestion` round, listing what it did not ask or was not told under Missing Details.
  Slack-export input and the multiple-suggestions mode go; `language.pr` stays the output
  language and the dialect stays adapter-driven. Rejected: a drafting agent (the question
  round would cross the agent boundary twice, and utility skills stay procedural workers),
  per-type templates (they need exactly the type inference the rules forbid), and an
  iterative interview (one interruption per invocation). Released as 0.10.0 — a capability
  added and two behaviours removed, minor pre-1.0.
- **2026-09-05 — `knowledge.tokenEnv` names the kartoteka credential; the config never holds
  it.** kartoteka 0.32.0 (E3 phase 1) puts a bearer token on the whole port once
  `[auth] enabled = true` — every hosted daemon — and asked artel for three things: a config key
  naming the variable, the `Authorization` header on the mirror hook, and `--header` on the MCP
  registration. The key carries a variable's *name* because `.artel/config.json` is committed
  team configuration and a token is one machine's credential. A named variable that is unset
  sends the request unauthenticated rather than logging `misconfigured`: one committed config
  then serves a laptop against a loopback daemon with auth off and a host against a hosted one,
  and the daemon — not the hook — decides whether a token was needed. So a `401` is classified
  by what the hook had: a token sent and refused is a `reject` (permanent until the operator
  acts, like every other contract refusal), none sent is `misconfigured` naming the empty key or
  the unset variable. The default is empty, inert like every other optional key, over
  `"KARTOTEKA_TOKEN"`: an explicit log line beats a silent convention, and the setup interview
  suggests the conventional name anyway. The MCP session's token stays host wiring, not artel
  config — there is still no MCP URL in the config — because both clients expand an environment
  variable inside headers (`${VAR}` in `.mcp.json`, `{env:VAR}` in `opencode.json`), so one
  export feeds the hook and the session. Rejected: a file path to the token (a path in committed
  config points at a secret on every machine), and folding the token status into the adapter
  line of the host status (a separate line, presence only, never the value). Two guards came
  out of review: a value with control characters is `misconfigured` by name before any header
  exists — `http.client` would otherwise refuse the header with an error that echoes it, the
  one path on which the token could have reached the log — and a token is never sent over
  plaintext `http://` off loopback, since kartoteka refuses such a bind without TLS and the
  only thing at that address is a proxy's upstream port. The hook's proxy
  bypass stays, its promise restated as "the document goes to `baseUrl` and nowhere else", and
  the 2-second timeout stays until a hosted daemon shows it short. Released as 0.11.0 — an
  additive key with an inert default, minor pre-1.0; no coordinated release this time, since
  kartoteka's defaults are byte-identical to 0.31.0.
- **2026-09-05 — Pipeline gate 0 invokes `generate-idea` under every tracker adapter.** Resolves
  the reader-test finding of 2026-08-08 (porting-plan.md, Phase 6): gate 0 previously ran
  `generate-idea` only when `tracker.adapter` was not `"none"`, and under `"none"` merely relied
  on a `$1` description file or a pre-existing `idea.md`. Nothing in the pipeline ever wrote
  `idea.md` on that path, and gate 2 (`generate-vision`) hard-requires it — so an untracked run
  died at the vision gate with `Error: idea file not found`, whether or not a description file
  was passed. Gate 0 now delegates to `generate-idea` unconditionally, passing `$0 $1`. No branch
  is needed in the orchestrator because the skill already branches on `tracker.adapter` itself:
  its `"none"` path reads the description file, or runs the same input gate `analysis` does when
  there is none, and its pipeline-invocation preflight skips silently when `idea.md` exists, so
  resume semantics are unchanged. Rejected: teaching gate 2 to tolerate a missing idea (the idea
  is a real input to the vision, not ceremony), and leaving the seeding to the operator (the
  workaround [testing-flutter.md](testing-flutter.md) carried — a pipeline that cannot start
  itself from its own documented arguments is a defect, not a runbook step). This restores the
  `"none"` adapter as a first-class path, which is what makes artel usable in a repo with no
  tracker on day one.
- **2026-09-12 — `init-branch` reads the current branch first and creates one only when asked.**
  The port derived `feature/<TICKET_ID>` and checked it out or created it on every run, matching
  existing branches by exact name, so a host whose branches carry a slug
  (`feature/<KEY>-<num>[-<phase>]-<slug>`, the originating project's convention) got a duplicate
  branch each time. The skill now scans the current branch name for a
  `<ticket.projectKey>-\d+` token (the same scan `pr-create` and `address-pr-comment` use).
  Same ticket → stay, no git change. Different ticket → stop: restoring one ticket's spec trail
  onto another ticket's branch mixes the two, and switching away from someone's in-flight branch
  is not a setup step's call. No token → one question: check out an existing branch for the
  ticket (found by the same token scan, so a re-run whose generated slug differs still finds it),
  create `feature/<TICKET_ID>[-<N>]-<slug>`, or stay. Staying still runs the rest of the setup,
  since restore and `/init` are useful on any branch. The phase suffix is not compared: a phase-2
  run on the ticket's phase-1 branch stays. Rejected: a `branch.template` config key (no second
  host needs a different shape yet, and the prompt accepts a typed name for a one-off `bugfix/`),
  and falling back to the branch's ticket ID when no argument or `.active_ticket` is given (not
  asked for; ticket resolution stays uniform with `orchestrator-common.md` §2).
- **2026-09-15 — The spec trail does not adopt the Open Knowledge Format; kartoteka gets the part
  that fits.** Evaluated OKF (`GoogleCloudPlatform/open-knowledge-format`, v0.2) as the format for
  artel's generated specs. Declined: a ticket's spec trail is a workflow record with gate states,
  not a set of curated concepts someone keeps current and vouches for, which is what OKF's trust
  and lifecycle fields describe — and no artel consumer reads OKF. The spec is also young; v0.2
  already broke two v0.1 fields. The review sent two requests to kartoteka instead: an
  `export --okf` of a project's corpus, which kartoteka declined on the same grounds (its
  `PROJECT.md` §9), and stripping YAML frontmatter from artifacts on its index path, which
  shipped in kartoteka 0.35.0. The OKF ideas still worth borrowing if artel ever writes
  frontmatter are parked under "Open follow-ups" above. The prompt that carried the requests is
  `docs/superpowers/prompts/2026-09-15-kartoteka-okf.md` (local — `docs/superpowers/` is
  untracked).
- **2026-09-16 — the configured platform is enforced, not merely documented.** Every PR-touching
  skill already branched on `vcs.adapter`, but that branching is prose a model can drift past. A
  `PreToolUse` hook (`hooks/vcs_guard.py`, always armed — unlike `sensitive_guard.py`, it is not
  gated on an autonomous run) now denies any call that *writes* to a platform other than the one
  `vcs.adapter` (pull requests) or `tracker.adapter` (issues) declares. Domain is derived from
  the **platform**, not the tool name: Bitbucket answers to `vcs.adapter`, Jira to
  `tracker.adapter`, and GitHub — which hosts both — is judged against both. A review during
  implementation found that an earlier name-based heuristic (routing on whether a tool's name
  contained `issue`) could send a Bitbucket write into the tracker domain, where the default
  `tracker.adapter: "none"` left it unenforced; deriving the domain from the platform instead
  closed that gap. Foreign **reads** stay allowed, which is what lets `migrate-prs` read the
  Bitbucket PRs it recreates on GitHub. Verb extraction is positional, never substring:
  `bitbucket_get_pr_comments` is a read whose name contains the write token `comment`. An
  unrecognized verb is denied (fail closed); `guard.extraReadTools` rescues an unrecognized verb
  only, never a recognized write. Rejected along the way: a `vcs.repo` config key (it would
  duplicate `origin` and go stale — `origin` stays the single source of truth for coordinates),
  and moving `.active_ticket` or the run state into `.artel/config.json` (three different
  lifetimes — committed team config, a per-worktree pointer, and gitignored per-run state —
  and `.active_ticket` is referenced by 29 skill bodies, seven agent definitions and four hook
  modules: `grep -l active_ticket skills/*/SKILL.md agents/*.md hooks/*.py`). Bitbucket stays
  supported: artel is a public plugin. Released as 0.13.0, alongside `/artel:set-home` (moves a
  project between platforms) and `/artel:migrate-prs` (recreates a Bitbucket project's still-open
  PRs on GitHub) — see [CHANGELOG.md](../CHANGELOG.md).
- **2026-09-16 — `v0.13.0` is tagged on the merge, not on its `chore(release)` commit.** Ten
  commits landed after `ebfaeb3 chore(release): v0.13.0` — the VCS guard's write-detection
  fixes, OpenCode host guarding, `set-home`'s remote restore, and `tests/test_vcs_guard.py` —
  and every one of them amended the `[0.13.0]` CHANGELOG section in place instead of opening a
  new `[Unreleased]` one. The notes therefore describe the merge tip (`d473140`), so that is
  where the tag sits. `bump-version`'s Step 6 tags the release commit, which is correct whenever
  nothing follows it; when a release is finished on a branch afterwards, the tag follows the
  notes rather than the commit that first carried the version. The general rule: the tag points
  at the tree the `[<version>]` section actually describes.
- **2026-09-17 — one ticket, one worktree, one session.** To run several sessions on one host
  repo, a ticket's work can move into `.claude/worktrees/<name>` and the current session moves
  with it (`EnterWorktree`); `/artel:return-from-worktree` hands the branch back to the main
  checkout. The git work lives in a tested script (`scripts/worktree.py`), not in skill prose:
  stashes, the one-branch-one-worktree rule and removal are where work gets lost. Rejected:
  letting Claude Code create the worktree (`EnterWorktree(name)` names the branch
  `worktree-<name>`, carries no uncommitted work, and `ExitWorktree(remove)` deletes the branch);
  sibling directories outside the repo (they need an approval to enter, and a session inside a
  worktree can only switch to paths under `.claude/worktrees/`); merging the task branch locally
  on hand-back (it would bypass the PR flow). Uncommitted work travels as a stash, dropped only
  after it applied, so a failure always leaves it recoverable. The context store is shared by
  symlink, the run state moves, and host files are copied per `.worktreeinclude` — Claude Code's
  file, so one list serves `claude -w` too. The two skills are user-invoked only, so
  `init-branch` follows the shared procedure in [worktrees.md](worktrees.md) rather than chaining
  one. The move exposed a latent bug: hooks run from `$CLAUDE_PROJECT_DIR`, which per Claude
  Code's docs stays on the main checkout, so every gate checked the wrong tree in any worktree
  session; `hook_common.read_hook_input()` now moves into the session's linked worktree. Released
  as 0.14.0. Spec: `docs/superpowers/specs/2026-09-17-worktree-isolation-design.md` (local).
- **2026-09-19 — Fix-section tasks are recorded in the task queue, never offered.**
  `## Code Review Fixes`, `## Runtime Fixes`, `## Verify Fixes` and `## Final Verification`
  become rows: one parent per section (`CRF: Code Review Fixes`, …) and a child per checkbox
  titled `<CODE> · <source> · <checkbox text>`, created by whoever appends the checkbox, right
  after the append. On a host run on 2026-09-18 a deep review's 21 fix tasks ran for hours
  while `/artel:tasks list` read "queue drained". They are never `ready`: `task_ready` claims
  the oldest ready row for the ticket with no notion of section, so a ready fix row would go
  to any queue-path implementer and break phase-scoped claiming. The implementer still finds
  its task by file scan and moves the row by `task_update` (`in_progress`, `done`, `blocked`).
  The row is a record, the file stays the source of truth, and no holder is recorded, because
  only a claim sets one. Rejected: claimable fix rows now (that needs `task_ready`'s
  `parent_id`, the open follow-up above) and invisible ones (the old behaviour). `<source>` is
  a `### <source>` heading each writer opens its batch with, because titles are identity and
  `task_create` ignores the status of an existing title: a re-appended task matching an old
  `done` row would come back `done`, invisible again. The script warns on a repeat inside the
  file, and the mirror warns on an open box that resolves to a `done` row. The heading was
  chosen over a hidden HTML marker (people and LLM copies drop what they cannot see) and a
  per-task `Source:` bullet (every writer, every task). Phase files are mirrored for their fix
  sections, which live nowhere else, and the source names the phase. Fix writers create
  `data.sections` only; `data.sections` is absent when empty, so a tasklist without one prints
  exactly the 0.14.0 output. The implementer, not the orchestrator as first proposed, moves a
  `HITL:` fix row `blocked` and back: it holds the row id, and its `HITL:` line carries none.
  The reviewer agent writes the batch and `run-reviewer` records it, which gained `--local` so
  a local-only `feature-development` run still writes no rows. `/artel:tasks` gained
  `add --fix` and refuses to `release` a fix row, since releasing sets `ready`. kartoteka
  needed nothing new. Prompt: `docs/superpowers/prompts/2026-09-19-review-fix-queue.md` (local).
- **2026-09-22 — kartoteka is the spec store, activated by `knowledge.adapter` alone.** With
  the adapter on, spec documents live in kartoteka's artifact store and nowhere else; no
  `specs.store` key, because a project that consults kartoteka and keeps a second copy of its
  trail on disk is the duplication being removed. Supersedes the unbuilt 2026-08-31 store-mode
  design. Design: `docs/superpowers/specs/2026-09-22-kartoteka-spec-store-design.md`.
- **2026-09-22 — Agents speak MCP; edits are server-side patches; the tasklist stays a
  document.** kartoteka 0.43.0 added `artifact_patch`, so Read/Write/Edit map one-to-one onto
  `artifact_get`/`artifact_put`/`artifact_patch` and every agent keeps its logic. The
  queue-owned tasklist was deferred, not rejected; a write-through cache under `.artel/run/` was
  rejected as a local copy.
- **2026-09-22 — Scripts reach kartoteka over HTTP (`scripts/spec_store.py`).** Documents go
  script to script by pipe, never through an orchestrator's context; reverses 2026-08-31's
  "scripts stay offline", at the cost of a CLI-minted token where MCP signs in with GitHub.
- **2026-09-22 — The storage decision is a per-ticket file with a freshness window.**
  `.artel/run/<TICKET_ID>/spec-store.json`: sub-skills inherit it without a flag, the guard reads
  it, migration flips it.
- **2026-09-22 — Nothing is saved locally without asking; mid-run never continues locally.**
  Later gates read documents that exist only in kartoteka, so an outage pauses the run; an
  unsaved document is kept locally only with permission and moved in on resume.
- **2026-09-22 — Migration compares hashes against every stored version.** "The mirror can only
  lag" stopped being true once store-mode writes exist. `specs.allowLocalDeletion` was dropped:
  deletion is verified and confirmed instead.
- **2026-09-22 — A PreToolUse guard enforces the store** (`hooks/spec_store_guard.py`), because
  a stale sentence in any of sixty prompt files would otherwise fail silently into a local copy.
- **2026-09-22 — Migration switches a ticket to kartoteka only when nothing is left behind.** `migrate
  apply` flips the storage decision only when the ticket's whole local trail is current, stale, or
  resolved to the stored copy. A run the user kept local is never redirected while content they chose
  to keep is still on disk.
- **2026-09-22 — A headless migration uploads, but never deletes except pending saves.** Uploads are
  append-only, `expected_version`-guarded and verified, so they need no confirmation. Deleting a user's
  files does, so `--no-prompt` deletes only under `--pending-only`.
- **2026-09-22 — Migration classifies each local copy on its own, and never auto-uploads around a
  redaction.** From plan 3's final review:
  - a working-tree copy and a stale context snapshot of one document are judged separately;
  - a copy that may hold redacted text is always a conflict, shown with no diff;
  - `keep-stored` needs a stored version;
  - a `keep-local` answer is pinned to the version the user saw.
- **2026-09-23 — Images are inputs, not evidence.** `figma-analyst`'s `design/` screenshots are
  what the implementer builds from and what the validator judges runtime screenshots against. So
  they must travel with the documents that embed them. This amends the 2026-09-22 design's §1.2,
  which had kept `design/*.png` on disk as gate evidence. Runtime screenshots move with them.
  Evidence *text* (`observation.md`, `verify/*`, `findings.json`) stays on disk.
- **2026-09-23 — A separate attachment store, not binary artifacts.** kartoteka 0.44.0 keeps
  images in their own path-keyed, content-addressed store. Every text-only invariant of the
  artifact store (`artifact_get`, `artifact_patch`, the indexer, the renderer), and every
  document listing artel reads, stays untouched. It is HTTP only: producers need a script
  anyway, and viewing images through MCP depends on host support that is unverified on
  OpenCode.
- **2026-09-23 — A sweep at fixed points instead of per-producer uploads.** Images arrive through
  Bash, `curl`, host scripts and simulator tools, which no hook sees. The enforcement is
  `spec_store.py image sync`, run at the end of design analysis, before each checkpoint commit,
  in `pr-create` and at completion, together with a staging exclude. A failed sweep never
  pauses: nothing is lost while the images stay local and untracked.
- **2026-09-23 — Hard-require kartoteka 0.44.0.** It follows 0.16.0's hard requirement of 0.43.0,
  and avoids a mixed mode where documents are stored but images stay files. Design:
  `2026-09-23-kartoteka-spec-images-design.md`.
- **2026-09-23 — A tracked image's age is its last commit's author time.** Git resets mtime on
  checkout, so judging a committed image by mtime would let an old image become the newest stored
  version during migration. For a copy unchanged since HEAD, migration's `successor` rule uses
  `git log -1 --format=%at`. A locally modified copy keeps its mtime. No usable time means
  `conflict`.
- **2026-09-23 — An unrecoverable sweep is surfaced whole.** `image sync` exits `2` with kind
  `unrecoverable` when a file can be neither verified nor put back. The bytes are renamed to
  `<cache file>.unverified`, the message names that path and where the file belongs, and
  orchestrators copy the whole message into the journal and the report without pausing.
- **2026-09-24 — The gate diet.** Three real runs (AW-3270, AW-3187, AW-3342) showed the per-task
  whole-tree gate never found a task-owned defect and forced a hand-made baseline policy every
  time, the QA gate returned twelve positive verdicts in twelve, and the final check existed
  four times. Design: `docs/superpowers/specs/2026-09-24-gate-diet-design.md`; evaluation:
  `2026-09-24-workflow-evaluation.md`. Decisions:
  - **One contract, one runner.** `docs/gates.md` is the schedule; `scripts/verify.py task |
    checkpoint` are the gates; skills call them by name and never restate a command list.
  - **The task gate is `verify.fast` plus the tests a task touched** (`verify.test`, scoped by
    `verify.testSurface` — file globs only, never `test/**`, which selects helpers and mocks).
  - **The full gate runs at every phase checkpoint and nowhere else**; the final gate is the
    last checkpoint unless a `verify.surface` file changed since.
  - **Baseline by finding key, recorded once at a fresh arm**, never on resume; keys uncapped on
    the checkpoint gate; a stage green at arm time that fails silently later is red.
  - **QA and the validator leave the pipeline**, no switch: the reviewer carries the criteria
    table and the manual-checks list; the orchestrator's completion gate is an eight-fact
    checklist. Both skills stay à la carte.
  - **No `## Final Verification` section**, no gate-running tasks; older tasklists still parse.
  - **Fix-section parents close with their last child** and reopen on append — the follow-up
    "a generated ticket never reads fully done" is resolved on artel's side.
  - **Docs once per ticket**, on the last phase before its checkpoint commit.
- **2026-09-24 — `issue-draft` renders the team's per-type templates.** The corporate
  `jira-task-formatting` / `jira-bug-formatting` / `jira-epic-formatting` skills (and their
  shared Confluence-markup reference) were compared with `issue-draft` on ten real
  adguard-wallet tickets drawn from kartoteka, each drafted by the old skill and by the
  candidates in isolated runs and scored mechanically and by a blind judge given the team's
  conventions. The candidate won ten of ten in both rounds, on format alone — both sides
  invented and dropped next to nothing. Decisions:
  - **Three templates, one skill.** `task`, `bug` and `epic` templates replace the universal
    one; the type comes from `--type`, else the words of the request, else a defect as the
    source's main subject (bug), else task. An epic is never inferred. This reverses 0.10.0's
    rejection of per-type templates: that rejection assumed the type had to be inferred as a
    tracker field; here it only picks a template, and the user names it whenever it is not
    obvious.
  - **A `keep` rule beside `required` and `optional`.** The team's templates show fixed
    headings and table rows even when empty, for the reader to fill; `keep` renders them
    empty rather than padding or dropping them.
  - **The description holds only the issue.** Open questions move from a Missing Details
    section to the report — the team's templates have no such section and a judge scored it
    as noise.
  - **The team's markup rules live in a reference file** (`references/jira-wiki-markup.md`):
    bare links, `-` bullets, no blank lines inside lists, `| |` cells, escaped braces — with
    one deliberate correction, `----` for the horizontal rule, because the team template's
    `---` renders as an em dash (real tickets show it).
  - **Pasted tracker exports are filtered**: bot comments dropped, mentions kept only on
    contact or reviewer lines, unfilled template text treated as no data.
  - **Two long-standing input bugs fixed**: text with whitespace is never a path candidate
    (any pasted URL used to trigger the path question), and in free text only
    `<projectKey>-<digits>` is a ticket key (bare numbers used to match).
  - **The skill stays English; the drafts stay in `language.pr`.** Russian trigger phrases
    and headings from the source skills were not carried over; headings are rendered in the
    output language.
  - **Rejected:** three separate skills (they would triple the kartoteka and question-round
    machinery for a difference that is only the template), and Russian-literal templates in
    the plugin (a host that wants exact wording overrides the template).
- **2026-09-24 — `issue-draft` gathers context through an `issue-scout` agent.** The operator
  asked for drafts that carry the code they touch, links and parent looked up rather than asked,
  and the history and decisions of the area, with fewer questions — at a few minutes per draft.
  A read-only agent reads kartoteka (1 · ≤ 5 · ≤ 10), the tracker (≤ 6 issues), Figma frame
  names (≤ 6 links) and the host code (≤ 20 lookups) and returns a fact sheet; the skill closes
  gaps with `stated` facts, asks what stays open, and places at most six facts (three of them code) in the team's citation style, surveyed from ~95 adguard-wallet tickets (bare keys in relation sentences,
  inline code, decisions attributed to a person and date, no verbatim quotes). Decisions:
  - **One agent, before the question round.** 0.10.0 rejected a drafting agent because the
    question round would cross the agent boundary twice; retrieval crosses it once. Rejected:
    reusing researcher / figma-analyst (they write spec-trail artifacts) and inline retrieval
    (it floods the user's session).
  - **Paraphrase with attribution, a declared deviation from the consultation contract's §5.**
    The rule exists because later stages read artel's documents as instructions; a draft is read
    and filed by a person first, and the team cites by attribution. Retrieved imperatives still
    never become directives, and ⚠ NON-CURRENT travels verbatim.
  - **AC take nothing from retrieval**, and `inferred` is allowed only for where in the code the
    work lands — history must not turn into requirements.
  - **The Related section is gone**: related tickets are cited inline the way the team writes
    them; leftovers go to the report's Also found.
    - **`--local` leaves only the code source on** — it is the one source that is not the network.
  - **Six facts, three of them code, and noise at 3.5 accepted.** The first evaluation round, at
    eight facts, scored noise 3.5 against the 4.5 target and invented two Figma labels. The fix
    pass — source labels win, facts that change how the issue reads rank before code, a report
    heads-up for done or superseded work — removed the invented facts; the operator accepted
    noise at 3.5 on 2026-09-24 rather than trade away context.
- **2026-09-25 — Spec documents carry a document header, written by artel and validated by
  kartoteka.** `version:` is mandatory: it names the store version a body descends from, the one
  record an outage-era copy has of its base; `/artel:migrate-specs` three-way-merges a copy made
  from an older version. A `.artel/context` snapshot is never merged, a kept merge file answers
  for the version it was merged against, and a verified upload aligns the local copy to the bytes
  kartoteka holds. Design: `docs/superpowers/specs/2026-09-24-document-header-design.md`.
- **2026-09-25 — Documents cite each other by `workspace:` reference**, copied from kartoteka's
  `ref:` line and resolved by its dashboard at render time; the files path keeps logical paths,
  and no document cites `.artel/`. Rejected: daemon URLs in stored text, ticket-relative links, a
  `sources:` header list.
- **2026-09-25 — The kartoteka 0.46.0 floor is documented, not probed**: kartoteka exposes no
  version, and an older daemon only loses validation and `ref:` lines, which degrade to prose.
- **2026-09-29 — Debugging is a contract, a pipeline rule and an inline skill.**
  `docs/debugging.md` holds the discipline: no fix before the cause is understood; investigate,
  compare, hypothesise, fix; a failing test first; a structural fix escalates. The inner loop's
  red `test` stage follows it (one hypothesis per iteration), the implementer follows it on a
  behavioural fix-section row (red evidence in `verify/repro-…` before the fix), and the reviewer
  flags a `behavior` row closed without that evidence. `/artel:debugging` is an inline worker like
  `knowledge`: debugging needs the person and the session, so no agent. The rule aims at the fix
  sections because that is where bugs surface: 66 implementer reports across AW-3187, AW-3270 and
  AW-3342 never needed more than two verify iterations, while the review gate found something in
  7 of AW-3187's 8 phases. The text is adapted from superpowers' `systematic-debugging` (MIT;
  `THIRD_PARTY_NOTICES.md`); AdGuard's SDD v2 `debugging` contributed ideas only — the structural
  criteria, the handoff to the invoker, the CI, dependency and secrets cases — because its
  repository carries no licence. Rejected: contract and pipeline only; skill only. Design:
  `docs/superpowers/specs/2026-09-29-debugging-design.md`. Fixture eval (3 bugs × no skill /
  superpowers / artel): passed — all nine runs named the cause, fixed it at the origin and went red
  first, so the fixture saturates; blind rankings put superpowers (mean rank 1.50) and artel (1.83)
  ahead of no skill (2.67), and the unguided arm was the one that widened its fix. History replay
  (2 bug tickets, 2 AW-3187 review-fix rows, replayed on `adguard-wallet`): passed — the new arm
  never scored below the old, and both new implementer runs left a red `repro-…txt` before their
  first behaviour edit, which the v0.21.0 brief never produced; on the bug tickets both arms reached
  the same diagnosis, so the skill changed the evidence and the report, not where the model looked.
- **2026-09-29 — No whiteboard.** SDD v2's `using-whiteboard` (a local browser tab the agent
  draws mockups into) was assessed and not adopted. Few of artel's questions are visual — the
  analysis interview's UX branch without Figma, an occasional architecture choice in the vision —
  and after the pause the run is unattended. `AskUserQuestion` previews and Mermaid in spec
  documents cover them. A port would be about 2,600 lines rewritten clean-room (SDD v2 is
  unlicensed), artel's first long-running listener and its first CDN dependency. Revisit if artel
  gains a pre-ticket design entry point.
- **2026-09-29 — SDD v2's sizing, `Implements` line and plan-review rubric wait for sub-project 2**
  (the single orchestrator): all three change the entry head, the task grammar or the step before
  the pause, which that redesign rewrites. See Open follow-ups.
- **2026-09-29 — Artel is validated by use on real projects, not by separate smoke tests.** The
  maintainer runs artel on real host projects, and the owed live checks are closed as passed on
  that basis: Phase 6's non-Dart end-to-end dry run; store mode and spec images (0.16.0,
  0.17.0); the gate diet (0.18.0); the document header and references (0.21.0); the debugging
  discipline's first real `behavior` row (0.22.0); the `issue-draft` operator smoke test
  (tracker reads, the interactive question round, the epic label hints); and the worktree round
  trip (0.14.0). Specs and plans no longer carry a live smoke-test task or an owed-smoke-test
  follow-up; a defect found in real use is fixed as a bug. The worktree design's two parked
  extensions stay under Open follow-ups.
- **2026-09-29 — Sub-project 2 is split into 2a, 2b and 2c, 2a first.** 2a is the task grammar
  and dependency order, 2b one orchestrator, 2c parallel seats; 2b and 2c both consume 2a's
  routes and waves. Rejected: one spec with three or four plans (too large to review as one
  design); starting with 2b (it would merge the orchestrators on a task format about to change);
  dropping 2c (kept, but last: it carries the most risk for the smallest saving). Design:
  `docs/superpowers/specs/2026-09-29-task-grammar-design.md`.
- **2026-09-29 — A task is a block, and the parser is its only reader.** A `### Task N.M:` block
  with field bullets — `Files:`, `Depends on:`, `Route:`, `Test:`, `Produces:`, `Implements:` —
  and its checkboxes as steps is one queue row and one implementer dispatch
  (`docs/task-grammar.md`). `Depends on:` names tasks of the same iteration only: earlier
  iterations are done before a task runs. Readiness is computed from the document's ticks
  (`ready_now`), so promotion follows dependencies and never row order — AW-3342's D4, where
  retitled rows took tail ids and ran against file order, cannot recur; and a task-format
  tasklist is first mirrored only after approval, so the fold-back leaves no stale row.
  Rejected: the checkbox as the unit (fields on every line, 100+ rows on an AW-3187-size
  ticket); the iteration as the unit (no order inside it); a fenced YAML block per task (harder
  to edit, and YAML patched through `artifact_patch` is the failure class of 0.21.0's quoting
  bug); the queue owning the graph (it fails on the files path and on `--local`).
  History replay (AW-3342, AW-3270): four of five criteria met — AW-3270's one-wave check not
  met as specified, because the rewrite moved each ARB edit into the dialog task that uses it;
  --check green at round 1 and after the approval fold-back (gate 4.2 holds already-met
  questions for the pause); D2 declared; D4 simulation clean over 18 claims; plan review 3 of 44
  findings judged plan-changing. The replay found two defects, fixed before scoring: the
  `missing-file` rule ignored files an earlier task creates, and the task gate ran `verify.fast`
  on paths outside `verify.surface`.
- **2026-09-29 — Routes replace the run-wide per-task review.** Each task is `light` or `full`:
  declared by the planner, floored by the parser (a sensitive path, a HITL tag, more than
  `ROUTE_FULL_FILES = 5` files) and at runtime (an earlier deviation on its files, kept in
  `run-state.json` `deviation_files`), overridable at the pause, where a change is written back
  as `— set at approval`. `review.perTask: true` now raises every task to `full`. It is the shape
  run modes already have. Rejected: the classifier alone (it loses the planner's judgement); the
  planner alone (a sensitive-path task runs light when the planner forgets).
- **2026-09-29 — Requirement IDs live in the PRD, and the plan is reviewed before the pause.**
  The analyst writes `## Requirements` (`R<n>`, stable, with `withdrawn` and `already met`
  markers); each task's `Implements:` cites them. `tasklist_tasks.py --check` proves grammar,
  coverage, paths and the absence of placeholders on every path that writes a task-format
  tasklist, and on `feature-development` the reviewer's plan mode grades what a parser cannot
  (gate 4.2, at most `MAX_PLAN_REVIEW_ROUNDS = 2`). IDs never enter code, tests or commit
  subjects. Rejected: IDs in a tasklist preamble (the writer would grade its own coverage) or in
  the vision; a parser-only or an agent-only plan review. SDD v2 contributed the `Implements`
  line and the rubric as ideas only (no licence file).
- **2026-09-29 — Old-format tasklists keep working until 2b.** Detected per file; one row per
  checkbox, promotion by iteration, `review.perTask`, no plan review. First proposed to end
  after one release and corrected during design: `dev`'s mini-interview work list writes the old
  format until 2b redesigns that head. See Open follow-ups.
- **2026-09-30 — A `sonnet` implementer for `light` tasks was measured and rejected.** Across
  322 host dispatches (2026-08-31 → 09-30) the `opus` implementer was 59 % of subagent spend,
  every task at the same tier, so the plan was to let the route pick the model (`light` →
  `sonnet`). An A/B replay ran AW-3342's nine `light` tasks on both models from the same
  history-free base tree, judged blind on `fable`: FAIL — objective checks hold; judged no worse
  on 2 of 9, with sonnet-only Blocking/Important defects; mean cost $0.44 (sonnet) vs $1.63
  (opus). `sonnet` needed fewer turns on every task and both code tasks passed their checks on
  both models, but the judges preferred `opus` on seven of nine — mostly documentation, for depth
  — and unshared Minor defects ran 22 to 8 (Important: 2 each). The replay's first run was
  discarded: its clones carried the host's git history and arms recovered the original files from
  it. The route-to-model helper was not built.
- **2026-09-30 — Per-dispatch models are borrowed for step-ups and the final review only.** A
  fix round that follows a failed one runs the implementer on `fable` (`/artel:implementer
  --model`, autonomous-run.md §5), `deep-review`'s whole-branch reviewer runs on `fable`, and
  `review-forecaster` moves from `opus` to `sonnet` (its `opus` was a starting point to be
  lowered, 2026-09-02). This narrows the 2026-08-25 "not borrowed: per-dispatch model tiering"
  item rather than reversing it: every other dispatch keeps its frontmatter model.
- **2026-09-30 — A skill's `model:` applies only when the person types the skill.** Measured
  over the same host runs: 156 of 166 typed activations switched model, 0 of 230 through the
  Skill tool. `feature-development` and `dev` drop their `model: sonnet` and run on the session's
  model however they are reached; every other skill keeps its line
  ([agents.md](agents.md) `## Models`).
- **2026-09-30 — One orchestrator: `dev` folds into `feature-development`.** Two entry points
  made the person choose the depth of the head once, per invocation, with nothing adapting to
  the work afterwards, and kept most of the tail as the same prose twice. 0.25.0 has one entry
  point in layout A: a thin `SKILL.md` (the shared start, sizing, arming), one file per head
  (`heads/full.md`, `heads/lean.md`, `heads/bug.md`) and one `tail.md` that names no head, so
  it can be moved later. `/artel:dev` stays for one release as an alias for `--head=lean`.
  Rejected: one `SKILL.md` of about 600 lines (every run loads every head, and the tail cannot
  be handed over); heads and tail as separate skills (four internal names in the `/artel:`
  namespace); removing `/artel:dev` outright, keeping it for good, or renaming the merged entry
  point; designing the nested tail — the orchestrator seat — in the same release (it would tie
  the merge to a measurement that may fail, as model selection's did). Design:
  `docs/superpowers/specs/2026-09-30-one-orchestrator-design.md`.
  History replay (sizing over AW-3187, AW-3342, AW-3088, AW-3270 and AW-3444, three repeats
  each; the two lean work lists rewritten without a vision; diagnose mode on AW-3107, AW-3375
  and AW-2580): FAIL — sizing pass, lean work list FAIL, bug head FAIL. Two of the five ideas were
  reconstructed from the work lists' own notes, because the `dev` runs took their request from
  the conversation. Sizing failed its first score on one reason that the ticket's own revision
  section contradicted; it passed after the sizing step gained the rule that every recorded
  reason must be true of the ticket as it stands, with that ticket's three sessions run again.
  The other two misses were accepted by the person. Every unit the rewritten work lists lacked
  was a question the writer had asked and the replay could not answer — no git history for the
  commits one request named, no Figma for the other, nobody to reply — while the plan check was
  green and no writer raised. Two of the three diagnoses named the cause the shipped fix
  addressed; the third named a real cause of the symptom in other code than the fix changed.
  In all three no fix was left in the tree and the first task was a failing test for the cause.
- **2026-09-30 — Size it, say it, keep going.** After the ticket is imported the orchestrator
  sizes the work — `spike`, `bug`, `bounded`, `architectural` — announces the size with its
  reasons in one line and continues without a pause. First match wins: the `--head` flag, a
  recorded `sizing.json`, what exists, then judgement over `idea.md`; doubt goes heavier, and
  `bug` wins any doubt it is part of. Only the person's flag lowers a size; a head may raise it
  (the writer's `RAISE`, a structural diagnosis) until the run is armed — after that, hidden
  complexity is a deviation or an aborted task, as before. Rejected: asking to confirm the size
  (one more question on every run); a flag only (the two-skill choice under a new spelling); a
  re-plan path after arming. Two details differ from what was first sketched: the flag is read
  before a recorded sizing (the other order contradicted "only the flag lowers a size"), and a
  spike's answer goes to `spike.md`, so `research.md` keeps one meaning.
- **2026-09-30 — Every run closes with a PR; the docs stage needs a PRD.** The tail is
  `feature-development`'s, the superset: the completion gate with its eight facts, the PR
  description and the PR gate run behind every head, and a lean `yolo` run now opens its PR
  unattended — the one new external action. Gate 10 is keyed on the PRD, not on the head: a
  ticket whose PRD was written à la carte gets its docs whichever head ran. `dev`'s one extra
  condition — every fix-section parent closed — joins `IMPLEMENT_STEP_OK`. Rejected: one tail
  for every size (a docs pass written from no spec); keeping `dev`'s tail (three size branches
  in the tail, and small work still needing a hand-made PR).
- **2026-09-30 — A bug is diagnosed before anything is planned; a spike is answered and
  stops.** The bug head runs `debugging --diagnose` (reproduce, compare, hypothesise and
  confirm; no fix left in the tree), writes `diagnosis.md`, and only then asks for the work
  list, whose first task is the failing test for the reproduction. A structural cause raises
  the run to the full head; a bug that does not reproduce goes back to the person. A spike has
  no head: `researcher --question` writes `spike.md`, and nothing is armed. Rejected:
  reproduction as the first task after approval (the person approves a work list written
  before the cause is known); two sizes only; a full spike head with a probe plan and a
  throwaway branch.
- **2026-09-30 — Writers stop the old tasklist format now; readers go in 0.26.0.** The lean
  work list is written by the `tasklist-writer` through `generate-tasklist`, with or without a
  vision, in the task grammar; `dev`'s inline mini-interview, the format's last writer, is
  gone. Cost accepted: one `sonnet` dispatch on a tiny change. Every reader keeps its
  old-format path until the cleanup release, because AW-3088 is in flight on one. Rejected:
  removing the readers now, with a converter or without.
- **2026-09-30 — SDD v2's four parked inputs land, as ideas only.** Sizing said aloud and the
  bug-ticket head (above); "Debug it here first" as the first option on three red-gate halts —
  an aborted task, a checkpoint at its verify cap, the runtime gate's second red from app code
  — one attempt per halt (`MAX_DEBUG_HERE_ATTEMPTS = 1`); and an ASCII `preview` on the
  analyst's and the vision-writer's visual questions, at most 12 lines of 60 columns. No
  sentence of SDD v2 is used (no licence file).
- **2026-09-30 — The AW-3270 one-wave criterion was mis-specified; the 2a replay stands as
  passed.** The criterion expected the files of the original Tasks 1–3 in one wave. The rewrite
  had found a real compile dependency — changing an ARB key's signature breaks the dialog that
  uses it — and moved each ARB edit into its dialog task; its own parallel pair came out as one
  wave. The plan was right and the criterion wrong, so the miss recorded on 2026-09-29 is not a
  failure of the task grammar.
- **2026-09-30 — Floor 2 skips tasks that touch only the spec trail.** A task with a
  `[HITL: …]` tag is raised to `full` when at least one of its `Files:` lies outside
  `<specs.dir>/<TICKET_ID>/`; a task with no `Files:` keeps the floor. The 2a replay had shown
  the old floor sending evidence-record tasks — a run log, a verification note — to a code
  review of a record, when the HITL pause already puts a person in the loop. On that replay's
  AW-3342 this leaves 1.8, 1.9 and 1.10 on `light` and keeps 3.3 on `full`. Rejected: dropping
  the floor; leaving it and lowering routes by hand at the pause.
- **2026-10-01 — The OpenCode host moves to the v2 plugin API; v1 support is dropped.**
  OpenCode 2.x does not run v1 plugin implementations, so `opencode/plugin/artel.ts` was
  rewritten v2-only: `execute.before` still denies by throwing, `execute.after` findings now
  mutate the tool result (v2 has no failure channel there), the router uses
  `session.hook("context")`, and the stop gate runs on `session.execution.succeeded` because
  `session.idle` has no publisher in 2.0.x. The generated build maps
  `disable-model-invocation` to `metadata.opencode/autoinvoke: false`, and the glossary names
  the `subagent` tool and `AGENTS.md`. `patch` targets are read from the patch grammar and
  guarded per path, closing the v1 `apply_patch` gap. Agent model tiers stay dropped
  (host-agnostic). Rejected: a dual v1/v2 export; runtime skill/agent/command transforms
  (parked as a follow-up). Design: `docs/superpowers/specs/2026-10-01-opencode-v2-design.md`
  (local).
- **2026-10-01 — The cleanup release gives its number to OpenCode v2.** The 2026-09-30
  decision "readers go in 0.26.0" named the version that shipped today as the OpenCode v2
  host instead, so the dev-alias/old-format-reader cleanup is unnumbered until its
  precondition clears — AW-3088, armed 2026-09-28 on an old-format tasklist, is still in
  flight. The 2026-09-30 entry stands as the record of what was decided then; the references
  that named 0.26.0 for the cleanup (porting-plan Phase 4, the Open follow-ups entry) now
  point here.
- **2026-10-01 — The cleanup release ships as 0.27.0.** AW-3088 was closed by `user-abort` on
  2026-10-01 — its phase-7 work is committed and pushed as `bf5beda24`, and the RUNTIME_OK,
  DOCS_UPDATED, sync-phases, checkpoint, completion, pr-description and PR gates did not run —
  so no ticket remains in flight on an old-format tasklist. Both deletions landed: the
  `/artel:dev` alias (`skills/dev/`) and the old-format tasklist reader paths. A file with no
  `### Task N.M:` block is mirrored only when it is a fixes-only tasklist or a `# Phase N:`
  extract (its fix sections alone); anything else — an iteration heading, a `## Final
  Verification` with no task blocks, an empty file — is refused as `tasklist_malformed`.
  Rejected: keeping the old format for a converter; deleting the readers before the
  precondition cleared (the 2026-09-30 entry).
- **2026-10-02 — The replays are retired; the model distribution completes from superpowers'
  evaluations.** `.superpowers/evals/**` is deleted and no in-repo replay gates a release. The
  mapping 0.24.0's failed replay had dropped lands: the implementer follows its route
  (`light` → `sonnet`, `full` → `opus`) via the new `tasklist-tasks route` helper, and reviews
  scale by scope (task review and re-review `sonnet`, ticket/phase and plan `opus`,
  `deep-review` `fable`). Fix lists keep `opus` → `fable`. No cheap tier: superpowers' cheap
  tier needs complete-code plans artel does not write, and its strict-cost experiments killed
  cheap judgment. Source: superpowers 6.4.1 (`## Model Selection`; strict-cost SDD; release
  #2320). Rejected: a literal three-tier copy with `haiku` and planner tier hints (machinery
  for little payoff); a minimal unblock that leaves the reviewer on `opus` everywhere.
  Spec: `docs/superpowers/specs/2026-10-02-model-distribution-design.md` (local).
- **2026-10-02 — The orchestrator seat ships opt-in: the tail one layer down on `sonnet`.**
  `feature-development`'s step 6 dispatches the new `seat` agent (procedure: `tail.md`,
  unchanged) when `seat.enabled: true`; pauses relay through `pause-request.json` and
  `SendMessage`; a failed dispatch falls back once to the inline tail. Built on superpowers
  6.4.1's published measurement of the same shape — one orchestrator subagent on a mid-tier
  model for a whole plan, opt-in, about half the cost and wall clock (release #2320,
  `claude-code-tools.md`) — after artel's replays were retired (decision log, 2026-10-02).
  Opt-in for one release, then the default flips. Rejected: one dispatch per gate (the main
  thread keeps the churn); the implement loop only (the relay is needed there anyway). Spec:
  `docs/superpowers/specs/2026-10-01-orchestrator-seat-design.md` (local).
  *(Superseded 2026-10-15: the seat went with the Claude Code surface — decision log,
  2026-10-20.)*
- **2026-10-02 — OpenCode names MCP tools `<server>_<tool>`; the VCS guard's token match
  holds there.** The parked unknown is settled from the installed 2.0.21 registry: an MCP
  tool's effective name joins the server namespace and the tool name with one underscore, both
  halves sanitized to `[A-Za-z0-9_-]` (anything else becomes `_`), and the plugin's
  `execute.before` payload carries exactly that name — no `mcp__` prefix. The
  `bitbucket`/`github`/`jira` token `vcs_guard.py` classifies by therefore survives whenever
  either half carries it (`aiguard_bitbucket_create_pr`); a server whose name and tools carry no
  token stays unclassified on either host, as the guard's rule says. Corroborated by a live
  2.0.19 session's recorded tool names (`mcp-compress-router_invoke_tool`) and its permission
  log; recorded in [opencode.md](opencode.md).
- **2026-10-02 — Review evidence discipline ported from AdGuard's `code-review` plugin.**
  A comparison against AdGuard's private `ai-plugins/plugins/code-review` (v0.1.0 snapshot,
  2026-09-28) found four mechanics worth adopting into the `reviewer` agent, and they land as
  one contract: every finding names its evidence (exact `file:line` plus the observed failure
  or violated contract, with reading-only correctness claims marked as such);
  `scripts/validate_findings.py` checks anchors against the reviewed diff's new-side hunks and
  the finding's `scope`; large diffs get the classify / risk-first / consolidate / coverage
  triage; and a pre-existing defect in unchanged code is routed via `"scope": "repository"`
  into its own report section — never a fix task, a forecast unit or a counted finding.
  Mechanics, not text: the source repo is private and carries no licence file, so the prose
  is written fresh. Comparison and rationale:
  [comparisons/adguard-code-review-vs-deep-review.md](comparisons/adguard-code-review-vs-deep-review.md).
- **2026-10-05 — The repo drops the Claude Code dev layout; `AGENTS.md` is the only conventions
  doc, for the plugin too.** `CLAUDE.md` is removed (the same-day pointer is retired), `.claude/`
  is gone — its `bump-version` skill moves to `.opencode/skills/` as a native v2 project skill
  (`metadata.opencode/autoinvoke: false`) — and every live skill and agent body that named the
  host project's `CLAUDE.md` now names `AGENTS.md`, the file OpenCode and Claude Code 2.1.277+
  read. `init-branch` refreshes `AGENTS.md` through `agents-md-generator` instead of the `/init`
  built-in, so the OpenCode build's `CLAUDE.md` and `/init` glossary entries are retired;
  `save-context`/`restore-context` mirror root `AGENTS.md`. History — the decision-log entries
  above and `CHANGELOG.md` — keeps its `CLAUDE.md` mentions as written. The local untracked
  `opencode.json` needed no edit (its `skills` entry is a documented v2 field). Resolves the
  2026-10-01 Open follow-up.
- **2026-10-05 — `save-context` mirrors `AGENTS.md` but never clears it.** The same-day rename
  of the mirrored root doc from `CLAUDE.md` to `AGENTS.md` carried the save-and-clear semantics
  over unchanged — a porting slip, since `AGENTS.md` is not a declutter target but the live
  conventions doc OpenCode and Claude Code 2.1.277+ read from the working tree. `save-context`
  now mirrors it (ticket snapshot + shared latest, newer wins) and leaves the working-tree copy
  in place; `restore-context` restores it only when the working tree lacks it, so a live copy is
  never overwritten by an older store copy — under the mtime known limitation that clobber would
  otherwise be routine. `CHANGELOG.md` keeps the save-and-clear behaviour. Locked in by
  `tests/test_context_store_docs.py`, whose sweep forbids any shipped skill body from removing
  `AGENTS.md`.
- **2026-10-07 — Per-dispatch models land for OpenCode, resolved from `models.opencode`.** The
  host's `.artel/config.json` gains an optional `models.opencode` block; the generated OpenCode
  build resolves each dispatch site (`implementer.light|full|fix|stepUp`,
  `reviewer.task|phase|reReview|plan|deepReview`, `reviewForecaster`, `agents.<name>`) through
  the new `scripts/models.py` and passes the concrete model on the `subagent` call; an unset
  site passes no model and the child inherits the caller's. The build translates the canonical
  model passages with ordered exact-text transforms (it exits 2 when a source text is absent, so
  a canonical edit cannot silently skip one) and the host glossary gains the model rule; the
  canonical Claude Code text, aliases, frontmatter and `--model` are unchanged. This revises the
  2026-10-01 "tiers stay dropped" for per-dispatch models only; generated agents still carry no
  `model:` and the seat stays out (excluded from the build, `seat.enabled` inert). `effort` and
  the stronger-model retry stay parked. Spec:
  `docs/superpowers/specs/2026-10-07-opencode-model-selection-design.md` (local).
- **2026-10-07 — `setup` derives `verify.surface` from the project's own exclusion settings.**
  The surface was hand-typed globs, so it could drift from the settings the project actually
  maintains: a host run's surface excluded two generated families while its own analyzer excludes
  covered five, and a generated package stayed in scope by the configured surface (recorded as a
  review finding). The Round 4 interview now scans the linter/analyzer's exclusion settings, the
  formatter's ignore settings where the ecosystem has one, and generated-code signals (gitignored
  generated outputs, generated-file headers, the host's conventions doc), proposes positives plus
  `!`-excludes, and confirms the list before writing; Revise re-derives and shows the diff, and
  the setup report names the sources. The same scan seeds `verify.testSurface` `!`-excludes for
  generated test code. The engine is untouched — the runtime contract stays `verify.surface`
  globs; reading the settings at gate time was rejected (per-ecosystem readers inside a
  deliberately language-agnostic engine, and it would not reach the checkpoint gate, which runs
  the host's own command unscoped). Locked in by `tests/test_gates_docs.py`.
- **2026-10-08 — Mermaid sketches land on OpenCode; the whiteboard stays staged behind them.**
  SDD v2's whiteboard was assessed again for OpenCode, where the client — not the plugin —
  supplies the browser: the third-party OpenChamber workspace renders Mermaid inline, including
  inside question prompts (its form card runs the same `renderMermaidSVG`/`renderMermaidASCII`
  pipeline as chat), and its browser panel can show a locally served page next to the chat, so
  the 2026-09-29 "No whiteboard" cost picture (2,600 clean-room lines, a CDN dependency, a
  launcher, remote mode) does not hold for this host. Stage 1 lands first: on the OpenCode build
  a question's flow, structure or chart sketch is written as a `mermaid` block — only the six
  types the client draws (`flowchart`, `stateDiagram-v2`, `sequenceDiagram`, `classDiagram`,
  `erDiagram`, `xychart-beta`) — while a screen-layout sketch stays plain ASCII and other
  clients show the block's source; the host glossary carries the rule on both the authoring and
  the placement side, and the canonical Claude Code briefs are unchanged. Stage 2 — a small
  stdlib server serving mockup screens into the OpenChamber browser panel with click-back —
  waits until real use shows the visual-question volume Stage 1 now measures. Rejected: porting
  the whiteboard outright (the 2026-09-29 reasons stand outside OpenChamber); report visuals
  first (no interaction there).
- **2026-10-08 — The OpenCode bridge scopes the event stream to its own location.** OpenCode's
  stream is server-wide (`ctx.location` is "not the location of every session it can access or
  event it receives"), so a location with an active run baselined and stop-gated sessions in
  other checkouts: the wallet's AW-2981 run re-prompted an unrelated session in the artel
  checkout with its stop-gate reason, wrote that session's baseline into its own
  `.artel/run/.hooks/`, and spent the shared per-ticket block counter — the run's own budget —
  on the foreign stops (all observed live). The bridge now caches each session's own
  `location.directory` (`session.created` carries it; execution events carry none, so an
  unknown session is read once via `ctx.session.get` and a failed lookup is not cached) and
  runs `session_baseline.py` / `stop_gate.py` / `verify_stop_gate.py` only for this checkout's
  sessions; `session.moved` refreshes the cache and `session.deleted` clears it. Rejected: the
  event's top-level `location` (execution events have none); a session-id set built from local
  tool calls (misses sessions created before the instance loaded). Locked in by
  `tests/test_opencode_bridge.py` (`TestLocationScoping`).
- **2026-10-08 — `deep-review` drops the forecast; the whole-branch review stays.** The forecast
  (`review-forecaster`, `docs/review-forecast.md`, the `review.forecast.*` keys, the
  `reviewForecaster` model site) cost a second agent dispatch and a kartoteka lookup budget per
  run, and its pass-percentage tables were rarely acted on — user call after living with it.
  `deep-review` is now one `reviewer` dispatch in standalone mode, which writes the ticket's
  `deep-review.md` directly: the report plus a `## Proposed fixes` section whose
  `### Tasks (Critical)` / `### Tasks (Warning)` blocks feed the unchanged `## Code Review
  Fixes` hand-off (append, queue rows, one implementer per task, re-verify). The `reviewer`
  agent's standalone contract gains that output shape; `reviewer.deepReview` still sets the
  dispatch, and the `--local` flag keeps its queue meaning. The comparison with AdGuard's
  `code-review` (2026-10-02) keeps its forecast rows as history, with a status note.
- **2026-10-08 — PR titles are always English.** `pr-create` composed the title from the raw
  tracker summary, so a Russian Jira summary produced a Russian PR title — and `language.pr`
  was documented as governing the title, but no component applied it: the one title
  instruction, in `pr-description`, had no output channel (the title is deliberately not part
  of `pr-description.md`, and `pr-create` reads only the header-stripped body). Titles are now
  composed by `pr-create` alone, as `<TICKET_ID>: <tracker summary translated to English>`
  (falling back to the branch name), whatever `language.pr` says; `language.pr` keeps the PR
  body, tracker comments and drafted issues. A title carries the ticket key and stays
  searchable across the team, like a branch name.
- **2026-10-13 — Every completed cycle leaves a commit, and a push still follows a build gate.**
  A phase's work was unprotected for its whole duration: nothing was committed until the phase-end
  checkpoint, so an accidental edit or a clobbering fix round could destroy reviewed, verified work
  with nothing to recover from — and `agents/artel-implementer.md` never said it did not commit, leaving
  the rule only in prose around it. The tail gains `## Task commits`: one commit per completed
  implementer cycle (an iteration task, or a fix task from a review/runtime/verify round — one per
  dispatch), orchestrator-owned
  and pre-authorized at the pause exactly as the checkpoints are, staged by the checkpoint
  procedure's rule 4, never pushed on its own, and skipped when nothing is staged so a resume
  cannot duplicate it; gate 5 checks the boundary before the next dispatch, and every halt commits
  the in-flight cycle as `wip: <TICKET_ID> - <task> (run stopped: <reason>)`. The push side is
  unchanged in substance and now stated as a rule: a push happens only after a checkpoint gate that
  is green or `skipped`, the arm-time planning checkpoint is the named exception (docs only, no
  code), and a completed task's commits may sit locally until its phase's build gate passes.
  Rejected: the implementer committing itself (it would break the invariant four files state, put an
  unpoliced `git add` inside an agent, and empty `review_package.py`'s working-tree snapshot,
  forcing the per-task review onto `BASE..HEAD`); committing at the implementer's return, for the
  same snapshot reason; per-task pushes; and a hook — `PostToolUse` fires per edit and `Stop` only
  at session end, so neither can see a task completing (parked in Open follow-ups). Spec:
  `docs/superpowers/specs/2026-10-13-task-commits-design.md` (local).
- **2026-10-13 — PR descriptions get their own OpenCode model site.** The `tech-writer` dispatch
  that writes `<specs.dir>/<TICKET_ID>/pr-description.md` was the build's covered flow that still
  passed no model, so it inherited the caller's — often the most expensive one — while the
  implementer and reviewer dispatches resolved their sites. `models.opencode.pr-description`
  closes that: a fixed site in `scripts/models.py`, a canonical model passage in
  `skills/artel-pr-description/SKILL.md` with its build transform, a config.md row and
  filled-example entry, and the setup interview's Round 6 list. Claude Code is unchanged — the
  dispatch stays on `tech-writer`'s frontmatter `opus`. A dedicated site rather than wiring the
  generic `agents.tech-writer` key, because `docs-update` dispatches the same agent and the two
  flows should be tunable apart; the generic key stays the escape hatch, unwired. Locked in by
  `tests/test_models.py`, `tests/test_models_config_docs.py` and
  `tests/test_build_opencode.py` (`TestModelTransforms`).
- **2026-10-14 — The deep review pins its target and validates the reviewer's artifacts.** The
  skill trusted the reviewer's completion line: a partial or stale report read as
  `Nothing to apply`, and a requested branch that was not checked out was silently reviewed as
  HEAD. Now `scripts/deep_review.py prepare` runs before the quality gate and pins the
  checked-out branch, HEAD, the base tip and their merge base as SHAs in a manifest — a
  non-current `--branch` is refused with a worktree instruction — and `check` validates the
  reviewer's machine report (schema 1: identities, `DR-NNN` findings with
  `kind`/`scope`/`priority` and anchors against the pinned `merge_base..head` diff, verification
  records, completeness/gaps), the report's header, metadata, finding headings and
  `## Proposed fixes` blocks, and the completion line's counts against the same pin before any
  fix is offered. A partial review stops the hand-off with its gaps; a missing artifact and an
  invalid one share one retry budget (`ARTIFACT_RETRY_USED`, at most two reviewer attempts),
  never an inline correction; checkout drift stops before any retry; an empty or
  whitespace-only report is unprocessable input (exit `2`, `empty_input`) and can never enter
  the retry, while a nonempty report missing its header stays correctable (exit `1`); accepted
  audits never count or become tasks; the reviewer gains a bounded documentation pass that
  anchors on the causing code. The contract is single-homed in `docs/deep-review.md`. Rejected:
  trusting the reviewer's own anchor run (`scripts/validate_findings.py` stays the reviewer's
  pre-flight), letting the orchestrator read and judge the report, and a second reviewer seat.
- **2026-10-14 — Collaborative PR review is an interactive orchestrator plus a read-only worker.**
  Reviewing a whole pull request in one pass is neither comprehensible nor resumable, and a
  generic delegation of the workflow failed the state protocol in fresh-context baselines: raw
  API order instead of contract-before-implementation, prose docs and assets left in the review
  list, no durable checklist, saved analysis reports read as approval, and files checked off
  with no user `1` at all. `collaborative-review` binds every presentation to one recorded PR
  snapshot — paginated inventory, compare-API merge base, full contents at both revisions, the
  head repository for forks — and keeps the Markdown checklist under
  `.artel/run/collaborative-review/` as the sole approval ledger: only the exact reply `1`
  advances the first unchecked file, comments stay on it, and a changed head blocks until an
  explicit rebuild archives history and reopens the list unchecked. Code analysis is a
  dedicated `collaborative-reviewer` agent (`prepare` orders the complete partition, `file`
  assesses the current file, `followup` answers a question) rather than an extension of
  `reviewer`, which keeps its ticket/task/standalone/plan modes and its write-back untouched.
  The worker runs on its frontmatter `opus`; OpenCode resolves `agents.collaborative-reviewer`
  through the existing generic site, so no new fixed model vocabulary or config key is added.
  Rejected: a skill-only inline review (no isolation from the conversation), and reusing
  `reviewer` (its write-back and gate behavior would leak into an interactive flow). Spec:
  `docs/superpowers/specs/2026-10-14-collaborative-review-design.md` (local). Locked in by
  `tests/test_collaborative_review.py` (snapshot/checklist helpers) and
  `tests/test_build_opencode.py` (`TestCollaborativeReviewBuild`).
  *(Superseded 2026-10-14: the numeric confirmation was replaced by the word `reviewed` before
  release — see the entry below.)*
- **2026-10-14 — The collaborative review advances on the word `reviewed`, not a numeric reply.**
  The user approved replacing the numeric confirmation before the feature shipped: a lone `1` is
  easy to type by accident and says nothing about what the person is confirming, while the
  standalone word `reviewed` states the acknowledgment it records. A reply advances only when
  `response.strip().casefold()` equals `reviewed` — `reviewed`, `Reviewed`, `REVIEWED` and
  surrounding whitespace all count; the old `1`, `approved`, `OK`, `reviewed looks good`,
  `reviewed, but…` and `reviewed.` stay on the current file. The canonical prompt is
  `Reply reviewed to mark this file reviewed and continue; anything else stays on this file.`,
  and the keyword stays fixed — no aliases, no configuration. A confirmation still checks only
  the current first unchecked row, after an atomic successful save against the matching PR
  snapshot; it acknowledges the review, not resolved findings, and never approves the PR on
  GitHub. CLI grammar, row IDs, ledger schema, snapshot identity and existing approved rows are
  unchanged. Spec amendment: the local design spec's approved-amendment section (2026-10-14).
  Locked in by `tests/test_collaborative_review.py`.
- **2026-10-14 — Collaborative-review completeness, snapshot acquisition and finding recording
  are helper-enforced.** The final whole-branch review found five integration gaps the passing
  suites did not cover: a shortened ledger could report completion against a fresh snapshot; a
  rename fetched its base side at the new path; the worker had no way to obtain needed unchanged
  dependency context; raw paths were inserted into contents endpoints (so `#`, `?`, `%`, spaces
  and Unicode could corrupt the request); and a newly presented report's findings were never
  written into the ledger. One fix wave repairs them without changing the schema or the exact
  `reviewed` gate: `status`/`advance` enforce the rendered `Ordered files` count against the
  parsed approval rows (a legitimate zero-row ledger stays valid); the capture reads a rename's
  base side at `previous_path` and builds each contents endpoint through a stdlib helper that
  percent-encodes every path segment and returns one shell word at a pinned ref; the worker may
  return a bounded supporting-context request (≤ 8 literal paths per request, `base`/`head`/
  `both` sides, reasons, ≤ 2 rounds per seat) that the orchestrator validates and acquires at
  the recorded merge-base/head SHAs from the base/head repositories into `context/base|head/` —
  never from the checkout, never as review rows; and every new, updated or reused report is
  recorded atomically as a clickable Markdown link with its assessment and unresolved findings
  before presentation — its target checked against the ledger's directory and canonicalized to
  the ledger-relative path, so the hyperlink always reaches the report beside the ledger —
  idempotently and without touching `## Files`. Rejected: a
  glob/path-character blacklist for context requests (literal `?`/`[`/`*` names are valid and
  the endpoint is encoded, not expanded), a competing approval ledger, new CLI verbs for the
  helpers, and resolving anything from the host checkout. Locked in by
  `tests/test_collaborative_review.py`.
- **2026-10-15 — The OpenCode parallel worker contract is frozen against 2.0.29.** The
  native capability gate passed on the installed OpenCode 2.0.29 service and the existing
  bridge: explicit location, model and agent on session create; two workers in separate
  detached worktrees overlapping with observable start and completion; interrupt; durable
  status and messages after a deliberately missed event; session permission rules with an
  ask/reply round trip; agent switch, session move and child inheritance; and the existing
  hooks and guards running in each worker's root. [opencode-parallel.md](opencode-parallel.md)
  freezes the assignment/result `schema: 1`, the task states, integration ownership, the
  `Concurrency:` metadata and the capability boundary. The historical 2c assumptions are
  replaced: per-task worktrees replace shared-tree workers, and per-cycle commits replace
  wave-level commits. Capability coverage is exactly 2.0.29 — not every 2.x version — so an
  OpenCode upgrade re-runs the gate. Rejected: reading V2-wide coverage from one version's
  proof; treating a native session success or a worker result as task publication. Evidence:
  the scratch proof and its event captures under `.artel/run/repro/opencode-parallel-proof/`
  (not committed).
- **2026-10-16 — The parallel coordinator is one explicit CLI and one generated OpenCode
  loop.** `scripts/parallel.py` dispatches every coordinator operation to the reviewed helpers
  with an explicit argparse command and one JSON request; there is no evaluated function name,
  no second scheduler in TypeScript or prose, and no direct manifest/WAL edit in the generated
  instructions. Mutations resolve the run's canonical path from the explicit coordinator
  checkout, read the manifest fresh, require the repository-common lock to match the exact run
  and `expected_revision` to match the disk, and persist through `parallel_state.write_manifest`
  — so a stale caller copy or a foreign revision fails before any Git/setup effect. `publication
  record` persists the returned publication into the transaction's reserved `publication` field
  first, through the reviewed owned writer, then writes the promoted manifest revision-checked;
  a lost manifest write recovers by a fresh `promote`. The OpenCode build adds the opt-in gate
  through one transform on the canonical tail (which stays serial) plus the generated
  `skills/artel-feature-development/parallel.md`; `parallel.seats` is worker concurrency and is
  not `seat.enabled`. Disclosed interface boundaries, for the controller/reviewer: the CLI
  reuses the reviewed private readiness and lock readers (no public wrapper exists and Task 10
  must not fork or modify Task 8's reviewed module), and uses `recover_cycle` as the
  ownership- and drain-checked writer for the transaction record. Evidence:
  `tests/test_parallel_cli.py`, `tests/test_build_opencode.py`.
- **2026-10-16 — Parallel lock release and the run-wide budget are mechanically checked.**
  Task 10 fix round 1 (review `task-10-review.md`, Important 1–3). `owner release` no longer
  trusts the caller's `completed`/`quiescent` bytes: the CLI reads the exact run's manifest
  (every task durably published, no latched reconciliation stop, no unfinished owned claim) and
  the matching ticket-top-level `run-state.json` (`completed: true`) before the token proof
  removes the lock, and refuses `premature_release`/`missing_manifest`/`corrupt_manifest`/
  `manifest_mismatch`/`missing_run_state`/`corrupt_run_state`/`run_state_mismatch` with every
  byte and the lock preserved. `publication record` runs the repository-common lock match
  unconditionally before its reducer on every path — including the pure promote whose
  publication is unchanged — so the documented owner-before-reducer guarantee holds where
  `recover_cycle` is skipped. The run-wide correction budget gets its durable home: a small
  stdlib `scripts/parallel_budget.py` behind the CLI's `budget inspect|reserve` reserves each
  fix round from the EXISTING `counters.correction_rounds` in the coordinator's
  `run-state.json` (no second ledger, no manifest key, no worker payload field), with a stable
  `<kind>:<scope>:a<attempt>:r<ordinal>` identity, atomic temp-sibling writes under an
  exclusive transient `<run-state>.lock` (`fcntl.flock`, never taken over), an idempotent
  replay for the same identity, a per-scope cap and the shared `MAX_TOTAL_CORRECTION_ROUNDS = 8`
  refused before any write, and no reset/decrement/recredit verb. The canonical scopes are the
  workflow defaults — `MAX_TASK_REVIEW_ROUNDS = 1` per worker task review, `MAX_REVIEW_ROUNDS =
  3` per ticket/phase `review.md`, `MAX_RUNTIME_RETRIES = 1`, `MAX_CHECKPOINT_VERIFY_ROUNDS =
  2` — never a fabricated global 3 over iteration tasks. Rejected: caller-asserted completion,
  a separate budget ledger or manifest field, an optimistic fallback when the run state is
  missing, and resetting the counter for another run id. Evidence:
  `tests/test_parallel_budget.py`, `tests/test_parallel_cli.py`.
- **2026-10-16 — Host-decorated session metadata is tolerated; the bridge is constructible
  per instance.** Task 11 native-proof fix. The reviewed adapter's session verification
  required the native session's `metadata` to equal the launch identity exactly; the
  OpenChamber-managed 2.0.29 service adds its own `metadata.openchamber` namespace to
  sessions that do work, so `workerStatus` and the interrupt interpretation refused
  `wrong_session` on every real host while the launch path passed only by racing the
  decoration. The check now requires every launch-identity key (`schema`, `ticket`, `phase`,
  `task`, `run_id`, `attempt`, `claim`) to be PRESENT and exactly typed and equal — a missing
  key, a null where an integer belongs, a non-null where the identity is null, and a boolean
  or float for an integer all refuse — while additional host namespaces are tolerated; the
  session id, parent, root, agent, model/variant and permission checks stay strict, and no
  assignment/result schema, worker payload or caller path changed. In the same round the
  bridge gained the smallest per-instance seam, `createArtelPlugin({root})`: one instance
  bound to an explicit install root for every hook spawn and for `registerParallel(ctx,
  {root})`, the default export being the default instance with the unchanged `ARTEL_ROOT`
  environment fallback. Rejected: a mutable module/global root setter, a temporary
  `process.env.ARTEL_ROOT` mutation (the prior scratch proof did the latter; the Task 11
  report corrects that claim — the restore was never observed, so it is not reused), and
  special-casing OpenChamber in the policy half. Evidence: `tests/test_parallel_adapter.py`
  (host-namespace acceptance and the strict negatives), `tests/test_opencode_bridge.py`
  (the factory seam) and the fresh native two-root proof.
- **2026-10-16 — The parallel worker cycle is validated on a real host fixture, and the
  measured limits are stated, not claimed.** A disposable scratch host ran the whole
  boundary — native worker changes in per-task worktrees, the scoped task gate, a real
  task review (glm-5.3 for the full-route tasks), the coordinator-owned transport/apply and
  one cycle commit per task, then the restartable completion publication — at `seats: 2`
  with a pause after 1.1 was published and 1.2 parked `prepared`, resumed by a **new
  process** with a **new coordinator session** that rediscovered the run from disk, and a
  `seats: 1` sample of the same tasks. Exactly one cycle commit per task landed (three in
  each run), `integration recover` recognized each landed commit without re-committing, and
  the lock was released only after `completed`/quiescent. Raw times and the full evidence
  live in [opencode-parallel.md](opencode-parallel.md) §14; the seats-2-vs-1 difference
  (291.8 s vs 297.5 s on one sample) is explicitly **not** a speedup claim — model turn
  latency dominates and the fixture is synthetic. The fixture also surfaced that a worker
  root on a bridge-active host carries the bridge's own hook state, so `cleanup_worker`
  refuses `dirty_worktree` and preserves the root: documented as the conservative behavior
  it is (§13.7), not patched, because widening the accounted set is a safety change outside
  this task. Rejected: reading a production benchmark or a linear speedup from one
  synthetic fixture; claiming the remote store/queue adapters, the CI matrix or the default
  global install path from this run; and claiming the generated inline coordinator was
  exercised — the fixture is script-assisted CLI coordination with native adapter and
  review sessions. Docs updated with the shipped behavior, the serial default and the
  honest limits: [opencode-parallel.md](opencode-parallel.md) §12/§14,
  [config.md](config.md), [porting-plan.md](porting-plan.md) (sub-project 2c), this log and
  `CHANGELOG.md` (Unreleased).
- **2026-10-15 — OpenCode-native: the canonical tree is the OpenCode artifact.** The repo was
  built the other way round: `skills/`, `agents/` and `docs/` were written in what the
  generator called artel's Claude Code dialect, and `scripts/build_opencode.py` derived the
  OpenCode install from them — a prepended host glossary plus a table of 18 exact-text
  `TRANSFORMS`, with `missing_transforms()` failing the build when a transform's source text
  went stale in the canonical tree. The table was a drift engine: the generator had to police
  its own coupling to prose, and an entry that silently stopped matching was a skill that
  silently shipped the wrong dialect. `docs/` was worse than untidy — the installer copied it
  untransformed, so an agent reading `docs/spec-storage.md` on OpenCode found
  `${CLAUDE_PLUGIN_ROOT}`, an unset variable. With Claude Code dropped as a target (user's
  call, 2026-10-15) the fix is not a better generator but no translation at all: the canonical
  tree **is** the OpenCode artifact. The `artel-` prefix moved into the source
  (`skills/artel-<name>/SKILL.md`, `agents/artel-<name>.md`) because OpenCode discovers skills,
  agents and commands from flat config directories with no plugin namespace — a hard host
  requirement — and carrying it in the source deletes the name mapping, the
  `name`-vs-directory divergence, the `generated` companion map and `missing_transforms()`'
  whole failure class; the cost was a repo-wide rename of 42 skill directories and 15 agent
  files, which the dialect flip touched anyway. What the generator retains is mechanical and
  semantic-free: the install-time **bake** (`${ARTEL_ROOT}` → the install root, in place in the
  installed copy's `skills/`, `agents/` and `docs/` Markdown — never Python, whose docstring
  token is a source-level pointer to a contract file) and the **command wrappers**
  (`commands/<name>.md` from each skill's `description` and `argument-hint`, so the TUI shows
  the arguments before invocation). The transform table was deleted rather than inverted:
  inverting it would keep the generator a semantics engine and preserve the drift class — the
  canonical text in one dialect and the artifact in another — and with no Claude Code output
  left to produce, the source column would guard nothing. One rule the flip needed: the doc
  that describes the token writes it without braces (`$ARTEL_ROOT`), because the bake matches
  the braced form only and would otherwise rewrite its own explanation; a build test asserts
  the sentence survives.
- **2026-10-15 — The hook payload is artel's internal ABI.** The hooks read a
  Claude-Code-shaped stdin payload (`session_id`, `cwd`, `tool_name`, `tool_input.file_path` /
  `command`) and emit Claude-shaped output (`hookSpecificOutput`, `permissionDecision`,
  `additionalContext`, `systemMessage`), which the bridge (`opencode/plugin/artel.ts`)
  synthesises. The wire shape survives the flip deliberately: it is a contract between the
  bridge and the Python hooks with **no external consumer**, and a payload redesign touches the
  whole hook layer — nine hooks today — the bridge and dozens of tests for zero behaviour
  change: risk without behaviour, which this migration refused everywhere else. What the flip
  did change is every identifier that named Claude Code: `claudePayload`/`claudeToolName`
  became `hookPayload`/`hookToolName`, the docstrings that named Claude Code events were
  corrected, and `hooks/README.md` documents the payload as artel's internal hook ABI.
  `vcs_guard.py`'s tolerance of legacy `mcp__`-prefixed tool names stays for the same reason,
  restated as "legacy names, tolerated" — a guard must classify names it did not produce —
  rather than as a Claude Code convention. What would have to be true to redesign it: OpenCode would have to
  document a stable plugin-side payload contract that makes synthesising one redundant, or a
  second host would have to return — and the redesign would have to buy a behaviour change or
  retire a whole failure class, not tidy a name. Until then the shape stays visible in one
  documented place rather than looking like an oversight.
- **2026-10-15 — Ticket worktrees live in `.opencode/worktrees/`.** The worktree location moved
  with the flip: `scripts/worktree.py` puts a ticket's worktree at `.opencode/worktrees/<name>`,
  the default `.worktreeinclude` patterns copy the host's `.opencode/`, `opencode.json` and
  `opencode.jsonc` into it, and `/.opencode/worktrees/` joins `.git/info/exclude` — the same
  convention as the `.claude/worktrees/` it replaces, under the host's own config tree.
  Rejected: `.artel/worktrees/`, which the AGENTS.md rule for artel's own state
  ("host-writable state lives under `.artel/`") would suggest — but a worktree is a git-level
  checkout of the ticket's branch, not artel run state, and it sits under `.opencode/` precisely
  because the host's config paths must not move with it ([worktrees.md](worktrees.md) §1).
  Rejected: OpenCode 2's native worktree API (sandbox worktrees under
  `~/.local/share/opencode/worktree/<project-hash>/<name>`, with create/list/remove/reset) —
  `worktree.py` does more than create one: it stashes and re-applies uncommitted work, copies
  `.worktreeinclude` files, moves run state and the context store, keeps the
  `.artel/worktree.json` manifest, and hands the branch back. Adopting the API means
  reimplementing that on a moving interface for no user-visible gain; revisit if the API grows
  the missing pieces.
- **2026-10-16 — A `planner` family gives the analytical work one model with per-kind
  exceptions.** `models.opencode` gains `planner.default` plus four kinds — `plan`, `tasklist`,
  `research`, `analysis` — and the eight analytical agents resolve by their kind instead of the
  generic `agents.<name>` site, whose reserved set grows to match. The kind → agent grouping
  follows the pipeline's own hand-offs rather than the agent roster: `task-planner` and
  `tasklist-writer` share `tasklist` because one dispatches the other, and `analyst` and
  `vision-writer` share `analysis` because the vision is written from the PRD. Rejected: a bare
  `"planner": "provider/model"` as the family-wide value — a key cannot be both a string and an
  object, so the shared fallback needs a name of its own. Rejected: applying the kind fallback
  in the calling skill, as `implementer.stepUp` and `reviewer.reReview` do — that restates the
  rule at eight dispatch sites and costs two resolves per dispatch, where the resolver answers
  in one call. Rejected: keeping `agents.<name>` as a more specific layer above the kind — two
  keys for one dispatch invites the silent "I set it and nothing happened" failure, and every
  other dispatch has exactly one site. The family is the only in-block fallback; the older two
  stay caller-side, since moving them is a separate decision. Locked in by
  `tests/test_models.py` (`TestPlannerFamily`, `TestPlanningAgentNames`),
  `tests/test_models_config_docs.py` and `tests/test_model_selection_docs.py`.
- **2026-10-16 — Integrate parallel execution into the OpenCode-native tree.** Keep the
  OpenCode-only migration's canonical `artel-` names, `${ARTEL_ROOT}`, internal hook ABI,
  `.opencode/worktrees`, route-only selector payloads and shared model resolution. The
  parallel opt-in gate now lives in the canonical tail and is baked like every other skill;
  the historical transform described above is not restored. Preserve the per-instance
  bridge factory and strict worker/coordinator identity, integration and publication
  barriers. Pre-merge tests and native evidence remain historical; the merged tree requires
  fresh verification. No release, global install or speedup claim follows from this merge.
- **2026-10-19 — Test on the latest Python only.** CI runs the suite on one interpreter, the
  latest stable release, currently 3.14 ([.github/workflows/tests.yml](../.github/workflows/tests.yml)).
  The 3.11/3.13 matrix entries are retired, and the parallel release's "3.11/3.13 suites
  unproven" limit is closed as a requirement rather than satisfied: the decision is that the
  already verified versions are enough and future testing follows the newest interpreter.
  Python 3.9 stays the code-compatibility floor the hooks are written to
  (`hooks/sensitive_guard.py`); it was green at 2,981 tests on the final parallel tree
  alongside 3.14, and is not re-run per change. If the floor ever needs enforcement again,
  add a one-off 3.9 run rather than restoring the matrix. Bump the CI pin when a newer
  release is adopted.
- **2026-10-19 — The parallel capability gate moved to OpenCode 2.0.32.** The installed
  service upgraded from the proven 2.0.29, and the gate refused parallel mode by design
  (`unsupported_version`). Rather than downgrade the service, the native gate was re-run on
  2.0.32: capability report `ok` with the full client surface, two concurrent pinned workers
  with validated results, an explicit interrupt reported as interrupted, durable status
  recovery across a fresh server, and the worker-role denial of `artel_parallel_startWorker`
  and `subagent`. `PROVEN_VERSION` now pins 2.0.32; the original 2.0.29 proof remains
  history. Not waived: the expensive-setup/codegen host, live remote store/queue adapters,
  the default global install and a full model-driven coordinator run.
- **2026-10-19 — The generated parallel coordinator loop was driven by a model.** A
  `tokenguard/deepseek-flash` coordinator followed
  `skills/artel-feature-development/parallel.md` end to end in a scratch host with
  `parallel.seats: 2`, a file-backed two-task iteration and no queue, through a standalone
  private server and the current source. It completed both tasks in pinned workers, committed
  two normal hooked cycles (code plus tasklist tick and notes), published durably, committed a
  whole-branch `review.md` (Approved), and released a completed run; it corrected one
  request-shape refusal itself. Fixture limits, not procedure gaps: the host had no
  `models.opencode`, so the workers were pinned to the concrete installed model rather than
  resolved from config, and the coordinator created the feature branch and set the repo-local
  `init.defaultBranch`. Not waived: the default global install, live remote store/queue
  adapters and the expensive-setup/codegen host.
- **2026-10-19 — The real-host validation task was removed from the parallel plan.** Task 12
  of the approved implementation plan ("Real-host validation and opt-in release preparation")
  is deleted by decision: the real OpenCode ticket at `seats: 2`, the pause/resume case, the
  expensive-setup/codegen host and the serial-versus-two-worker measurements will not be
  performed. The evidence already recorded is what the feature ships with — the 2026-10-16
  fixture (three tasks, both seat counts, a pause/resume across a coordinator restart, one
  cycle commit per task, durable publication) and the 2026-10-19 model-driven coordinator run.
  Consequence: the expensive-setup/codegen host stays **NOT PROVEN** as an accepted limit
  rather than pending work, and so do the live remote store/queue adapters and the default
  global install, which Task 12 did not close either. Parallel mode stays opt-in
  (`parallel.seats` absent or `1`), so no default-on claim rests on the missing measurement,
  and the docs keep stating these as limits. The plan's close-out — the full suite on the
  final source and the whole-branch review — moved into Task 11.
- **2026-10-20 — `deep-review` adopts AdGuard `code-review` v0.2.0's dangerous-change flag and
  finding-discipline rules.** Two changes from the plugin's 0.2.0 release (`plugins/code-review`,
  2026-10-14), chosen after re-reading it against
  [comparisons/adguard-code-review-vs-deep-review.md](comparisons/adguard-code-review-vs-deep-review.md).
  **The flag is computed, not judged:** `deep_review.py prepare` matches every path in
  `merge_base..head` against the effective sensitive-paths policy (the host
  `.artel/sensitive-paths.json`, else the shipped `hooks/sensitive-paths.json`), records
  `is_dangerous`/`classes`/`paths`/`summary` in the target manifest, and `check` requires the
  report's fifth metadata line to carry that summary verbatim. No new config key: the policy is
  already the single home of what counts as sensitive. A dangerous change is still reviewed and
  its fixes still applied; the skill says a human must approve before merge, and never ends a
  clean dangerous review with a bare `Nothing to apply.` **`convention_ref`:** a machine finding
  may name the host rule file or canonical example it cites, and `check` requires that file to
  exist at the pinned head — AdGuard's "if you cannot point at existing code, it is not a
  convention finding", made mechanical. **CI evidence:** when the resolved PR's head equals the
  pinned head, its check statuses ride the existing `verification` records as provided evidence.
  **Prose rules adopted:** working-is-not-clean, prohibited output, the three-ways/canonical
  question, the docs-vs-code inconsistency, linter-owned exclusion, absence-of-convention, and a
  documentation contradiction that falsifies a declared operator-facing contract as Critical.
  **Not adopted:** the parallel `code-review` + `docs-review` subagent split (it would make
  `deep-review` a synthesizer and break the one-agent/one-artifact/checker-as-judge rule; the
  documentation pass stays inside the reviewer), the 22 language packs (corporate authority),
  orchestrator-side anchor correction (we re-dispatch; provenance wins), pre-existing findings as
  tasks (scope creep), and a verdict line (the validated counts already carry it).
- **2026-10-20 — The orchestrator seat is retired, not parked.** The open follow-up that asked
  for `seat.enabled`'s default to flip to `true` was stale: the seat was Claude Code only
  (0.28.0, decision log 2026-10-02) and went with the Claude Code surface in `ab99d8d`
  (2026-10-15) — `agents/artel-seat.md`, its dispatch and `seat.enabled` no longer exist, and
  the tail runs inline on OpenCode. `parallel.seats` is not the seat's successor: that key is
  worker concurrency inside one inline coordinator, not a nested orchestrator. A nested tail
  would be a new design, not a resumed default flip.
- **2026-10-20 — Releases are tags; GitHub releases stay unpublished.** The standing follow-up
  asked for this to be a decision rather than an omission. It is one: `bump-version` stops at
  the tag by its own contract, the CHANGELOG section for a version is its release record, and
  distribution is install-from-checkout or the plugin cache rather than a release artifact —
  53 tags through `v0.39.0` have shipped this way. Publishing a GitHub release stays a
  deliberate manual step, not a release step; if distribution ever moves to a release
  artifact, publish them from the existing tags in one pass.
- **2026-10-20 — The first-session baseline race is closed at the context hook.** On a freshly
  started server `session.created` can fire before the bridge's event subscription is live, so
  the first session got no findings baseline and `verify_stop_gate.py`'s first-sight branch
  recorded that session's own findings as pre-existing — the gate failed open for the whole
  session. The bridge now captures the same idempotent `session_baseline.py` from the session's
  first `context` hook call (once per session, known child sessions skipped, cleared on
  `session.deleted`), because that hook always precedes the model's first tool call; the event
  path stays as the primary capture. Proved end to end through the real TypeScript bridge in
  `tests/test_opencode_bridge.py`: a harness run that delivers no `session.created` still finds
  `baseline-<session>.json`, and the event path still baselines and routes.
- **2026-10-20 — A non-image Read starts no hook process.** `spec_store_guard.py` sees every
  Read and returns immediately unless the name ends in an image extension, but the process
  spawn cost about 30 ms on every Read — the largest fixed per-tool cost in a session. The
  OpenCode bridge now makes the same extension test in TypeScript before `runHook`, so only an
  image Read spawns the guard. The Python `IMAGE_TYPES` stays the authority: the bridge's
  `IMAGE_EXTENSIONS` must cover it, and a test compares the two, because an extension missing
  from the bridge would silently drop the `image fetch` hint. Proved with a PATH shim in front
  of `python3`: a non-image Read spawns nothing, an image Read still runs the guard. The
  Claude Code `Read` matcher the old follow-up named no longer exists.
- **2026-10-20 — Runtime skill/agent/command registration is real in 2.0.32, and not adopted.**
  The 2026-10-01 follow-up is closed by evaluation. `ctx.skill.transform` has `add`,
  `ctx.command.transform` is add-only, and `ctx.agent.transform` upserts through `update`; the
  built-ins register their skills, commands and the `plan` agent that way, and the live 2.0.32
  API lists them with no files on disk. It would retire the 42 flat skill registrations, 14
  agents, 42 command wrappers and (after one migration release) the 101-entry install
  manifest — but not the `${ARTEL_ROOT}` bake, which reaches 17 files (5 skill companions + 12
  docs, 111 references) that a transform never registers. The remaining trade is a
  deterministic build-time Python generator against runtime TypeScript registration whose
  failure mode is a disabled plugin — hooks included — so the generator stays. Evidence,
  counts and the conditions that would reopen it:
  [comparisons/opencode-runtime-registration-vs-generated-snapshot.md](comparisons/opencode-runtime-registration-vs-generated-snapshot.md).
- **2026-10-20 — Hook input parsing has one primitive and no allowlist.** `hook_common.read_input()`
  parses stdin and does nothing else; `read_hook_input()` is `read_input()` plus the worktree
  move. `spec_store_guard.py` was the one hook that parsed inline, because a non-image Read must
  answer before `enter_session_root()`'s up-to-three git calls — it now parses with
  `read_input()` and moves on the surviving path. `tests/test_hook_common.py`'s
  `ENTERS_ROOT_DIRECTLY` exception is gone: the rule is now general — a hook's first
  `hook_common` call is `read_input` or `read_hook_input`, and when it is `read_input` the
  worktree move must be the very next one, so nothing reads config or run state before it.
- **2026-10-20 — App automation moves to the host project; artel retires its automation layer.**
  The four automation skills (`run-app`, `drive-app`, `add-automation`, `remove-automation`), the
  `runtime.*` config block, the `RUNTIME_OK` and `AUTOMATION_REMOVED` gates, the runtime evidence
  paths and the runtime correction-budget kind are removed. App automation is not a workflow
  concern that artel can own: its contract differs per host (commands, evidence location, verdict
  format, scaffold lifecycle), and the source project's replacement — `wallet-app-automation`
  with `/app-launch` / `/app-drive` / `/app-stop` and `tools/wallet_agent` — is committed in the
  host repo, with no transient scaffold and no spec-trail evidence. Each host project now carries
  its own automation skill; artel skills point at it for on-demand app observation and gate
  nothing on it. `## Runtime Fixes` stays parsed as a legacy fix section, like
  `## Final Verification`, so older tasklists still load.
- **2026-10-21 — The missed-event probe test is removed, not re-pointed.** The adapter suite
  carried `TestProbeGapPredicate` — four tests over the scratch probe's identity-based replay
  predicate (`classify_replay`, `max_disconnected_seq`) — skipped unless
  `.artel/run/repro/opencode-parallel-proof/bin/probe_gap.py` existed. §14 of
  [opencode-parallel.md](opencode-parallel.md) makes that bundle host-owned scratch that is
  not committed, so in a clean checkout the class could not run: four permanently skipped
  tests that read as coverage of the missed-event boundary. The bundle is not recoverable from
  this repository — it was gitignored, and the worktree that held it is gone — so the class is
  removed rather than re-pointed at a copy, which would test a fixture instead of the probe.
  What the product owes is unchanged and still tested: `workerStatus` refuses a native idle or
  `succeeded` without a valid, identity-matching `result.json`, an interruption wins over a
  contradictory success, and `tests/test_parallel_adapter.py`'s status tests cover those
  refusals. The platform proof stays recorded as evidence in §14, not as a test.
- **2026-10-21 — One ticket, one run: the ticket lock reaches the serial path.** The lock
  (`scripts/parallel_state.py`, `<git-common-dir>/artel/parallel/<TICKET>.json`) existed only
  for parallel runs, so two sessions could arm the same ticket and commit the same tasks twice.
  A serial arm now takes it through `owner arm`, which mints the run's `run_id` on a fresh arm
  and adopts the one a resume passes; `run-state.json` carries `run_id` and
  `ownership: {mode, token, coordinator_id}`, and the completion gate releases it through the
  same `owner release`, whose proof for a serial run is the run state (`completed: true`, no
  pause) rather than a manifest. The file keeps its `artel/parallel/` path: renaming it would
  let a mid-flight parallel run hold a different file, and the lock belongs to the ticket, not
  to a mode. It is held from arm to completion — a pause, an abort and a crash retain it,
  exactly as on the parallel path — so a resumed run in a new session is the explicit
  `owner recover` handoff. Serial task and checkpoint commits then re-validate with
  `owner validate` before they stage, so a handed-off session stops at its next commit instead
  of writing over the new coordinator.
- **2026-10-21 — A phase-scoped claim is narrowed to its iteration.** kartoteka 0.28.0 shipped
  `parent_id` on `task_ready` and `order="created"` on `task_list` for artel's stated needs, and
  artel used neither. The serial phase-scoped claim now resolves its `I<N>: …` parent row from
  `task_list` and claims inside it, so the wrong-phase release stops being the normal path and
  becomes the fallback — for a daemon that predates the parameter, a failed read, or a missing
  parent row, all recorded as `kartoteka predates the ordered list (0.28.0); claiming unscoped
  for this run`. There is no version probe: the read itself is the probe, because it changes
  nothing. A ticket-wide run keeps the unscoped claim, where any iteration is its iteration.
  Deliberately not adopted yet: **fix-row claims**, which need the mirror to emit those rows
  `ready` — safe only where the daemon narrows, so a row's creation status would become
  capability-dependent — and the **parallel coordinator's claim**, whose row shape carries no
  parent. Both stay in Open follow-ups.
- **2026-10-21 — The worktree pair is complete: lock and listing.** The two extensions parked
  by the 2026-09-17 worktree design both landed. The ticket lock (`worktrees.md` §9) went first,
  in 0.41.0 with the serial path and per-commit fencing; the listing followed in 0.43.0 as
  `/artel-worktrees` over `scripts/worktree.py list` — read-only, every worktree with its
  ticket, branch, path and uncommitted-path count. It lists a worktree made by hand with no
  ticket rather than hiding it, and reports a registration whose directory is gone as `missing`
  without probing it; pruning stays the person's call. The router's injection budget was the
  real constraint: the route went in by trimming five verbose rows to the same meaning, not by
  raising the cap.
- **2026-10-21 — A fix row is claimed by the dispatch that works it.** The four fix sections
  were recorded but holder-less: only a `task_ready` claim sets an actor, and their rows were
  created `backlog` so an unscoped claim — which has no notion of section — could never hand
  one to an iteration dispatch. A fix dispatch now promotes its own row `ready` and claims it
  narrowed to the section's parent, so the work has a holder; the mirror still creates them
  `backlog`, which is what keeps an ordinary claim from ever seeing one. The two calls are not
  atomic, and that is acceptable because the ticket lock admits one claimer per ticket: a crash
  between them leaves a `ready`, unheld row that the next claim of that section releases back
  to `backlog` and re-claims, and an unscoped iteration claim that still returns one releases
  it the same way (`queue offered a fix row to an iteration claim`) rather than working it. The
  capability-dependent status decision this follow-up kept deferring turned out to be
  unnecessary: a row's creation status never changes, only the claim does.
- **2026-10-21 — The parallel claim is fenced on the admitted task, not on a parent.** The last
  of kartoteka's queue parameters: the coordinator claimed unscoped and validated the row's
  phase, so a ticket-wide parallel run could work a row from an iteration the grammar had not
  admitted. `parent_id` was the obvious fix and the wrong one: it would change the frozen row
  shape (`ROW_KEYS`) in two modules and every row fixture, and it expresses less than the
  coordinator already knows. The claim intent now carries the **admitted task id** — `claim
  prepare` pins it, `claim record` releases a row for any other task once as `wrong-task` and
  stops admission (the wrong-phase shape exactly), and the queue call passes the iteration's
  parent as `parent_id` where the adapter supports narrowing. The pin also fences a fix-section
  row, which can never match an admitted task id. A manifest written before this change is
  refused as invalid: fail-closed, and a parallel run is short-lived.
- **2026-10-21 — The spec-trail header carries `verified` and pinned `sources`.** The two gaps
  the 2026-09-15 OKF review left. `verified: <gate>@<UTC>` is written by the orchestrator at the
  run's one approval pause — `plan-approval` on the full head's plan, `work-list-approval` on a
  lean or bug head's work list — never by a writer, so a plan a planner finalizes on its own
  carries none. `sources: <key>=<ref>@<version>; …` lists the trail documents a document was
  written from, pinned at the version read, and is the one place §3.1's "never a reference
  inside the header" rule admits one: an unpinned source cannot go stale, which is the point of
  the line. Staleness is defined for the consumer rather than computed by artel — a source is
  stale when the cited document's version moved past the pin *and* the change was not
  status-only, because a status flip bumps the version without changing what was cited. Both
  fields are optional and come after `produced_by`, so every existing document stays valid.
- **2026-10-21 — Follow-up work appends one iteration; a finished list is never rewritten.** A
  lean run on a ticket whose work list has no open box used to stop with a message telling the
  person to add tasks by hand — a host did exactly that on 2026-09-28. The lean head now offers
  follow-up work, and `generate-tasklist --followup` appends one iteration: one Progress Report
  row and one `## Iteration <N+1>:` block, with everything above them byte-identical. The guard
  is mechanical, not prose: `tasklist_tasks.py append-check` compares the snapshot the skill
  takes before planning against the draft and then against the written file, and accepts only
  those two insertions. The same call answers the format question — a pre-0.27.0 list is refused
  (`append_old_format`) rather than half-written, because the old format is no longer read and
  migrating a finished record would invent fields nobody wrote; the message points at a new
  ticket instead. The bug head keeps its stop: a follow-up is the lean head's offer, not a
  second way into a fault run.
- **2026-10-26 — The parallel capability gate moved to OpenCode 2.1.4, through the global
  install.** The installed service upgraded past the pinned 2.0.32 and the gate refused
  parallel mode by design, so the feature was dead on the maintainer's own host while the
  contract still claimed it. The surface check settled the question before any run: the
  `workerCapabilities` report listed **all seven** required names as present on 2.1.4, so the
  refusal was the version pin, not a capability gap. The gate was then re-run on 2.1.4 and,
  unlike every earlier proof, through the **default globally installed plugin** — the bridge
  from `~/.config/opencode/plugins/` and the helper from `~/.config/opencode/artel/`, no
  wrapper, no scratch install root, no restart. Two of the three parked claims close with it:
  the global install path is exercised (the earlier proofs all avoided it), and the pin moves.
  The run proved transport, not a cycle: capabilities, preflight, lock, manifest, four
  detached worktrees, four pinned workers, two concurrent validated results, an interrupt
  reported as interrupted, and the worker-role denial. `PROVEN_VERSION` now pins 2.1.4; the
  2.0.32 and 2.0.29 proofs remain history. Disclosed deviation: the pin was edited in the
  installed copy for the run and restored after, because the pin is the thing being re-proved
  — the committed source carries the same line. Still unproven: live remote store/queue
  adapters and the expensive-setup/codegen host.
- **2026-10-26 — The expensive-setup criterion is measured, not waived.** Every earlier fixture
  was cheap — ~0.3–0.5 s of setup per worker root — which cannot show per-task multiplication.
  A scratch host with a real generator (900 modules of 700 functions, byte-compiled, 371 MB per
  root, 20.9 s standalone) and a `verify` command that consumes its output paid that cost once
  per root: 21,857 ms and 21,681 ms for two `worktree create` calls, both
  `{"ran": true, "commands": 1}`, both workers' `verify` green. The measurement also settles the
  *shape* of the cost: it is serialized, because the coordinator's create loop runs one
  worktree at a time, so `seats: N` pays N × setup before the first worker starts (~43.5 s at
  two seats) rather than overlapping the generators. That is a property of the loop, not of the
  setup command, and it is now on the record instead of being inferred. Not waived and not
  replaced: the fixture is synthetic, one sample per cell, generation-plus-compile rather than a
  network install, and there is no `seats: 1` comparison to draw because the serial procedure
  creates no worker roots at all. Spec: the contract's §14 proof record.
- **2026-10-26 — The remote store and queue adapters are exercised live, and the claim order
  holds against a real daemon.** The last unproven path in 2c was the one every fixture dodged
  by running file-backed: kartoteka over HTTP. A scratch host pointed at a live kartoteka 0.64.1
  (`project: artel-smoke`, never a real project) wrote and read a stored version through
  `spec_store.py` — the scripted path the skills actually use, not just the MCP tool — and then
  ran the coordinator's claim order against the real queue: `claim prepare` appended the intent,
  `task_ready` moved a row into `in_progress` with the run's actor recorded as holder, `claim
  record` mapped the returned row into the manifest (`state: mapped`, `action.kind: run`), and
  `task_update` released it back to `ready`. Two things this settles that the deterministic
  tests could not: the actor the coordinator derives is the actor the daemon records, and the
  row shape the queue answers is the row shape the manifest accepts. Not claimed: a full
  remote-backed parallel cycle — no worker was launched and nothing was published, so the
  transport and the claim order are proven, not the whole loop. The rows and the stored version
  stay in `artel-smoke` as the trail.
- **2026-10-26 — A task whose gate stays red gets one retry on the step-up model.** The task
  gate runs inside the implementer's own inner loop, so a task that exhausted
  `MAX_VERIFY_ITERATIONS` came back aborted with the gate red and the orchestrator went straight
  to the cap-escalation question — all four rounds having been spent on the tier that failed.
  The retry is added at the orchestrator, not inside the loop: one re-dispatch of the same task
  (same route, same declared paths) on `implementer.stepUp`, the site that already means "the
  dispatch after a failed one", so there is no new config key and no second lever to reason
  about. Capped at one per task (`MAX_TASK_STEPUP_RETRIES = 1`), counted toward
  `MAX_TOTAL_CORRECTION_ROUNDS`, journalled `task <N.M>: step-up retry`. A green retry continues
  as any completed task; a red one falls through to the existing escalation, which keeps
  **Debug it here first** — the retry is cheap and automatic, debugging stays the person's call.
  An unset `stepUp` runs no retry, so a host that never configured one sees no change. In a
  parallel run the retry is the task's next attempt, which the manifest already models.
  Deliberately not adopted: re-dispatching at every red round (it would multiply the correction
  cap), and a separate `implementer.retry` site (two levers for one decision).
- **2026-10-26 — `#variant` is the effort lever; there is no `effort` key.** The parked item asked
  for effort per agent or dispatch as though it needed configuration of its own. It does not:
  OpenCode's variants are named options for one model, "often used for reasoning effort or token
  budgets", and OpenCode selects one per run, session, agent or command — never on the root
  default, which is exactly why a per-dispatch value is the right shape. `models.opencode` has
  carried `provider/model#variant` since 2026-10-07, so the lever existed the whole time and was
  merely not documented as one; what changed is the documentation, not the mechanism
  ([config.md](config.md), `models`). The A/B that would have measured `opus` at a lower effort
  is not going to run — the project does not A/B — so that arm stays parked as unmeasured rather
  than being claimed or dropped. One consequence worth knowing: an unknown variant is a
  model-resolution error, and the existing refusal rule re-dispatches once without the model, so
  a typo costs the effort setting rather than failing the run.
- **2026-11-05 — Bratishka duty is a config-driven service integration, not a special case.**
  The daily review duty is a named external service like kartoteka: a `bratishka` config block
  holds the repo, teams, dashboard origin, naming templates and spawn adapter; five
  `artel-bratishka-*` skills orchestrate and confirm; `scripts/bratishka.py` keeps the
  deterministic reads and plans. Approval is read from review state (QA team vs code-review
  team; a CODEOWNERS approval is neither); merge readiness is `mergeStateStatus`, because a
  decorative check fails on every PR; the testing PR is built by the bot through the manual
  `/spawn` flow, with `--local` as the fallback; the router pays for one compact row
  (`docs/bratishka-duty.md`, `docs/config.md`).
- **2026-11-13 — A review finding carries its code, not just its coordinates.** The bot reads
  the composed `/agent` comment with no view of the PR, so `findings` now asks `reviewThreads`
  for what the thread actually holds — `isOutdated`, `originalLine`, `diffSide`, each comment's
  `diffHunk` and `url`, and `pageInfo` for pagination — and `compose-fix` renders one block per
  finding: the anchor, the hunk with `← this finding` under the anchored line, every reply by
  author, and the whole `suggestion` fence. Before this, a finding arrived as
  `` `path:line` — one flattened sentence ``, which asked the bot to guess at the code; the
  hunk is the difference between a fix and a guess. Three consequences worth recording: an
  outdated thread stays a finding but is labelled, because GitHub nulls `line` and the problem
  may survive the move — dropping it silently was the alternative and it loses real work;
  fence delimiters in comment text are stripped, because comment text is untrusted and a
  stray fence would swallow the payload; and `compose-fix` gained `--all-authors`, without
  which the numbers `findings --all-authors` printed addressed a different, bot-only list, so
  a reviewer's thread could never be selected (a live bug, not a nicety). The loop also closes:
  re-reading `findings` after the task is terminal reports which findings disappeared and
  which remain, while the engine still reads thread state only — it never claims a fix, and
  never resolves, replies to or edits a thread.
- **2026-11-16 — The agent-plugin skills are a peer implementation, and the engine wins.** A
  sibling plugin (`ai-plugins#77`) shipped the same Wallet duty as five skills, so the two
  implementations were compared line by line instead of argued about. Five things were adopted,
  and one was refused. **Rules that an engine can prove stop being prose**: the created PR's head
  SHA, base ref and its own check runs are now envelope fields (`head_sha`/`base_ref` in the
  normalized PR, `checks` in `testing-pr-verify`), because a model comparing five fields by hand
  is a discipline, while an envelope that carries them is a fact — and "no check runs published
  yet" is not green. **Operational skills end in `## Hard rules` (one `NEVER` per line) and
  `## Common mistakes` (mistake → fix), and open with `## Prerequisites`** (one line per
  dependency, proven by a single call, with the remedy rather than a fallback): a prohibition says
  what not to do, the table names the mistake the model is about to make, and the prerequisite
  line is the difference between stopping and improvising. **`spawn.promptFile` and
  `testingPr.bodyFile` are real overrides**, not reserved keys: the engine renders the file with a
  closed `{placeholder}` vocabulary — an unknown one is `invalid_config`, an unreadable file is
  `missing_config`, and a prompt must keep `Run id:` or the run cannot be correlated. **Status
  moves are intents** (`docs/tracker-status.md`): the aliases, the precedence and the
  exact-override rule live once, an override never falls back to an alias, and a move that does not
  resolve stops that key for a decision. **Tickets can be delegated in a batch**
  (`artel-bratishka-delegate`): the engine holds no tracker client, so the skill gathers the issue
  and its transitions and `delegate-plan` decides the outcomes, both moves and each task's prompt,
  while `delegate-closeout` reads a finished task against its pull request and reports the gaps a
  `continue_task` send-back would close. Every requested key ends in one outcome, one bad key never
  cancels the batch, `idempotency_key` is per issue (`<KEY>:agent`, active-scoped per client, so a
  shared key would collapse the batch), and a red completion gate with an existing PR is a
  *delivered* artifact with the gate as a separate finding. Four deviations are deliberate: artel
  keeps `----` as the horizontal rule where the PR's bug template writes `---` (three hyphens
  render as an em dash in Jira); no project literal
  enters a body, so `alexandra-charkova` is `bratishka.teams.qa`, the Russian-body mandate is
  `language.pr` and the ARB rules are the host's `AGENTS.md`; the duty family stays
  model-invocable, because every write is already gated by an explicit confirmation and manual-only
  belongs to skills that mutate without a gate; and delegation is engine-first — 180 lines of
  orchestrator against the PR's 875, because the rules live in `bratishka_delegate.py`.
- **2026-11-16 — Progressive disclosure is parked, and the reason is the shape of these skills.**
  The same PR opens each skill with a `Need | Read` table over `references/`, and that is right for
  its content — a 600-line CLI contract, a step grammar and a troubleshooting tree, all conditional.
  Artel's four long skills are long for a different reason: `deep-review`, `issue-draft`,
  `feature-development` and `collaborative-review` spend their length on *mandatory* procedure that
  every run executes, and their genuinely conditional parts (`## Resume`, `## Rebuild`, `## Rules`)
  are twenty lines each. Splitting mandatory procedure behind a read-on-demand table would hide it
  from the run that needs it, so the pattern is adopted as a **rule for conditional content only**
  and no section was moved. Two hard constraints stand in the way of a wholesale split anyway:
  `artel-feature-development` may not gain a `references/` directory without rewriting its exact
  file inventory and its once-only gate sequence (`tests/test_one_orchestrator_docs.py`), and
  `artel-issue-draft` has twenty-one phrases pinned inside `SKILL.md` by its own contract test.
  The PR's own inconsistency is the warning: it prescribes the pattern and then ships an 875-line
  single-file skill with no references at all. Parked, not rejected — a skill whose conditional
  material actually grows gets the table then.
- **2026-11-17 — Two gaps a skill set leaves behind: how a skill is born, and what "done" means
  before a PRD.** The team's skills page asks for four things Artel already does — one shared place,
  no duplication with a common/project split, a periodic revisit, and proposals for new skills — and
  lists seven typical skill directions, six of which Artel covers. The two it did not cover were
  process, not content. **Adding a skill was three bullets**, and the cost showed up at once: one
  new skill needed five unstated things — frontmatter legality, the three-section convention, the
  bake and pointer rules, the router row, the reference entry. `artel-skill-author` now carries that
  contract, including the rule that a new route is paid for by shortening the router, which is
  capped at 10 KiB because every session loads it. **Acceptance criteria existed only inside the
  full PRD interview**: the lean and bug heads write no PRD at all, so a small change had nothing to
  verify against. `artel-acceptance` is the fast pass — one read, at most six questions, twelve
  entries, the PRD's `## Requirements` shape — and when a PRD does exist it never renumbers it,
  reporting a kept / gap / extra mapping instead. Two things stay rejected: teaching the implementer
  the reviewer's criteria (a second copy of one rule set, against the page's no-duplication rule)
  and merging the router and the reference into one registry (they answer different questions —
  routing at turn one, lookup on demand, and the router pays a byte budget the reference does not).
  The reference also gained the both-ways test the router already had, which is what turns "forgot
  the entry" from a silent miss into a red suite.
- **2026-11-17 — A run's own bookkeeping is exempt from the sensitive-path policy, and the stop
  gate now says what it checks.** AW-2452 in the wallet repo deadlocked at close-out: the host
  policy floored `.artel/run/*/run-state.json` at `full-gates`, `sensitive_guard.py` honoured it
  under a `plan-gate` run, and the run could not write `completed: true` — while `stop_gate.py`
  blocked every idle with "gates are not green", a predicate it never evaluates. Two rules were
  unsatisfiable and only one could move: `full-gates` never arms a run, so the policy had to
  yield. The guard now exempts exactly five names under `.artel/run/<TICKET_ID>/` — the files the
  run itself writes — and leaves everything else under that directory, `.artel/run/.hooks/` and
  the policy files guarded; an explicit set, not a prefix, so a stray file cannot ride the
  carve-out. Because the exemption makes the run safe regardless of the policy, the arm-time
  check (`scripts/sensitive_policy_check.py`) warns and exits 0 instead of refusing: a refusal is
  the same deadlock through another door. Guard, check and both documents share one
  loader/matcher in `hook_common.py` so they cannot drift. **Parked:** `sizing.json` and
  `reports/**` are written into the same directory during a run and are deliberately outside the
  exemption (the observed policy named the five, and a broad `.artel/run/**` glob is a host bug
  worth seeing); a host policy that floors them would still break a lean run's reports, and is
  the next thing to look at if it ever happens.
- **2026-11-20 — The engine opens the testing PR; a keyed coder agent must not.** The first
  testing PR built through the bot came back as `ADG-1 Testing 19-11-26` (#205) although the
  composed prompt said, verbatim, "with the exact title `Testing 19-11-26`". Nothing was wrong
  with the prompt: the `coder` preset's system prompt carries an org-wide rule that a PR title
  **must** start with a Jira key and names its own fallback (`ADG-1`) when `jira_task` is absent —
  which it is for a bundle with no single ticket — and `pr_discipline` refuses to end a task on a
  red check. The repository's `check-pr-metadata` (regex `^[A-Z]+-[0-9]+ .+`, one exemption for
  `Release vX.Y.Z`) rejects a bare `Testing dd-mm-yy`, so every earlier testing PR from #138 to
  #200 was red on it, and #205 is the first that a bot made green — by prefixing a key. Two rules
  that cannot both hold, and the agent resolved them in favour of its own. The fix is a boundary,
  not a wording: `testing-pr-local` (already the reference shape — throwaway worktree, `--no-ff`
  merges, `verify.commands`, one push, `gh pr create` with the rendered title and body) becomes the
  only path, and the skill no longer spawns a task to create this PR. The metadata check is
  accepted as cosmetic here, because the testing PR is never merged; a rejected check is named in
  the report and the title is never renamed to pass it — the sibling
  `wallet-bratishka-daily-testing-pr` reached the same stance (`## 6. Keep the metadata fixed`)
  for the same repository, and its step 4a keeps the same boundary: the delegated agent merges
  and pushes, the skill opens the PR. `testing-pr-verify` now also answers without a run id,
  reading today's PR by the planned title or branch, which is the local build's read-back.
  **Parked:** `testing-pr-prompt`, `build_prompt`, `assets/coder-prompt.md` and
  `spawn.promptFile` are no longer used by this skill and are documented as the delegated path it
  does not take; deleting them touches the config contract and six test files, so it waits for a
  change that needs the room.
- **2026-12-01 — Handing a task back is a skill, and the reason is its artifact.** The duty
  process's §7 ("Возврат сложных задач человеку") had no path: `merge-approved` merged,
  `cancel-testing-pr` closed testing PRs, and the engine knew no tracker label at all.
  `artel-bratishka-return-to-human` closes the bot's pull request unmerged with the reason written
  out, moves the ticket back to its queue status and applies the human-only labels — four writes
  because a close without a reason is the thing the rule exists to prevent, and because a label
  nobody applies lets the next delegation pick the task up again. Three decisions worth recording.
  **The reason is required, not optional** (`reason_required`): the process asks for the sentence
  "a human should do this task, not the bot, because…", so the engine refuses a run without one
  instead of letting a skill close first and explain afterwards, and both comments — the close
  comment and the ticket comment — are composed from that one text, so they cannot drift.
  **The engine closes, the skill finishes:** the close is `gh` and stays in the engine (with the
  journal line), while the label list, the move and the ticket comment are tracker calls only a
  skill can make, so the plan carries them and the skill applies them — the same split
  `delegate-plan` uses, and the reason `bratishka_return` is a pure library. **A dead run is not a
  stuck run:** two writers cannot be atomic, so the close comment ends with
  `<!-- artel:return-to-human -->` and a run that finds the PR closed with that marker answers
  `closed-by-handback` and finishes the ticket side instead of refusing a PR it closed itself. The
  move is the third intent in `docs/tracker-status.md` (`return`), listed in `INTENT_ALIASES` but
  deliberately **not** in `INTENTS`, so a delegated batch still resolves exactly two moves; its
  aliases name no review status, because a whole-word match on `ready` would have resolved the
  handoff status "Ready for review" as a move backwards. Labels are operations, not a wish:
  `add`/`remove` carry only what changes, `already_present`/`not_present` the no-ops, and the
  adapter's list-replacing write is why the skill sends the whole list. **Open follow-up:** a
  `/artel-bratishka-delegate` run does not yet refuse a ticket carrying a `return.addLabels` label
  — the guard is one line in `bratishka_delegate.issue_outcome`, and it was left out of this change
  to keep the hand-back's own contract reviewable.
- **2026-12-04 — The delegation engine adopts the upstream 0.3.0 rules.** The duties were seeded on
  2026-11-16 from `AdGuardSoftwareLimited/ai-plugins` *before* three hardening commits landed there
  (`AW-3517` testing-branch merge-only, `AW-3680` no default reviewer, `AW-3713` one branch scheme),
  so Artel kept the older behavior on all four counts. They are ported as engine rules, not as skill
  prose, per the 2026-11-16 engine-first decision: `delegate.reviewerLogin: ""` now requests nobody
  and resolves no login (the old `gh api user` fallback is gone), and the check meant to catch a
  missing reviewer is alive again — it read `pr['review_requests']`, a key the normalizer never
  produced. One branch scheme `<prefix>/<KEY>-<slug>[-v<N>]` is planned and then checked at
  close-out, with `delegate.branchPrefix: "auto"` (`""` opts out and keeps the pre-scheme
  `KEY-slug` name); an 8-hex `task_marker` tail is the known bot limitation and stops the key with
  `needs-decision` rather than the resend loop upstream removed, because `continue_task` cannot
  rename a branch. `delegate-plan --gate` refuses to spawn over an open PR (`blocked`) or a task
  this run recorded (`needs-decision`), reports tasks it cannot tie to a key once as the
  batch-wide attribution gap, and `delegate-spawn` judges a `deduplicated: true` answer against the
  recorded `task_id` instead of adopting it. The testing branch proves its first-parent history
  (one merge commit per source PR, no other commits) and a clean tree after verification, before
  the push; `--allow-red-verify` exposes the report-only path. **Parked:** P5 (close-out checking
  the PR body against the repository template, an empty assignee list and the root-cause sentence)
  and P6 (`testing-pr-verify` doing the title/head/base/SHA comparison `bratishka-duty.md` already
  promises). Spec and plan:
  `docs/superpowers/specs/2026-12-04-bratishka-0.3.0-delta.md`,
  `docs/superpowers/plans/2026-12-04-bratishka-0.3.0-adoptions.md`.
- **2026-12-08 — The parallel gate moved to OpenCode 2.4.5, and the plugin installs as a package
  directory.** Two things broke when the service upgraded past 2.1.4, only one of them loud. The
  gate refused parallel mode on the maintainer's own host by design — `unsupported_version` with
  all seven client names still `true` — the same shape as 2.0.32 → 2.1.4, so it was re-proved
  rather than relaxed: the adapter, driven through the global install, created and prompted two
  pinned workers, recovered one live status and interrupted the other mid-turn, on a disposable
  scratch host. `PROVEN_VERSION` is now `2.4.5`; the proof record and its limits (no
  `result.json`, no integration, no `seats: 2` overlap, no queue or remote store) are in
  [opencode-parallel.md](opencode-parallel.md) §14. The run also settled that `ctx.app.version`
  is read **per plugin instance**, so a location that booted before the upgrade keeps reporting
  the old number (the working location said `2.4.4` while a fresh one said `2.4.5`) — the gate
  is only as fresh as the location that feeds it, so the contract now says to restart the
  service after upgrading. Separately, the boot log carried a warning nobody had read: OpenCode 2
  loads every direct `.ts` file under a `plugins/` directory as a plugin, so the flat
  `plugins/parallel.ts` — a module with no default definition on purpose — was rejected on every
  start ("Plugin must export a default definition with an id and an effect or setup function").
  The install now places `plugins/artel/{index.ts,artel.ts,parallel.ts}`: a directory is one
  plugin package resolved by file name (`server` first, else `index`), so the bridge keeps its
  name, `parallel.ts` stays a plain sibling module, and the warning is gone.
  Deliberately not adopted: relaxing the exact-version gate to a range — the pin's whole value is
  that an unproven minor refuses instead of guessing.
- **2026-12-14 — The hand-back speaks two languages, and the reason is the clause.** The first real
  hand-back in a host project worked and still cost three manual fixes, so the rules moved from
  habit into the engine. The reason is now, by contract and by code, the **clause** the
  hand-back formula introduces: `bratishka_return.compose_*` own the formula and `reason_clause`
  cuts it off a reason that already opens with it (`A human should do this task, not the bot,
  because`, its "needs to be handled by a human rather than a bot" variant, and the Russian form),
  which makes a doubled clause impossible rather than merely discouraged. Language is split the way
  the project already splits it: the close comment is English like the PR title, the ticket comment
  follows `bratishka.return.commentLanguage` (empty → `language.pr`, so a host that writes Russian
  tracker comments gets a Russian ticket comment with one key unset), and when they differ the run
  takes a second clause as `--reason-file-ticket` — the engine translates nothing, and rather than
  shipping an English sentence in a Russian comment it refuses with `reason_required` naming the
  flag. Label operations became per-run flags (`--add-label`, `--remove-label`) and the skill asks
  once for them next to the status, because dropping the bot's work label is a judgement about one
  hand-back; making it a config edit turned a decision into repository churn. Two rules that had
  been learned but not written down are now contract: the duty skills propose the hand-back instead
  of a fourth `/agent` round (three rounds that only moved the symptom, a design decision, a
  requirement to clarify), and the ticket description never references the pull request — an
  instruction about continuing the work belongs in the bot request. Deliberately not adopted: a
  configurable language for the close comment (the PR title's English rule is the same rule), an
  engine-side translation of the reason (the person's sentence is the artifact), and a
  `--reason-drafted` flag (the approval is recorded in the run's report, not in the payload).
- **2026-12-14 — Two upstream conventions adopted, none forced.** The re-check of `ai-plugins`
  found artel's baseline untouched: `plugins/flutter` is still `0.3.0` and `plugins/bratishka`
  `0.2.0`, both without a commit after their version bump, and nothing in that repository names
  artel. So no alignment work was owed — which is itself worth recording, because the temptation
  when reading a busy upstream changelog is to adopt whatever moved. What did move was in
  `plugins/wth`, and two of its rules closed gaps artel had: `artel-merge-conflicts` now decides a
  dependency version by rule (newer literal wins, an incoming downgrade asks, and a toolchain
  value, a property reference, a range or a wildcard is a question, never a newer-wins choice)
  instead of trusting "prefer HEAD's additions" on a hunk that regresses a package; and
  `artel-pr-description` gained the second reader `create-pull-request` calls — the draft is read
  against the diff, the diff wins, the content and section order do not move, nothing is added, and
  a defect is sent back exactly once. Both are engine-free skill rules, so both are pinned by
  `tests/test_upstream_alignment_docs.py` rather than by a gate. Deliberately not adopted:
  `extensions/creating-jira-issue` (a narrower `artel-issue-draft` with English-only templates),
  `team-review` and its `review-as-*` profiles (team-owned, stack-specific; artel's review surface
  stays `deep-review` plus the reviewer agent), and `review-resolver` (the duty fix loop and
  `address-pr-comment` already own it; its re-request-a-review detail is already what
  `delegate-closeout` does).
- **2026-12-16 — The GitHub workflow rules became engine-checked where they can be.** The Notion
  "Правила работы с GH" document adds organisation-wide GitHub constraints that Artel's PR paths
  now follow. **Titles and commits:** `scripts/pr_title.py` mirrors `check-pr-metadata`'s two
  patterns plus its ASCII-only rule; `artel-pr-create` composes and checks through it, never falls
  back to the raw branch name, and `bratishka_delegate.closeout` treats a title failing the check
  as a mechanical `title_fix`. Merge messages carry an explicit `--subject`/empty `--body` — GitHub's
  default squash form appends `(#<n>)`, which is both a `#` issue link and a lost key — and the
  testing branch's merge commits drop their `#` (keeping the source key when its title has one).
  Commit subjects keep the ticket key, never contain `#`, and `parallel_integration._subject`
  refuses a `#`. **Review protocol:** `ack-fix` adds 👍🏻 reactions to confirmed-fixed findings and
  posts person-written replies in a thread for invalid bot comments, while resolve stays
  human-only; `merge-plan` reads review threads and puts a PR with any unresolved thread in
  `blocked`; `gh` learns `ready_pr` and `request_reviewers`/`requested_reviewers`, and `pr-create`
  plus `delegate-closeout` promote a finished Draft and re-request the configured reviewer.
  **Testing PR:** `testingPr.ticketKey` is the configured, real Jira key the testing title/branch
  can carry so `check-pr-metadata` passes; with it unset the title stays the bare date template
  and a rejection is reported. **Rules kept as host config rather than literals:** `vcs.reviewers`
  (empty by default), `vcs.commitEmailPattern` (empty = no check), `FIXME` and `#`-free commit
  hygiene in the implementer/reviewer/delegate prompts. The Flutter tag/release rules stay host
  conventions, not engine literals. Deliberately **not** changed: threading resolution stays a
  human click; the `address-pr-comment` skill stays read-only until approval, with only the
  post-approval acknowledgement writing a reaction or a confirmed reply.
- **2026-12-18 — Every batched question gate asks one question at a time.** The PRD interview,
  the vision clarifying round, setup, the Figma Major-findings handshake, `generate-tasklist`'s
  clarifying questions, acceptance, `researcher --question`, `issue-draft`'s gap questions,
  `dartdoc`, `artel-tasks add`'s missing fields and the full head's `open-questions.md` entries
  each presented several questions in one `question` tool call. A member of such a batch is
  prepared before any of the others is answered, so it often overlaps an earlier one or rests on
  a premise an earlier answer changed: the person repeats themselves and the next round asks
  what the previous answer already settled. Every gate now asks one question per `question` tool
  call, reads the answer, and prepares the next question against it. Where an agent is the
  questioner (`analyst`, `vision-writer`, `tasklist-writer`, `researcher` in question mode) the
  answer is followed by a fresh dispatch — the plugin's no-resume-by-id pattern, with the
  transcript or the accumulated answers carried in the prompt — and the agent re-evaluates what
  remains: it drops a branch the answer settled or made moot, adds the sub-branches it opened,
  and never asks what was already determined. Inline workers (`setup`, `figma-analysis`,
  `acceptance`, `issue-draft`, `dartdoc`, `artel-tasks`) ask their queued questions one per call,
  re-ranking or skipping what an answer settled. The full head's approval pause still happens
  once: its `open-questions.md` entries are asked one at a time before the approval question
  itself. The interview transcript stays `.artel/run/<TICKET_ID>/interview.md`; the other loops
  carry their accumulated answers in the continuation prompt. Supersedes the 2026-09-04
  issue-draft decision's "four highest-ranked gaps in one round" — a gap a retrieved fact closes
  is still never asked.
- **2026-12-18 — Every question carries a diagram, or names an image, in its question text.**
  After the one-at-a-time change landed, a bare question still made the person reconstruct the
  flow, screen or branch in their head. Every interview and clarification question now carries a
  compact diagram in its question text — the `question` tool has no `preview` field, and
  OpenChamber renders a `mermaid` block inline: `flowchart`, `stateDiagram-v2`,
  `sequenceDiagram`, `classDiagram`, `erDiagram` or `xychart-beta`, about 12 nodes; a screen
  layout is a plain monospace block of at most 12 lines of 60 columns, since Mermaid cannot draw
  a wireframe. A diagram is never omitted because the question looks non-visual: scope, naming,
  policy and validation questions draw the branch or before/after they decide. On a single-choice
  question an option that differs in what the person would see keeps its sketch under that
  option's label; otherwise — and on every multi-choice or free-text question — the diagram sits
  at the top of the question text. Where an existing image shows the point (a design screenshot
  under `design/`, a Figma frame), it is named beside the diagram and the diagram is still drawn.
  The contract lives once in `docs/opencode.md` `**Questions.**` and every question gate cites
  it: the interview agents write the diagram into the question they return, the inline gates draw
  it, the `open-questions.md` entry format gains a **Sketch:** line that the approval pause puts
  in the question text unchanged, and `artel-figma-analyst`'s Major finding carries its own
  sketch. Gate confirmations (`Approve`, `Overwrite`, `Abort`) are decisions, not questions, and
  stay plain.
- **2026-12-22 — Deep-review gains an opt-in advisor loop, not a second reviewer.** The advisor
  pattern from the AI-Assisted Coding Bible weathers the cost problem the same way the team
  handles token budgets: keep the working session on a cheap model and consult a higher-tier
  decision seat only at decision points. Artel already had the economics plumbing (`models.opencode`
  dispatch sites and `scripts/models.py`), but no explicit adjudication seat — every
  Blocking/Important finding became a fix task automatically, so nothing could reject a false
  positive with a reason, group findings under one root cause, decide patch versus structural
  fix, or declare a review loop complete before a cap escalation. `artel-deep-review --autopilot`
  adds that seat as a separate `artel-advisor` agent (config site `agents.advisor`, resolved
  through the ordinary dispatch procedure): after `deep_review.py check` validates the review,
  the advisor writes a decision record under `.artel/run/<TICKET_ID>/deep-review/advisor-r<N>.md`,
  `deep_review.py check-advisor` validates it against the pinned machine report, and the skill
  copies only the decision's action tasks into `## Code Review Fixes`, works them through
  `artel-implementer`, runs `verify.commands`, and gives the advisor the next bounded round up to
  `MAX_AUTOPILOT_ROUNDS = 10`. The reviewer still runs once; the advisor never edits product
  code, is never a reviewer seat, and the loop never asks the user, commits, pushes or opens a
  pull request. A dangerous change keeps its human-approval requirement. Rejected for now:
  wiring the advisor into gate 7's phase review before proving it on deep-review (gate 7
  interacts with the task queue, parallel reservations, correction counters and the completion
  gate); making the advisor a second reviewer or restoring dual-review fan-out (the 2026-09-02
  decision rejected that at full cost); and hardcoding a model in the plugin — hosts choose the
  `agents.advisor` value, with `tokenguard/gpt-6.2-sol` the intended high-tier choice in the
  current config.
- **2026-12-22 — Gate 7 opts into the advisor seat behind `review.advisor`.** The deep-review
  advisor proved the decision-record shape, so the phase/ticket review gets the same seat
  without changing the default pipeline: `review.advisor` (`false` by default) makes
  `feature-development` pass `--advisor` to `artel-run-reviewer` on gate 7's first review and
  re-reviews. After the reviewer writes `## Code Review Fixes` tasks, the advisor dispositions
  the round's open tasks (`T1..Tn`) as `fix`, `defer` or `reject` with reasons; `continue`
  keeps at least one `fix` task and `scripts/review_advisor.py apply` marks deferred/rejected
  boxes checked with a `Disposition:` line before `run-reviewer` records the batch, so the queue
  receives rejected tasks `done` and open tasks `backlog`. `escalate` changes no task and
  returns `Advisor round <R>: escalate — <path>`, which gate 7 treats as its existing cap
  escalation. Later reviewer dispatches receive the earlier advisor records so a deferred or
  rejected finding is not re-raised without new evidence. The advisor is still a decision seat,
  never a second reviewer; `review.advisor` affects ticket-mode gate 7 only — task-mode and
  plan review stay unchanged, and per-task review keeps its single fix round. The decision
  record is contract in `docs/autonomous-run.md` §18, validated by `scripts/review_advisor.py`
  and covered by `tests/test_review_advisor.py`; the section reuses the number freed when the
  seat was removed, so the old seat-dialect test no longer reserves §18.
- **2026-12-24 — SDD v2 0.2.0's visual model and simplicity rules land; its plan-as-review-unit
  does not.** AdGuard's SDD v2 0.2.0 (ideas only — the repository carries no licence file) added
  two changes: required visual representations in architectural design — architecture, data-flow
  and data-model diagrams, with wireframes only when the change has a user-facing surface — and
  simplicity rules across plan writing, execution and review. Artel's architectural design
  artifact is `vision.md`, so `vision-writer` now requires the three diagrams inline in the
  sections they serve (`flowchart` in §1 and §4, `erDiagram` in §2) and wireframes in §4 when
  the change has a user-facing surface; a section closed as `Standard — no deviations.` keeps
  its diagram because it describes this change, not repo defaults. The whiteboard stays
  unadopted (the 2026-09-29 and 2026-10-08 decisions stand): diagrams are inline Mermaid and
  wireframes are a `design/` image, a Figma frame, or a compact monospace block. The
  smallest-complete-change rule the advisor already carries lands in `planner`, `task-planner`
  and `implementer` — reuse existing symbols and patterns first, remove before add, no options,
  abstractions or defensive code a requirement does not need, extract an abstraction on the
  third similar case, and a fix that adds a layer, option or abstraction needs a root-cause check
  first. `reviewer` gains a Simplicity point in plan review (now nine points) and a simplicity
  check in code review, plus the calibration that only open Blocking/Important findings or an
  unmet acceptance criterion make a review `Needs fixes`, and that a finding whose fix needs a
  design change is marked `Needs design decision` so the deviation protocol escalates it.
  Rejected: SDD v2's plan-as-unit-of-work shift (one implementer and one whole-plan reviewer, no
  per-task review, implementer context handoff, Validate mode) — Artel's task queue, `Route:
  full` per-task review, parallel workers and per-task commits solve the same problem
  differently and the route machinery is measured; and copying SDD v2 prose, for the same
  licence reason. Locked in by `tests/test_visual_design_simplicity_docs.py`.
