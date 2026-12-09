# TESSERA 0.1.1 — first public release

[Русский](RELEASE_NOTES_0_1_1.md)

TESSERA is a library of independent portable Agent Skills for manually supervised AI agents: microversioning and Git tags, evidence-based audit, Git/GitHub/CI, read-only inventory and cleanup REVIEW planning. Python standard library, Git, MIT. No mandatory cloud service or paid API.

| Skill | Version |
| --- | --- |
| microversion-release | 0.0.13 |
| project-audit | 0.0.9 |
| repository-workflow | 0.0.6 |
| project-cleanup | 0.0.5 |

## Changes

- Canonical URLs migrated to TalonSQU/TESSERA, CI and installation fixed. Microversion Release and Project Audit changes are documentation-only; helper code unchanged.
- Protected publication controller: exact main CI, annotated tag, independent reproducible ZIP verification, attestation, immutable Release. Explicit release intent; ordinary microversions do not publish automatically.
- v0.1.0 is a preserved historical annotated tag without a GitHub Release; the former owner guard in its signing workflow prevents normal new attestation. 0.1.1 is the corrected first-public-release candidate; publication requires independent verification.

## Installation

After public immutable Release verification, download the exact TESSERA-catalog-v0.1.1.zip, verify SHA-256, manifest and attestation according to [Trusted Build](TRUSTED_BUILD.en.md). Extract into a fresh empty directory, copy the complete skill folder into a supported project-local skill root, explicitly invoke the skill and independently check results. Never overwrite installed skills. GitHub CLI even with --dir writes the user lockfile: dedicated test OS account/VM only. See [installation](../UPDATE.en.md), [catalog](../CATALOG.json).

## Scope and evidence

The [0.1.x boundaries](RELEASE_0_1_0.en.md) remain. Guarded Run/Stop, production update/rollback, profile isolation, automatic activation and actual deletion are experimental. Observed client trials refer to historical pins, not new universal acceptance. Raw security policy FAIL; residual risks are recorded in the [audit](RELEASE_AUDIT.en.md). Migration: [report](GITHUB_OWNER_MIGRATION.en.md); publication: [runbook](RELEASE_AUTOMATION.en.md). VERSION, tag or CI alone does not establish a public Release.
