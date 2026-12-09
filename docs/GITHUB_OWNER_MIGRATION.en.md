# GitHub owner rename audit — 9 December 2026

[Русский — основной язык](GITHUB_OWNER_MIGRATION.md) | **English — translation**

## Scope and baseline

Canonical repository: [TalonSQU/TESSERA](https://github.com/TalonSQU/TESSERA), unchanged ID 1469133234, owner ID 230237372. GitHub API confirmed write access. Baseline main: 865086dbb30154594fd32ec034624ed32d8f82af, VERSION 0.1.0; annotated v0.1.0 tag object cb437340e94f10eb491d218d2e83e23e3c4707c9. Main CI 48171283144 SUCCESS; GitHub Releases list empty. Working branch: existing [PR #147](https://github.com/TalonSQU/TESSERA/pull/147), version 0.1.1.

## Evidence

- Baseline main inventory: 381 blobs, 24 directories, untruncated Git tree.
- Candidate CI [48274251713](https://github.com/TalonSQU/TESSERA/actions/runs/48274251713), job 148199741095, read all 390 tracked files (including the diagnostic test) and found the former name in 66 files. File paths and line numbers recorded as OWNER_MIGRATION_AUDIT. Catalog suite: 978 tests, 2 FAIL, 2 ERROR, 3 SKIP; four regressions tied to GH_METADATA_MISMATCH. Initial diagnosis, not a final PASS.
- Corrected canonical URLs, CI guards and static tests, catalog metadata, historical CI profile, test fixtures, RU/EN instructions and links. Historical index through 0.1.0 is accepted only as versioned data; network requests use the new name.
- Documentation changes receive independent Microversion Release 0.0.13 and Project Audit 0.0.9 versions. Old trees and tags are unchanged; new pins require exact main CI and tag creation. Other skills unchanged.
- Original copyright attribution, historical publication record and exact legacy fixture preserved. The test allows only specific historical contexts and rejects new active references to the former name.

## Blockers and further acceptance

Candidate PARTIAL until full CI and integration. VERSION and a PR are not proof of release. The v0.1.0 signing workflow contains the former owner guard; a change on main cannot change it. Without a verified compatible prior attestation, publication of 0.1.0 is BLOCKED. The initial release intent was removed from the PR so migration does not trigger a known incompatible publication. On 9 December 2026 after full PASS CI 48276486373, issue #148 was registered: explicit new 0.1.1 intent, separate release notes, and repeat exact CI. Never move the old tag or bypass provenance checks.

Local Windows checkout is inaccessible via GitHub API; origin and local Git identity need independent verification. No local files, user profile, history or GitHub security settings were modified. Final PASS requires full candidate CI, merge, main CI, new annotated tags and repeat link verification.
