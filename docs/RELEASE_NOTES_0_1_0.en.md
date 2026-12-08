# TESSERA 0.1.0 — first public library

[Русский — оригинал](RELEASE_NOTES_0_1_0.md) | **English — translation**

TESSERA brings together independent portable Agent Skills for manually supervised AI agents. Four skills: microversion management and Git tag verification; evidence-based audit; Git/GitHub/CI planning; read-only inventory and cleanup REVIEW planning. Python standard library, Git, MIT. No mandatory cloud service or paid API.

| Skill | Version |
| --- | --- |
| microversion-release | 0.0.12 |
| project-audit | 0.0.8 |
| repository-workflow | 0.0.6 |
| project-cleanup | 0.0.5 |

## Installation

Download the attested TESSERA-catalog-v0.1.0.zip specifically from [GitHub Release](https://github.com/Sashido01/TESSERA/releases/tag/v0.1.0); verify SHA-256, manifest and attestation according to [Trusted Build](TRUSTED_BUILD.en.md) and [Immutable Release](IMMUTABLE_RELEASE.en.md). Extract into a fresh empty directory; copy the whole skill folder to a supported project-local directory, explicitly invoke the skill and independently check results. Never overwrite existing skills. GitHub CLI even with --dir writes the user lockfile: dedicated test OS account/VM only. [Install](../UPDATE.en.md), [catalog](../CATALOG.json).

## Evidence and limitations

Skill baseline v0.0.133: 5e416257c1ae477da1ea6e0b701ad577b4b4fd17; CI 48159272514 attempt 2 SUCCESS, four exact pins; Linux 1276 PASS/3 SKIP, Windows 1267 PASS/12 SKIP. Exact trees unchanged in 0.1.0. Actual Codex P01–P04 observed on earlier 0.0.132; universal client acceptance not claimed. Not a sandbox, universal automatic activation system or enforcement system. Guarded Run/Stop, production update/rollback, profile isolation and actual deletion deferred. Never bypass fail-closed. Raw security policy FAIL, known residual risks described in [audit](RELEASE_AUDIT.en.md). VERSION alone does not establish publication: exact tag/main CI/attestation/immutable release are verified separately.
