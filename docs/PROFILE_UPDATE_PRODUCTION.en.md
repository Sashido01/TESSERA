# UP02 — production updates for Codex Desktop / Windows

[Русский — оригинал](PROFILE_UPDATE_PRODUCTION.md) | **English — translation**

P0, #159. Owner-reported case: two old pinned and two floating main copies, Codex running. This is an owner report, not independent observation of the current profile. Reuse the [UP02 plan](PROFILE_UPDATE_PLAN.en.md) and transaction libraries. Shared profile remains BLOCKED until separate acceptance.

## P01 — metadata inventory (candidate)

`python -B tools/profile_update_inspect.py --agents-root <absolute-.agents> --resolution <absolute-resolver-json>`. Select update and --all or --skill in the existing resolver; supply its retained receipt. Root must exist with ordinary skills/; read-only, not a production CLI. Reports target version/pin/tree, observed version/source/ref/pin/tree/repository ID (known sources and refs only), lockfile agreement. Old name is a historical alias, not a network route. Floating main: upstream gh v2.105.0 omits github-pinned and pinnedRef (see [frontmatter](https://github.com/cli/cli/blob/v2.105.0/internal/skills/frontmatter/frontmatter.go), [lockfile](https://github.com/cli/cli/blob/v2.105.0/internal/skills/lockfile/lockfile.go)). Existing strict pin verifier is unchanged.

Reads only VERSION and SKILL.md of selected folders plus shared lockfile; no other file contents, arbitrary metadata, text, local paths, dates or neighboring entries in output. Reuses safe metadata/read_file, alias and lockfile checks, bounded reading; reobserves roots/files/lock. No atomicity or concurrency guarantee. No staging/backup, gh calls or skill execution. INSTALL_CANDIDATE means observed absent folder and lock entry, not authorization. Even matching pin/tree metadata do not authorize SKIP/UPDATE: local changes and affected-file list remain NOT_VERIFIED. Exit 0 means no BLOCKED metadata rows, 1 means at least one BLOCKED, 2 invalid/unavailable common input. Never apply or remove folders based on this report.

## Next step

P02: establish trusted historical commit/tree per legacy copy, match raw bytes/modes to actual gh staging and lock; unknown tree/changes BLOCKED. Never resolve a floating historical copy using today's main. After provenance proof extend existing preflight and lock planner with a separate migration contract, including same-version metadata-only changes, without weakening normal downgrade refusal. P03–P07: thin command, exclusivity, recovery, hot swap or WAITING_RESTART and independent Windows Desktop acceptance under #159. Native profile unchanged. Candidate tests await CI.

## P02 — explicit historical pin predating CATALOG.json (candidate)

`python -B tools/catalog_index.py history --gh <absolute-gh> --skill microversion-release --skill-version 0.0.6 --anchor-version 0.0.88 --recorded-tree <observed-tree>`. Likewise project-audit 0.0.6 / anchor 0.0.86. Supply the actual claimed tree from read-only inventory; historical anchors confirmed in #159. History mode requires explicit independent skill tag and root tag pointing to the same commit without CATALOG.json. Rechecks both annotated refs, root and skill VERSION, tree and SKILL.md; shares the normal resolver's read-only Git observation core without fallback. Where an index exists use ordinary resolve (e.g. Project Audit 0.0.6 via 0.0.95).

HISTORICAL_PIN_OBSERVED is not RESOLVED and is deliberately rejected by existing preflight. Matching supplied tree via trusted API does not establish repository identity, full raw bytes/modes, local provenance, lock, applicability or catalog freshness. Never transfer evidence to floating main or grant install/apply authority. Next: verified raw acquisition and safe gh metadata migration. Eight new synthetic regressions await CI; existing resolver and tests must remain compatible.

## P02 — acquiring the historical raw tree (candidate)

`python -B tools/catalog_raw.py --gh <absolute-gh> --operation update --history --skill microversion-release --skill-version 0.0.6 --anchor-version 0.0.88 --recorded-tree <observed-tree> --destination <new-private-stage>`. Destination must be new, outside the shared profile, with an exclusive parent; never reuse an existing directory. Current pin and ordinary install are unchanged. History mode selects exactly one explicit historical skill; cannot combine with --all or --version.

Reobserves the historical anchor and pin via the existing resolver, reuses the bounded Git object downloader, SHA-1 blob/tree, mode, path, size and final on-disk snapshot checks, and rechecks both refs before writing. No synthetic index or RESOLVED receipt. HISTORICAL_RAW_STAGE_VERIFIED binds raw bytes to the observed skill tree; it does not prove authorization, installed bytes, gh metadata, lockfile, isolation, host identity or atomicity. No skill execution. An interrupted stage is not accepted; never overwrite existing directories. CLI uses one bounded transport for both phases; exhaustion fails closed. Seven new synthetic regressions await CI. Next: compare local skill bytes with permitted gh transformation and historical lock, separately handle floating main.

## P02 — comparing a historical pinned copy (candidate)

`python -B tools/gh_stage.py --raw <verified-raw-stage> --stage <observed-skills-root> --history --gh <absolute-gh> --skill microversion-release --skill-version 0.0.6 --anchor-version 0.0.88 --recorded-tree <observed-tree> --source <observed-known-repo>`. Read-only, one skill. Source is canonical TalonSQU/TESSERA or historical alias defined by catalog_index.LEGACY_REPO; the alias is used solely for exact header comparison, never as a network endpoint. Reobserves both historical tags before and after comparison. Reuses bounded inventory, Git tree verification and all-file/mode comparison; only the existing supported gh frontmatter transformation is allowed. Does not read extra files in the installed copy. Ordinary verify still requires canonical pinned metadata. Floating main is intentionally unsupported by this mode.

HISTORICAL_GH_BYTES_MATCH means only that the inspected copy matches the historical tree under the specified gh transformation model. No lockfile, exclusivity, atomicity, authorization or actual Codex Desktop discovery proof; no replacement permission. Seven new synthetic regressions await CI. Next: bind comparison to lockfile and observed-state recheck, then separate floating-main proof.
