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


## P02 — historical pin and lock in one observation (candidate)

`python -B tools/profile_update_inspect.py --agents-root <absolute-.agents> --resolution <exact-single-update-json> --history-raw <verified-raw-stage> --gh <absolute-gh> --anchor-version <historical-root-version>`. One explicitly selected pinned skill only; raw stage outside the entire .agents root. Checks canonical repository ID through the same bounded GitHub transport, observed metadata/lock, all bytes/modes and supported gh transformation through existing verify_history, then reobserves repository ID, profile, lock and roots. Sequential observations do not prove exclusivity or atomicity. No extra file content, profile writes or baseline derived from the installed copy.

HISTORICAL_PIN_PROFILE_MATCH binds byte/mode comparison to the observed lock digest and known source. The operator supplies the target resolution; target authenticity/freshness are NOT_VERIFIED. Higher installed version, same-version tree conflict, wrong ID, lock mismatch, floating main and changed state block. SAME_VERSION_REVIEW is neither SKIP nor automatic metadata-only update authorization. Decision BLOCKED / MIGRATION_PLAN_REQUIRED and apply_authorized false remain even on exit 0 (successful observation). Ten new regression scenarios use real temporary files and a mocked upstream observer; they do not replace native acceptance. Next: separate floating proof and migration contract. Candidate tests NOT_RUN.


## P02 — historical witness for floating main (candidate)

`python -B tools/catalog_index.py floating --gh <absolute-gh> --skill <id> --skill-version <observed-version> --anchor-version <older-root-version> --recorded-tree <observed-tree> --observed-ref main`. Explicit older annotated root tag, root/skill versions and recorded tree must match. Checks canonical repository ID and proves ancestry of the witness against the observed main through bounded GitHub compare of two exact commit SHAs; reobserves main and tag. Current main is not the baseline. This does not establish the original installation commit: the tree may have existed in multiple commits. No older witness, moving refs or mismatch fail closed. Seven new synthetic regressions, NOT_RUN. Next: raw acquisition, floating frontmatter/lock and native observation. Ordinary resolver unchanged.


## P02 — floating main raw tree acquisition (candidate)

`python -B tools/catalog_raw.py --operation update --history --floating --observed-ref <main-or-refs/heads/main> --skill <id> --skill-version <observed-version> --anchor-version <older-root-version> --recorded-tree <observed-tree> --gh <absolute-gh> --destination <new-private-stage>`. Reobserves tag, main and repository ID before creating staging; the same raw byte/mode, path and limit checks, no overwrite. HISTORICAL_FLOATING_RAW_STAGE_VERIFIED neither authorizes apply nor establishes the original installation commit. Three additional fixture regressions NOT_RUN. Next: compare floating metadata and lock.


## P02 — floating main comparison (candidate)

`gh_stage.py --history --floating --observed-ref <main-or-refs/heads/main> --raw <verified-raw-stage> --stage <observed-skills-root> --gh <absolute-gh> --skill <id> --skill-version <observed-version> --anchor-version <older-root-version> --recorded-tree <observed-tree> --source <observed-known-repo>`. Compares all bytes/modes against the independently witnessed old tree, requires absence of github-pinned, verifies supported source and ID, reobserves witness and main. Normal pinned comparison remains strict. Four fixture regressions NOT_RUN. HISTORICAL_FLOATING_GH_BYTES_MATCH is not lockfile or original install-commit evidence and does not authorize apply.


## P02 — binding floating main to lock (candidate)

After verified raw staging, use `python -B tools/profile_update_inspect.py --agents-root <absolute-.agents> --resolution <exact-single-update-json> --history-raw <verified-raw-stage> --gh <absolute-gh> --anchor-version <older-root-version> --floating`. Selects ref from observed profile, compares raw/installed without github-pinned, requires a coherent floating lock without pinnedRef and reobserves witness, repository ID, profile and lock. HISTORICAL_FLOATING_PROFILE_MATCH does not establish original installation commit; apply_authorized false, decision BLOCKED / MIGRATION_PLAN_REQUIRED. Three additional fixture regressions NOT_RUN. Actual recorded trees, independent witness selection and a separate migration contract remain necessary.

## P02 — verified historical witnesses and isolation boundaries

2026-12-11: OWNER_REPORT provides recorded trees of four legacy installations. Independent GitHub observation confirms the following historical anchors/tags/commits/trees; all commits are reachable from main c71862ec662e6be9038d9a47d82329cafd9ee25a. This does not prove the original installation commit or actual local bytes/lock.

| Skill | Version | Root tag | Commit | Tree |
| --- | --- | --- | --- | --- |
| microversion-release | 0.0.6 | v0.0.88 | 015bed7f9eaf344b59e699a4b607c0e21b86f608 | 12aebcae998b098a1e7d3c5f1fadd8bcd2b096e7 |
| project-audit | 0.0.6 | v0.0.86 | 0b207f09bb9fca7cf5525d6b35a1919e1d316515 | 50d3f3dee94f1ceff9df343ef34689caf99ca184 |
| project-cleanup | 0.0.2 | v0.0.92 | 7ace18df60412f98cc84835a6ad81d4c36414683 | cb41049a3ff565ae3f2fb7e5582837cc620c1477 |
| repository-workflow | 0.0.3 | v0.0.91 | 85bd362067b5a2c8dc94ab0a550990281b80d1ee | 747474aff7e872c31285c1053f59eabd652fe9be |

The last two witnesses apply to floating main only after observing the actual ref and rechecking canonical repository ID, ancestry and refs. Lock coherence and legacy copy bytes remain NOT_VERIFIED. Candidate reobserves raw/installed snapshots after network checks, before final lock/metadata recheck; unexpected installed files block without reading their content. Three persistent-change regressions NOT_RUN. Neither atomic snapshot nor migration authority.

Clean v0.1.1 installation via gh 2.105.0 is OWNER_REPORT (115 files). The negative control of Codex CLI 0.166.0 app-server skills/list discovered all four legacy skills from the real user scope despite separate CODEX_HOME. Process isolation is not runtime isolation. Do not reuse this approach as a clean runtime, modify the primary profile or copy credentials. Independent runtime requires a separately authorized Windows test account/VM or proven equivalent. Desktop and model activation remain unverified; #159.

## P02 — separate read-only migration plan (candidate)

`tools/profile_migration.py:plan` is a library function, not an apply command. Takes trusted bounded GitHub transport, explicit catalog version, map of skill ID → (historical root version, verified raw root), current .agents, distinct staging .agents with real canonical pinned gh installation, and target raw root. Roots must be disjoint. No installation or staging creation. Re-resolves exact target through existing resolver; checks canonical repository ID, independent copies, lock entries, historical refs and observed main for floating. After network observations rechecks full snapshots of all selected pairs and both lockfiles. Unexpected installed files block before their content is read. Bounded API/read budgets; exhaustion blocks rather than weakening checks.

HISTORICAL_MIGRATION_PLAN_ONLY is incompatible with ordinary apply manifest. UPGRADE_REVIEW or SAME_VERSION_METADATA_REVIEW: same version allowed only with identical raw tree and raw snapshot (including modes) and different verified installed snapshots (supported gh metadata transformation); downgrade, same-version different tree, missing/conflicting lock or no change block. Computes a detached lock in memory preserving unselected entries and installedAt; outputs digest only, not lock bytes. Plan SHA-256 binds selected IDs, observed metadata, old/new digests, historical and target pins, profile fingerprint and three lock digests; not owner approval. BLOCKED / MIGRATION_APPLY_NOT_IMPLEMENTED, apply_authorized false, publication, exclusivity, Desktop NOT_VERIFIED, snapshot_atomic false. Ordinary profile_plan, batch manifest, lock.plan and downgrade guard unchanged. 14 synthetic regressions await CI (one POSIX-only mode case). Real Windows lock, historical bytes, runtime isolation and migration recovery require separate acceptance. #159.

## P02 — lockfile mismatch diagnostics (candidate)

2026-12-11 OWNER_REPORT: four historical copies checked using accepted v0.1.13 tools against independent GitHub trees. project-audit: HISTORICAL_PIN_PROFILE_MATCH; microversion-release, project-cleanup and repository-workflow: historical bytes matched via gh_stage, but the inspector stopped with UPDATE_LOCK_MISMATCH. Four selected directories and lockfile retained their snapshots; whole-profile immutability and exclusivity are not established. Process list changed. Field-level causes have not yet been provided; do not assume alias, stale hash or gh format as an established cause.

For UPDATE_LOCK_MISMATCH, `profile_update_inspect.py` adds lock=MISMATCH and lock_diagnostics: object state, statuses of fixed fields, count of unknown fields without names. MATCH for installedAt/updatedAt means only compliance with the existing type and length constraint, not date authenticity. KNOWN_ALTERNATIVE_SOURCE is a different name/URL matching another known source, not automatic migration permission. No lock values, arbitrary keys, neighboring entries or new files. Existing strict predicate, failure code, apply prohibition and recheck retained. Six additional synthetic regressions await CI; existing hash conflict test extended. Next: obtain minimal field classifications from the real profile; no repair without a separately proven contract. #159.

## P02 — shared lockfile: reproducible scope collision (candidate)

OWNER_REPORT 2026-12-11 clarified: source/sourceUrl of all four selected copies match the actual SKILL.md; project-audit positive control is coherent. microversion-release has unknown hash/pin, project-cleanup unknown hash/pin, repository-workflow historical hash and unknown pin. No conflict matched a verified Release target or another known version. Installation elsewhere from the primary environment NOT_VERIFIED. Historical bytes 4/4 PASS by report, lock 1/4; cause of the entries is not proven. Never automatically reconstruct unknown values.

In gh v2.105.0 source, the lockfile is keyed by skill name under shared os.UserHomeDir, independently of --dir. Added a step to existing gh v2.106.1 live acceptance: older pinned copy in disposable .agents/skills; another exact pin of the same skill in a new --dir under the same HOME; independent comparison of both trees, unchanged old files, actual shared entry change, strict inspector BLOCKED and another HOME lock unchanged. Only existing disposable CI fixtures, after normal transaction acceptance. One additional real install, no new workflow, no --force or lock repair. Await exact CI. DISPOSABLE_PASS proves the fixture collision mechanism, not the cause of owner conflicts, runtime isolation or production readiness. Further work needs a separate decision for unknown/shared lock and independent acceptance; #159.

## P03 — unified CLI: read-only preview (candidate)

`python -B tools/tessera.py update --scope codex-user --agents-root <absolute-existing-.agents> --gh <absolute-trusted-gh> --all --dry-run` (or install, repeat --skill instead of --all). Explicit existing .agents/skills; no root creation or profile guessing. Dry-run default; --apply refuses before API and profile reads, mutually exclusive with --dry-run. No installed tessera command or packaging yet. Use only a verified exact checkout.

Defaults to GitHub releases/latest; --version selects exact releases/tags/vX.Y.Z: published immutable non-draft non-prerelease Release only, not latest development Git tag. Observes canonical repository ID, exact catalog/skill pins through resolver, selected metadata/lock through inspect; rechecks refs, release and profile. Release metadata is not independent ZIP attestation. gh_transport extension is opt-in GET for two release endpoints only; prior default retained. Install metadata explicitly opts into same strict inspector; no existing copy replacement. Unknown/shared lock BLOCKED. DRY_RUN_METADATA_ONLY, overall operation remains BLOCKED, absent skill directory is only INSTALL_CANDIDATE; exit 0 is successful observation, not authorization. Observation SHA-256 is not plan approval. No gh skill install, auxiliary installed file contents, profile writes or runtime/exclusivity/atomicity proof. Next: verified staging, complete plan and separate apply/recovery. 14 synthetic regressions await CI. #159.

## P03 — verified external staging and ordinary pin plan (candidate)

CLI additionally accepts `--stage-agents-root <existing-private-.agents> --stage-raw <existing-raw>` together. A normal pinned upgrade needs all of `--baseline-version <published-version> --baseline-agents-root <existing-private-.agents> --baseline-raw <existing-raw>`. All roots exist and are disjoint; baseline selects only updated IDs. Staging must be independently acquired in a separately authorized environment; distinct paths do not prove isolation. No gh install/update or root creation. Never prepare staging under owner HOME. Metadata conflict, historical alias/floating, downgrade, same-version different tree, existing older skill on install and unnecessary baseline block. Historical migration remains a separate contract; unknown lock rows are not normalized.

Reuses live immutable Release preview, normal profile_batch.preflight and profile_lock.plan. For INSTALL/UPDATE/SKIP verifies selected raw/stage/current bytes, independent old baseline and lock coherence, repeats live refs and full preflight after collecting public paths; rechecks raw identities and all lockfiles. Returns DRY_RUN_STAGED_PLAN_ONLY, target/baseline pins, detached lock digests (not bytes), scope digest, public skill-relative replacement file paths from verified raw trees (union old/new, empty for SKIP), review_sha256. Paths describe whole-tree replacement scope, not an exact diff. No neighboring data output. BLOCKED, apply_authorized false, stage isolation/install event/exclusivity/attestation/Desktop NOT_VERIFIED, snapshot_atomic false. Bounded API/file budgets; exhaustion blocks rather than weakening verification. Ordinary apply manifest rejects this status. 16 synthetic regressions await CI; separate historical path, isolation proof and apply authority not implemented. #159.
