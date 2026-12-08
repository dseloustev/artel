# Alignment changelog

A trace of artel's alignment with the Flutter team plugin (`AdGuardSoftwareLimited/ai-plugins`,
`plugins/flutter`). The repository's own release notes stay in [CHANGELOG.md](../CHANGELOG.md);
this file records what was aligned against which upstream version, so the next divergence is
traceable.

## Unreleased

**Upstream:** `ai-plugins` `plugins/flutter` `plugin.json` version `0.3.0`.

| artel skill | Upstream skill | What was adapted |
|---|---|---|
| `artel-issue-draft` | `flutter-jira-formatting` | The per-type section sets (bug summary → rule → environment → steps → expected → actual → optional technical details; task and epic section sets), the `ru` heading and table-label spellings through `assets/templates/headings.json`, the order invariant and the optional-section drop. **Deliberate deviation:** the separator stays `----`, because Jira wiki renders a rule from four hyphens and an em dash from three; the team asset's `---` is recorded in the markup reference and every template header. |
| `artel-bratishka-testing-pr` | `wallet-bratishka-daily-testing-pr` | The visible exclusion list with reasons, the explicit "QA state unknown" line, same-day adoption instead of refusal, the `no_git` delegated merge-and-push path with a verified SHA, and one CI line per bundled source PR. The stricter approval model, the one-day naming and the engine-opened PR were already artel's. |
| `artel-bratishka-delegate` | `wallet-bratishka-delegate-tasks` | Acceptance criteria in the prompt (`delegate.acField`, else the description's `## AC`), host convention bullets (`delegate.promptRules`), close-out checks against the repository PR template, `language.pr` and empty assignees, and the opt-in `/agent` fallback on an existing PR. Artel deliberately does **not** implement `grouping: single`: one ticket, one branch, one PR. |
| `artel-dartdoc` | `writing-dartdoc` | The process is artel's own: config, model site, agent dispatch, modes and report. The documentation rules — the property as one unit, evidence, writing order, syntax, directives — are recorded in `docs/dartdoc.md`. |

No upstream file is vendored and no artel skill links into `ai-plugins` at runtime. Wallet-specific
rules (localization, Notion, application driving) are not ported; a host supplies its own
conventions through `.artel/config.json`.
