# Alignment changelog

A trace of artel's alignment with the Flutter team plugin (`AdGuardSoftwareLimited/ai-plugins`,
`plugins/flutter`). The repository's own release notes stay in [CHANGELOG.md](../CHANGELOG.md);
this file records what was aligned against which upstream version, so the next divergence is
traceable.

## Unreleased

**Upstream:** `ai-plugins` `plugins/flutter` `plugin.json` version `0.3.0`. Re-checked on
2026-12-14: neither `plugins/flutter` nor `plugins/bratishka` (`0.2.0`) carries a commit after its
version bump, and `plugins/flutter`'s `[Unreleased]` section is empty — nothing in this trace moved.

| artel skill | Upstream skill | What was adapted |
|---|---|---|
| `artel-issue-draft` | `flutter-jira-formatting` | The per-type section sets (bug summary → rule → environment → steps → expected → actual → optional technical details; task and epic section sets), the `ru` heading and table-label spellings through `assets/templates/headings.json`, the order invariant and the optional-section drop. **Deliberate deviation:** the separator stays `----`, because Jira wiki renders a rule from four hyphens and an em dash from three; the team asset's `---` is recorded in the markup reference and every template header. |
| `artel-bratishka-testing-pr` | `wallet-bratishka-daily-testing-pr` | The visible exclusion list with reasons, the explicit "QA state unknown" line, same-day adoption instead of refusal, the `no_git` delegated merge-and-push path with a verified SHA, and one CI line per bundled source PR. The stricter approval model, the one-day naming and the engine-opened PR were already artel's. |
| `artel-bratishka-delegate` | `wallet-bratishka-delegate-tasks` | Acceptance criteria in the prompt (`delegate.acField`, else the description's `## AC`), host convention bullets (`delegate.promptRules`), close-out checks against the repository PR template, `language.pr` and empty assignees, and the opt-in `/agent` fallback on an existing PR. Artel deliberately does **not** implement `grouping: single`: one ticket, one branch, one PR. |
| `artel-bratishka-return-to-human` | — (no upstream skill) | The hand-back is artel's own: neither `wallet-bratishka-daily-testing-pr` nor `wallet-bratishka-delegate-tasks` returns anything to a person. The third status intent `return` extends the `start`/`handoff` of `wallet-bratishka-delegate-tasks/references/jira-status-workflow.md`, and its alias list, match precedence and rollback-looking names (`Back …`, `Reopen`, `Return …`, `Вернуть …`, `Назад`) are adopted as they stand. The label operations and `bratishka.return.commentLanguage` have no upstream counterpart. |
| `artel-dartdoc` | `writing-dartdoc` | The process is artel's own: config, model site, agent dispatch, modes and report. The documentation rules — the property as one unit, evidence, writing order, syntax, directives — are recorded in `docs/dartdoc.md`. |

### Adopted from `plugins/wth` (2026-12-14)

`plugins/wth` is outside the Flutter trace and is checked by hand, because it holds the only other
published answer to jobs artel already does. Two of its conventions were adopted; neither is
vendored and neither is linked at runtime.

- **`merge-conflict-resolver` → `artel-merge-conflicts`.** A dependency version is decided by a
  rule rather than by reading intent: the newer literal wins, one newer on each package of a hunk
  takes the newer in each case, every incoming version being older is a downgrade that asks, and a
  toolchain value, a property reference, a range or a wildcard is never a newer-wins choice. Files
  that merged cleanly are declared uninspected.
- **`create-pull-request/references/description-editor.md` → `artel-pr-description`.** The draft is
  read back against the diff before it is returned: the diff wins, the content and the section
  order do not move, nothing is added, and a defect is sent back once as a wording fix.

**Not adopted, and why.** `extensions/creating-jira-issue` duplicates `artel-issue-draft`, whose
headings render from `language.pr` while the extensions templates are English-only. `team-review`
and its `review-as-*` profiles are team-owned and stack-specific; `artel-deep-review` and the
reviewer agent remain artel's review surface. `review-resolver` overlaps the duty fix loop and
`artel-address-pr-comment`; only its "re-request a review instead of mentioning in a comment"
detail was checked, and `delegate-closeout` already requests a reviewer through
`gh pr edit --add-reviewer` and verifies `reviewers`. `pm`'s chain log and `mth` add no rule artel
lacks.

No upstream file is vendored and no artel skill links into `ai-plugins` at runtime. Wallet-specific
rules (localization, Notion, application driving) are not ported; a host supplies its own
conventions through `.artel/config.json`.
