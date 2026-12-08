# First release file-by-file audit

[Русский — оригинал](RELEASE_AUDIT.md) | **English — translation**

## Pre-change snapshot

Verified main v0.0.132 (6ca0673fe7929b58ee33fdb2b2502db8169edf66), CI 48112741493 SUCCESS. Intermediate PR #144 head 91293f916946071c730ab38f4e2f23e9f821e2a0 contained 372 blob files, 3,409,885 bytes per Git Trees API, truncated=false. This is metadata inventory, not semantic review of every file.

Findings: stale skill README versions, ambiguous integration readiness claims, former scope conflicting with owner decision, two history scan failures. Documentation and instructions corrected, helper runtime code unchanged. Host timeout raised from 480 to 660 s, job from 20 to 25 minutes; coverage and required checks retained.

## Reproducible verification

`python tools/check_release_inventory.py --repo .` in a trusted checkout reads exact HEAD through Git, verifies every blob OID/size, validates UTF-8, Python AST, JSON; Markdown basic relative inline links checked excluding fenced examples, external URLs and anchors. CI emits AUDIT_FILE per path and AUDIT_SUMMARY with exact commit. Link REVIEW needs manual triage; syntax/identity FAIL blocks CI. Does not execute file contents or write to the repository. Not a substitute for semantic/code review, YAML/Actions audit, scanners or tests. External links not checked by this method.

## Boundaries and remaining checks

- Root documents, catalog, versions, licenses, language pairs, four skill entrypoints, examples and limitations: substantive review of current release.
- Helper code and tests: unchanged runtime scripts retain exact-pin CI evidence only for verified trees; new trees need their own CI. All previous mandatory checks remain.
- G09: 23 HIGH, 0 CRITICAL occurrences at v0.0.132; [SkillSpector](SKILLSPECTOR_REVIEW.en.md), [Tier 1](NVIDIA_TIER1.en.md), [advisories](DEPENDENCY_REVIEW.en.md), [Gitleaks](GITLEAKS_REVIEW.en.md). Raw policy FAIL must not be reported as pass; residual risk of claimed operations needs justification before release.
- Publication: exact tags/trees, CI, attested ZIP, independent verification and immutable release. Native automation deferred without assigning PASS.

Pre-release audit status PARTIAL: new-head full file-by-file CI and link triage pending. Version 0.1.0 not published.
