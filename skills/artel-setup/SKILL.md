---
name: artel-setup
description: "One-time configuration interview: create or revise .artel/config.json — ticket grammar, tracker/VCS adapters, verify commands, languages, optional extras (setup commands, design stage). Invoked automatically by /artel-feature-development when no config exists; run manually to create or revise the file."
argument-hint: ""
---

Worker, not an orchestrator — no agent matches this job; the interview runs inline (like
`sync-phases` / `generate-idea`). Config contract: `${ARTEL_ROOT}/docs/config.md` — read
it first; the interview only ever writes keys that document defines, in its documented shapes.

## 1. Existing-config gate

Read `.artel/config.json`.

- **Missing** → step 2 directly (the first-run path the entry point triggers).
- **Present and parseable** → show the current values in one screen and ask via
  the `question` tool: **Revise** (re-run the interview with the current values pre-selected as
  defaults) / **Abort** (leave the file untouched, stop).
- **Present but not strict JSON** → report the parse error, quoting the failing content, and
  ask: **Recreate** (run the interview from config.md's defaults; the broken file is overwritten
  at step 4) / **Abort** (the user fixes it by hand).

## 2. Interview

Ask one question per `question` tool call, in the order below; read the answer before preparing
the next, and skip a question an earlier answer settled. Pre-select each question's default: the
config.md default on first run, the current value on Revise. Free-form values (commands, prefixes,
globs) arrive via the "Other" option. Every question carries a diagram in its question text per
`${ARTEL_ROOT}/docs/opencode.md` `**Questions.**` — a compact `mermaid` fence (about 12 nodes) or
a monospace sketch showing what the answer affects: the config path it writes, the gate it feeds,
or the before/after it decides. Never ask a bare question.

- **Round 1 — ticket grammar:** `ticket.projectKey` (required — the one key with no meaningful
  default; letters and digits, uppercase canonical) and `ticket.phaseSuffix` (does this project
  split tickets into phases?).
- **Round 2 — adapters:** `tracker.adapter` (`none` / `github-issues` / `jira-mcp`) then
  `vcs.adapter` (`github-cli` / `bitbucket-mcp`), each its own question. When `jira-mcp` or
  `bitbucket-mcp` is chosen, ask the matching `mcpToolPrefix` as the next single question (full
  prefix including the trailing separator, e.g. `tracker_`) — an empty prefix for these adapters
  is a configuration error (config.md reading rule 3), so re-ask rather than write one.
- **Round 3 — quality gate and languages:** `verify.commands` (ordered list, one command per
  line; empty = no gate, recorded `skipped`), `verify.fast` (one quick per-edit command, or
  empty; commands may carry a `{files}` token the hooks replace with the changed paths),
  `verify.test` (one scoped test command with `{files}`, run on the test files a task touched —
  `fvm flutter test {files}`, `npm test -- --run {files}`, `python3 -m pytest {files}`; empty =
  the task gate runs the fast check only; without the token the whole suite runs per task), and
  `language.docs` / `language.pr` (IETF BCP 47 codes, default `en`; the PR title is always
  English regardless).
- **Round 4 — optional extras**, one multi-select question ("configure now, or leave inert?")
  offering: `setup.commands` (post-branch install/codegen), `design.figma` (the design-analysis
  stage), `verify.surface` (globs with
  `!`-excludes filtering which edits the verify hooks check), `review.perTask` (every task on
  the `full` route: a review of each task's diff before the next task starts, not only of the
  tasks the planner or a floor routes `full` — one extra reviewer seat per task; the phase
  review runs either way), `review.advisor` (an advisor decision seat after each phase review
  round, triaging its findings before fixes are recorded — one extra advisor dispatch per
  round, site `agents.advisor`), and a `.artel/sensitive-paths.json` scaffold (a copy of the plugin's default sensitive-paths policy, for projects that want to
  extend it). Ask follow-up value questions one at a time, only for the selected ones; everything
  skipped keeps its inert default. App automation is not one of these keys: each host project carries its own
  automation skill, and artel configures nothing for it. `verify.surface` is **derived, not hand-typed**: when it is selected — or
  already present on Revise — scan the project's own exclusion settings rather than asking for
  globs: the linter/analyzer's exclusion settings, the formatter's ignore settings where the
  ecosystem has them, and generated-code signals under the source tree (gitignored generated
  outputs, generated-file headers, the host's conventions doc — config.md's `verify` section
  names the shapes). Propose the source globs the configured `verify.fast`/`verify.test`
  commands cover, with `!`-excludes for everything those settings exclude; show the list and
  confirm it before writing it. On Revise, re-derive and show what changed against the stored
  value, and say in the report which sources fed it. No such settings found → fall back to
  asking for the globs. The same scan seeds `verify.testSurface` `!`-excludes when the project
  has generated test code.
- **Round 5 — knowledge mirror** (optional): "Do you run a kartoteka daemon that should receive
  this project's spec trail? If so, its base URL (e.g. `http://127.0.0.1:8734`, or a hosted
  daemon's `https://` origin)." Empty answer → `knowledge.adapter: "none"`,
  `knowledge.baseUrl: ""`, `knowledge.project: ""`, `knowledge.tokenEnv: ""`. A URL →
  `adapter: "kartoteka"`, that URL, and then two follow-ups, one question at a time: "Which kartoteka
  project does this repository belong to?" — lowercase kebab-case (`^[a-z0-9][a-z0-9-]*$`),
  suggesting the host repo's directory name slugified (e.g. `adguard-wallet`), stored as
  `knowledge.project`; and "Does the daemon require a bearer token (`[auth] enabled = true` in
  its config — every hosted daemon does)? If so, the **name** of the environment variable that
  will hold it, never the value" — suggesting `KARTOTEKA_TOKEN`, stored as `knowledge.tokenEnv`,
  empty when the daemon runs with auth off. Say that the project name must be registered in the daemon's
  database before any write lands — `kartoteka project add <name>`, once, on the machine running
  the daemon — and that an unregistered name is refused rather than created. Say that the config
  is committed, which is why it carries the variable's name and the token stays in the shell:
  `kartoteka token add <principal>` on the daemon machine prints it once, and every shell that
  runs artel exports it; the MCP registration takes the same token (the server's `headers` in
  `opencode.json`, `"Authorization": "Bearer {env:KARTOTEKA_TOKEN}"`). Mention that the mirror
  is additive and best-effort: the spec-trail files stay primary and a daemon that is down never
  fails a run.
- **Round 6 — OpenCode models** (optional): which model should each `models.opencode` dispatch
  site use? Offer the sites of
  config.md's `models` section — `implementer.light` / `full` / `fix` / `stepUp`,
  `reviewer.task` / `phase` / `reReview` / `plan` / `deepReview`, the `planner` family
  (`planner.default` as the shared fallback for all the planning work, and the kinds
  `planner.plan` / `tasklist` / `research` / `analysis` on top of it), `pr-description`, and
  `agents.<name>` for any other agent — first which sites the person wants to set, then one
  question per chosen site for its value; every site left unset keeps its inert default and the
  dispatch inherits the caller's model. An unset `planner.<kind>` resolves `planner.default`; leave both unset and the
  planning dispatch inherits the caller's model like any other. Values are `provider/model`
  with an optional `#variant` — exactly one `/`, no whitespace, at most one `#` with a
  non-empty variant (e.g. `tokenguard/opus-5.5`, `tokenguard/deepseek-flash#xhigh`). Every
  artel dispatch resolves its model from this block.

## 3. Validate

Before writing: adapter names inside their allowed sets — `tracker.adapter` (`none` /
`github-issues` / `jira-mcp`), `vcs.adapter` (`github-cli` / `bitbucket-mcp`), `knowledge.adapter`
(`none` / `kartoteka`); with `knowledge.adapter: "kartoteka"`, `knowledge.baseUrl` non-empty
and `knowledge.project` non-empty and matching `^[a-z0-9][a-z0-9-]*$`; `knowledge.tokenEnv`
empty or an environment-variable name (`^[A-Za-z_][A-Za-z0-9_]*$`) — an answer that is itself a
token (`ktk_…`) is re-asked, never written;
`verify.commands` / `setup.commands` / `verify.surface` are arrays of
strings; `review.perTask`, `review.advisor` and `design.figma` are booleans;
`models.opencode` is an object whose site values are `provider/model` strings in the value form
of config.md's `models` section (exactly one `/`, no whitespace, at most one `#` with a
non-empty variant) — the `planner` family's nested object holds the same value form, so an
unset `planner.<kind>` resolves `planner.default`;
MCP-adapter prefixes non-empty; language codes plausible BCP 47. A violation re-asks that question — never write a config that config.md's reading rules
would reject at run start.

## 4. Write

Write `.artel/config.json` — one complete, explicit file in the shape of config.md's "A filled
example": `version: 1` first, then every section in that example's order, interviewed values
filled in and untouched keys carrying their documented defaults. Strict JSON, UTF-8, no
comments, no trailing commas. When the sensitive-paths scaffold was selected in Round 4, also
copy `${ARTEL_ROOT}/hooks/sensitive-paths.json` to `.artel/sensitive-paths.json`
(skip with a note if the host file already exists — never overwrite a policy). These are the
skill's only writes and its last mutating steps but one — an interview aborted earlier leaves
no partial config behind.

## 5. `.gitignore`

Ensure the host `.gitignore` contains `.artel/run/` and `.artel/context/` (config.md, "Purpose
and location"); append whichever is missing, touch nothing when both are present.

## 6. Report

- Path written and the chosen adapters.
- Which gates are armed vs will record `skipped` (verify, design).
- The `.gitignore` outcome.
- When `verify.surface` was derived in Round 4: the sources the scan read.
- With `knowledge.tokenEnv` set: a reminder to export that variable in every shell and launcher
  that runs artel, and to give the MCP registration the same token — the server's `headers` in
  `opencode.json` — because the config carries the name only.
- A reminder that `.artel/config.json` is committed team configuration — commit it by hand
  (orchestrator checkpoint commits never stage `.artel/`).

When an entry-point orchestrator invoked this skill, control returns to it and the run
continues.
