# TESSERA release automation

[Русский — оригинал](RELEASE_AUTOMATION.md) | **English — translation**

Issue #146, version 0.1.1 — infrastructure and owner-name migration. [Unified standard](RELEASE_AUTOMATION_STANDARD.en.md). Status: candidate, actual publication NOT_VERIFIED. v0.1.0 remains at 865086dbb30154594fd32ec034624ed32d8f82af; exact main CI 48171283144 SUCCESS. The initial intent targeted that release, not 0.1.1. After the owner rename it was temporarily removed from the PR: the immutable v0.1.0 contains the former owner guard, so a new attestation cannot be guaranteed. Publication recovery requires a separate explicit decision and verified provenance; never move existing tags.

## Operation

Change `.github/release-intent.json` only in an explicit release PR. Schema 1: mode existing-tag, version, publish=true, commit, tag_object, ci_run_id. For a new release alongside sources, mode current, version, publish=true and schema_version=1 are allowed; SHA and CI resolve after main acceptance, exact tag required. No extra fields. Do not change intent for ordinary microversions.

[Workflow](../.github/workflows/release-automation.yml) triggers only on main push changing intent. Gate waits for successful exact controller CI and verifies target; sign receives separate actions:write, finds/dispatches exact tag signer and never signs main. Publish uses separate contents:write token, compares signed ZIP to independent Git archive rebuild without executing target code, checks manifest and provenance, RU/EN notes, SHA-256, draft and final immutable publication. CLI SHA-256 pinned. Existing immutable Release is verified only; existing draft or ambiguous signing run is BLOCKED. Retry only the specific failure after checking actual state; never force or clobber.

## One-time setup

Try the built-in GITHUB_TOKEN for GET immutable-releases first. If GitHub denies it (Administration: Read), the owner creates a fine-grained PAT for TESSERA only, Administration: Read and mandatory Metadata: Read, no write permissions, limited expiration. In Settings → Environments create release-publish, Deployment branches and tags → Selected branches and tags → exactly one Branch main rule (no tag rules). Store only in Environment secret RELEASE_SETTINGS_READ_TOKEN, not Repository secrets; never in chat, files or command output. Controller checks the environment policy via API and uses the credential only for settings GET; writes use GITHUB_TOKEN. Missing secret or GET not proving enabled=true blocks publication before draft. Owner previously confirmed immutable setting; a fresh check is mandatory. Never change rulesets or security settings automatically. [Manual procedure](IMMUTABLE_RELEASE.en.md) remains valid.

Acceptance requires negative unit fixtures, controller PR/main CI, actual signing run and download, read-only immutable check, draft and final attestation. This does not certify other repositories or authorize native deployment. YAML presence alone does not establish a working workflow.
