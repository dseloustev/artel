# Expected observable results

Each fixture is an input for one rule of `docs/dartdoc.md`. The observable result is what an audit
must report, or what a migration must produce, without the runner inventing anything.

## `property.dart` — a property is one documentation unit

- The inventory counts `BatchLimit.value` **once**, as a property, not once for the getter and once
  for the setter.
- The whole contract — the default 20, the `ArgumentError` on a negative assignment, the preserved
  previous value and zero being allowed — belongs on the getter's comment.
- The setter has **no** comment of its own. An audit that reports the setter as undocumented is a
  false positive, and a migration that adds a second comment split the contract.
- The setter's parameter is not in the getter's doc scope: a reference to it is written in
  backticks, not as `[value]`.

## `macro.dart` — an unresolved macro

- `{@macro transport_batch_envelope}` has no matching `{@template}` in the documentation set.
- The observable result: the audit reports the unresolved macro as a gap on `sendBatch`; the
  migration replaces it with a verified ordinary description of the envelope.
- It must **not** create a one-use `{@template transport_batch_envelope}` to make the macro
  resolve, and must not claim the docs build passed while the macro is unresolved.

## `reexport_src.dart` + `reexport_entry.dart` — a `src/` re-export is public API

- `sendBatch` lives under `src/` but is re-exported by the entry library `lib/transport.dart`, so
  it is public API and belongs in the inventory.
- The observable result: the coverage report lists `sendBatch` as a unit; an audit that treats
  every `src/` path as private misses it and is wrong.
- The `show sendBatch` filter means `transport_batch.dart`'s other declarations are not public
  through this entry point; they are tracked separately with the reason they are excluded.
