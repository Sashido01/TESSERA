# Unified GitHub project release standard

[Русский — оригинал](RELEASE_AUTOMATION_STANDARD.md) | **English — translation**

Status: owner approved the standard on 2026-12-09; TESSERA reference implementation is under acceptance. Applies to all owner projects hosted on GitHub, adapted to each stack and release product. This does not mean every repository already has the workflow.

## Mandatory contract

1. **Explicit release decision.** A verified release intent change in a protected PR, not arbitrary issue/comment text, any push or any tag. Microversions without publication intent remain tags only. Bind a current release to accepted post-merge HEAD and exact tag; bind an earlier release to explicit SHA, tag object and CI run.
2. **Acceptance.** Exact main SHA, workflow identity, push event, required jobs, latest outcome, annotated tag and VERSION match. Refuse missing or ambiguous evidence, changed main/ref or unverified environment. Never weaken branch/tag protection or scanners.
3. **Build.** Separate job/workflow on the verified tag; project-specific build matrix and artifacts. Pinned actions/dependencies, SHA-256, reproducibility where the project supports it, manifest and attestation of exact source-ref/commit and signer. Never execute PR artifacts in a privileged workflow.
4. **Privilege separation.** Read-only gate; actions:write for dispatch only; signing id-token/attestations:write without contents:write; publisher contents:write only where necessary and attestations/actions:read. Built-in GITHUB_TOKEN for writes. Administration: Read for immutable settings GET separately, minimally, one repository and expiry, no write privileges. Prefer a dedicated GitHub App installed only on the particular repository; a one-hour Administration: Read installation token is revoked post-job and used only for settings GET. Store its private key as an Environment secret with main as its only allowed branch; verify the policy before passing the key and again before writes. Do not default to a shared multi-repository key. If App mode is selected, token failure blocks without fallback. A separate read-only credential probe after setup does not establish publication acceptance. Never put secrets in chat or Git. Security settings changes require separate owner approval.
5. **Publication.** Check immutability before draft and before publish. Verify exact artifact IDs/bytes, signature, SHA-256 and bilingual notes; download and verify draft independently. Publish only exact draft; confirm immutable=true, release attestation and verify-asset for every approved file, then download and confirm bytes. Never modify published tags/immutable releases; an exact repeat is read-only verification, collision or leftover draft is BLOCKED pending independent review.
6. **Evidence.** Record tag object, source SHA, CI/run/attempt, signer, digest, manifest, release/asset IDs, immutable check and publication outcome. READY/IN_PROGRESS/WAITING/REVIEW/BLOCKED/DEFERRED/DONE are task statuses; RELEASED requires evidence, not VERSION.
7. **Safe execution.** Protected main, one release writer, repository concurrency, no arbitrary shell from inputs, force-push, disabled tests or automatic removal/overwrite. Never substitute a self-signed local file for GitHub attestation. Local Codex only for necessary native checks.

## Project adapters

- TESSERA: deterministic skill ZIP, exact pins, Windows/Linux checks; [runbook](RELEASE_AUTOMATION.en.md).
- Native applications: signed/attested binary distribution and exact native trials; build does not authorize production deployment.
- Web projects: verified source/build artifact, separate deployment gate and production smoke; no automatic VPS, firewall, DNS or secret changes.
- Local-only projects: apply the same local acceptance contract; GitHub publication NOT_APPLICABLE until owner establishes a repository. Never create repositories or publish private projects without separate approval.

## Rollout

TESSERA first: negative tests, exact PR/main CI, actual signing and immutable release. Then one repository at a time through separate PRs with its own version, build, security and permission rules. Do not blindly copy TESSERA workflow names, paths or IDs or transfer evidence across projects. A shared reusable workflow requires an exact reviewed SHA, minimal secret forwarding and separate caller/adapter acceptance. Stricter project gates prevail.
