/**
 * Entry point of the installed plugin package directory — `$XDG_CONFIG_HOME/opencode/plugins/artel/`.
 *
 * OpenCode 2 discovers an immediate directory under a `plugins/` directory as one plugin
 * package, and resolves a directory without a `package.json` by file name: `server` first,
 * else `index`. Only those names (and `tui`/`rpc`) are entry points, so `parallel.ts` beside
 * this file stays a plain module the bridge imports — it exports no default definition and
 * must never be loaded as a plugin of its own.
 *
 * The flat layout (`plugins/artel.ts` next to `plugins/parallel.ts`) made the loader read the
 * adapter as a plugin and reject it on every boot: "Plugin must export a default definition
 * with an id and an effect or setup function". This file is what makes the directory the
 * plugin, and keeps the bridge's own name.
 */
export { default } from "./artel"
