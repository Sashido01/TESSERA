# TESSERA release automation

[Русский — оригинал](RELEASE_AUTOMATION.md) | **English — translation**

Issue #146, version 0.1.1 — infrastructure and owner-name migration. [Unified standard](RELEASE_AUTOMATION_STANDARD.en.md). Historical candidate status: NOT_VERIFIED; final acceptance is recorded below. v0.1.0 remains at 865086dbb30154594fd32ec034624ed32d8f82af; exact main CI 48171283144 SUCCESS. After the owner rename the initial intent was replaced by mode current, version 0.1.1, under issue #148: immutable v0.1.0 contains the former owner guard and has no signing run. The first public release was prepared at a new tag. Never move existing tags.

## Operation

Change `.github/release-intent.json` only in an explicit release PR. Schema 1: mode existing-tag, version, publish=true, commit, tag_object, ci_run_id. For a new release alongside sources, mode current, version, publish=true and schema_version=1 are allowed; SHA and CI resolve after main acceptance, exact tag required. No extra fields. Do not change intent for ordinary microversions.

[Workflow](../.github/workflows/release-automation.yml) triggers only on main push changing intent. Gate waits for successful exact controller CI and verifies target; sign receives separate actions:write, finds/dispatches exact tag signer and never signs main. Publish uses separate contents:write token, compares signed ZIP to independent Git archive rebuild without executing target code, checks manifest and provenance, RU/EN notes, SHA-256, draft and final immutable publication. CLI SHA-256 pinned. Existing immutable Release is verified only; existing draft or ambiguous signing run is BLOCKED. Retry only the specific failure after checking actual state; never force or clobber.

## One-time setup

Try the built-in GITHUB_TOKEN for GET immutable-releases first. If GitHub denies it (Administration: Read), the owner creates a fine-grained PAT for TESSERA only, Administration: Read and mandatory Metadata: Read, no write permissions, limited expiration. In Settings → Environments create release-publish, Deployment branches and tags → Selected branches and tags → exactly one Branch main rule (no tag rules). Store only in Environment secret RELEASE_SETTINGS_READ_TOKEN, not Repository secrets; never in chat, files or command output. Controller checks the environment policy via API and uses the credential only for settings GET; writes use GITHUB_TOKEN. Missing secret or GET not proving enabled=true blocks publication before draft. Owner previously confirmed immutable setting; a fresh check is mandatory. Never change rulesets or security settings automatically. [Manual procedure](IMMUTABLE_RELEASE.en.md) remains valid.

Acceptance requires negative unit fixtures, controller PR/main CI, actual signing run and download, read-only immutable check, draft and final attestation. This does not certify other repositories or authorize native deployment. YAML presence alone does not establish a working workflow.

## Acceptance 2026-12-09

First public [immutable Release v0.1.1](https://github.com/TalonSQU/TESSERA/releases/tag/v0.1.1) verified: release 475481924, asset 856208377, 774703 bytes, SHA-256 `a9cd3f67e01ea0535d59d027d8a0f140182094d7a06ac72f70a19a210cffa3f5`. Commit `99128263d2b3d1202be6be5b4a93c49d02ea23ca`, CI 48300819216 PASS, signing 48303261794 PASS. Controller 48300819209: gate/sign PASS, publish FAIL (`IMMUTABILITY_SETTINGS_UNVERIFIED`). Owner completed publication with existing gh authorization and independent ZIP, draft, attestations and published asset verification; no new PAT. Public API confirmed immutable=true. Deployment 8409535123 received separate operator-verified success status 24376596897; original Actions failure preserved. [Evidence #148](https://github.com/TalonSQU/TESSERA/issues/148). Full PAT-free automation remains [#146](https://github.com/TalonSQU/TESSERA/issues/146).

In 0.1.2 verification of an already published immutable Release does not query repository administration settings: metadata, exact tag, bytes and both attestations remain mandatory. For an absent Release all immutable-settings checks before draft creation and publication remain mandatory. An unverified draft, mutable release or prerelease is blocked. This change does not rewrite the old workflow result or create a new GitHub Release.
