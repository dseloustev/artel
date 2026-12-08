# Dartdoc — the API documentation contract

`/artel-dartdoc` is the API-documentation stage: it establishes what a public Dart or Flutter
declaration promises and writes that promise as documentation comments, then validates the result
with the host's own commands. It is the artel counterpart of `ai-plugins` `plugins/flutter`
`writing-dartdoc` (v0.3.0); the process is artel's, not a port of that skill's prose.

Named for Dart deliberately. Another language is a later skill with its own name and its own
contract, never a configuration switch on this one.

## Modes

| Mode | When | Edits |
|---|---|---|
| `new` | a task adds or changes public API | the added or changed declarations and any comment whose contract changed |
| `audit` | the person wants gaps, not changes | nothing; the report is the artifact |
| `migrate` | existing comments are migrated, or the docs are unclear | comments only; signatures, behaviour, exports and lint config stay unchanged |

A migration starts with the inventory of the requested paths; no comment is edited before it is
complete.

## The inventory

Include libraries, types, explicit constructors, functions, fields, properties, methods,
operators, enum values, typedefs, mixins, extensions and extension types, and the public members of
those types.

A getter and its setter are **one** documentation unit. The whole property contract — the read and
the write side, the setter's validation and failures — goes on the getter. A setter is documented
directly only when no getter exists. A setter's parameter is not in the getter's documentation
scope, so it is written in backticks, not as a reference.

For a package, inspect the entry libraries, their exports, `show`/`hide` filters and re-exports
from `src/`. A `src/` path alone proves nothing about privacy. For an application, inspect the
module contracts and their callers.

Generated and vendored code is tracked separately, with a recorded reason for each exclusion, and
its maintained source is documented when one exists.

## The contract comes from evidence

Read, in this order: the declaration and its implementation; the implemented interfaces and
inherited contracts; the relevant tests and callers; the existing comments, compared with that
evidence.

- **Code establishes mechanics**: defaults, null and empty results, collection ordering, whether a
  returned collection is a view or a copy, mutation, ownership, asynchronous completion, and
  explicit failures.
- **Requirements establish intent**: what the API is for.
- **A name or an old comment establishes nothing.** An `assert` is a debug-time check, not
  release-time validation; a forwarding `clear` does not prove server-side deletion.

When evidence is missing or contradictory, ask **one** focused question per symbol: the symbol, the
uncertainty, and the contract it affects. Continue documenting everything else; the affected
contract is reported as unresolved until the answer arrives. Never ask the developer to explain
code the code already answers.

## Writing order

1. **Summary** — one short sentence ending with a period.
2. **Contract** — parameter meaning, units, defaults, constraints, results.
3. **Effects** — state changes, ownership, lifecycle, asynchronous behaviour.
4. **Failures** — the conditions and the supported error types.
5. **Example** — a short valid Dart snippet, only where usage is not obvious.

A noun phrase names a type or property, "Whether" opens a boolean property, and a verb ("Returns",
"Stores", "Closes") opens an operation.

## Syntax and references

- `///` before the declaration and its metadata annotations; a library's documentation on the
  `library` directive, never on an import.
- Prose instead of `@param`, `@returns` and `@throws`.
- `[Type]`, `[Type.member]` and `[parameter]` for in-scope references; `[Type.new]` for an unnamed
  constructor.
- Backticks for literals, expressions and names outside the doc scope.
- Markdown links for external resources.
- Implementation notes and TODOs stay `//` comments inside the body.

## Directives

Ordinary comments need no directive. Use `{@template}` / `{@macro}` only for text genuinely shared
unchanged between declarations, with a collision-resistant name, and confirm each macro resolves in
the generated documentation set. Use `@nodoc` only for an established exclusion: a missing comment
is a coverage gap, never a reason to hide a declaration. Check the installed tool before using a
version-dependent directive; plain prose and fenced examples are the portable default.

## Validation

Everything comes from the host config, never from a hardcoded command line:

| Key | Meaning |
|---|---|
| `docs.dartdoc.enabled` | the stage is on; `false` or absent stops the skill with a plain sentence |
| `docs.dartdoc.paths` | the paths the inventory covers |
| `docs.dartdoc.analyzeCommand` | default `fvm dart analyze --fatal-warnings --fatal-infos` |
| `docs.dartdoc.docCommand` | default `fvm dart doc --validate-links`, run from the package root |
| `docs.dartdoc.requireOnPublicDeclarations` | every public declaration must carry a doc comment |

`verify.fast` runs on the touched paths as the repository's own focused gate. Analyzer rules such
as `public_member_api_docs`, `slash_for_doc_comments` and `comment_references` are used only when
the host configures them; a missing rule is proposed as a separate change, never added during a
migration.

Validate in this order: the inventory against the completed documentation units; each claim against
its evidence; the diff for changed behaviour, signatures, exports or annotations; the analyzer and
`verify.fast`; the documentation command; and the generated pages for property contracts, macro
expansion and reference links. A check that could not run is reported **blocked**, never passed.

## Report

The report carries these fields, in this order, each one present even when it is "none":

- **Scope** — the packages, modules or paths reviewed and the mode.
- **Coverage** — documentation units, inherited contracts, exclusions and remaining gaps.
- **Questions** — the unresolved symbols and the developer decisions needed.
- **Validation** — the commands run, their results, and every check that could not run.
- **Behaviour changes** — intentional changes, or "comment-only migration".

## Integration

- `artel-implementer` and `artel-inner-loop` invoke `/artel-dartdoc` when a task adds or changes
  public Dart API.
- `artel-run-reviewer` checks the documentation coverage against the inventory.
- `artel-docs-update` keeps owning ticket-level documentation (`summary.md`, `CHANGELOG.md`) and is
  **not** widened to cover API comments.
