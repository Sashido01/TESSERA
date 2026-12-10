# UP02 — production updates for Codex Desktop / Windows

[Русский — оригинал](PROFILE_UPDATE_PRODUCTION.md) | **English — translation**

P0, #159. Owner-reported case: two old pinned and two floating main copies, Codex running. This is an owner report, not independent observation of the current profile. Reuse the [UP02 plan](PROFILE_UPDATE_PLAN.en.md) and transaction libraries. Shared profile remains BLOCKED until separate acceptance.

## P01 — metadata inventory (candidate)

`python -B tools/profile_update_inspect.py --agents-root <absolute-.agents> --resolution <absolute-resolver-json>`. Select update and --all or --skill in the existing resolver; supply its retained receipt. Root must exist with ordinary skills/; read-only, not a production CLI. Reports target version/pin/tree, observed version/source/ref/pin/tree/repository ID (known sources and refs only), lockfile agreement. Old name is a historical alias, not a network route. Floating main: upstream gh v2.105.0 omits github-pinned and pinnedRef (see [frontmatter](https://github.com/cli/cli/blob/v2.105.0/internal/skills/frontmatter/frontmatter.go), [lockfile](https://github.com/cli/cli/blob/v2.105.0/internal/skills/lockfile/lockfile.go)). Existing strict pin verifier is unchanged.

Reads only VERSION and SKILL.md of selected folders plus shared lockfile; no other file contents, arbitrary metadata, text, local paths, dates or neighboring entries in output. Reuses safe metadata/read_file, alias and lockfile checks, bounded reading; reobserves roots/files/lock. No atomicity or concurrency guarantee. No staging/backup, gh calls or skill execution. INSTALL_CANDIDATE means observed absent folder and lock entry, not authorization. Even matching pin/tree metadata do not authorize SKIP/UPDATE: local changes and affected-file list remain NOT_VERIFIED. Exit 0 means no BLOCKED metadata rows, 1 means at least one BLOCKED, 2 invalid/unavailable common input. Never apply or remove folders based on this report.

## Next step

P02: establish trusted historical commit/tree per legacy copy, match raw bytes/modes to actual gh staging and lock; unknown tree/changes BLOCKED. Never resolve a floating historical copy using today's main. After provenance proof extend existing preflight and lock planner with a separate migration contract, including same-version metadata-only changes, without weakening normal downgrade refusal. P03–P07: thin command, exclusivity, recovery, hot swap or WAITING_RESTART and independent Windows Desktop acceptance under #159. Native profile unchanged. Candidate tests await CI.
