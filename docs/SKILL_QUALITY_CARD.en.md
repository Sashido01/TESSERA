# ADR: skill quality card (R02.1)

[Русский — оригинал](SKILL_QUALITY_CARD.md) | **English — translation**

Status: candidate. Microversion Release is the first prototype; the contract applies to one explicitly selected exact skill. Not a new Agent Skills format, installer or mandatory enforcement policy.

## Decision

Reuse [CATALOG.json](../CATALOG.json), the read-only resolver `tools/catalog_index.py` and [Evidence Core](../skills/project-audit/references/EVIDENCE_CORE.en.md). Keep the card outside the skill tree, do not change strict CATALOG v1 or duplicate release provenance. Input: saved exact-resolution receipt for one explicitly selected skill, independently specified expected catalog version, skill ID and skill version, SHA-256 of a separately retained context manifest. The manifest records actual client/model/harness versions, OS, settings, scenarios, criteria, tools and budget applicable to observations. Do not mix incomparable contexts. The manifest and raw log are not copied into the card.

`tools/skill_quality_card.py` checks pin shape consistency, binding complete catalog ref/tag object/commit and skill id/path/version/ref/tag object/commit/tree to the context digest. SHA-256 of canonical JSON of that structure and schema_version is the snapshot fingerprint. Any field change creates a different identity. This is not cryptographic proof of authenticity: the saved resolution and digest are caller-provided, API/source authenticity, content and actual environment are not verified. Obtain live exact resolution through the existing resolver; no loaded JSON authorizes installation or execution.

## Procedure

1. Obtain exact resolution with existing `catalog_index.py resolve`, explicitly specifying catalog version, one `--skill` and trusted gh. Store the result outside the public repository.
2. Pass this JSON to `python tools/skill_quality_card.py --resolution <resolution.json> --skill microversion-release --skill-version 0.0.13 --catalog-version 0.1.4 --context-sha256 <64-hex>`. Output contains subject, snapshot_id, snapshot_fingerprint and criteria_template, not a PASS claim.
3. Prepare an Evidence Core v1 register with that ID/fingerprint and actual UTC as_of. For each scope in the template, include all associated records (or an empty list). Do not convert a historical/external report into a CHECK of the current context. Keep exact CI SHA/run ID and limitations in register source/limitations; do not include secrets.
4. Repeat the command with `--register <register.json>`. The program does not write files, access the network or run checks. Exit 0 means a valid report, exit 2 invalid input. All records must be attached to their own scope, including negative records; unknown scopes, missing criteria, incorrect pins and mismatched snapshot block the report.

## Levels

structure, integrity, provenance, security, deterministic_tests, installation, discovery, explicit_use, auto_use, execution, behavior, enforcement, compatibility, performance, regression — fifteen distinct criteria. They are not interchangeable: ZIP attestation does not establish individual skill quality, and discovery does not prove use. Define one precise criterion and verifiable procedure per area; later decompose complex criteria without assigning an overall PASS. Empty evidence_ids yield NOT_VERIFIED. Evidence Core retains STALE, CONFLICTING, FAIL_RECORDED, PASS_RECORDED and NOT_VERIFIED; PASS_RECORDED is a record, not proof of truth. The card always leaves source authenticity, context, implementation/readiness and pin authenticity unverified. Do not calculate readiness percentage from record counts.

## Acceptance and boundaries

Synthetic regressions: mismatched pin, expected catalog or skill version/ID, canonical resolver output using a synthetic API, changed tree/context, incomplete criteria, omitted negative result, conflict, stale/indirect/missing evidence. Actual acceptance requires exact candidate CI, a separate live resolver and a register of verified observations for the first skill. Do not treat an example or exit 0 as evidence of actual execution. Changes to CATALOG, independent pins, release intent and permissions are outside this stage. No new dependencies.

The experimental tool is available from the source tree, not included in the distributable catalog ZIP. The current prototype introduces neither a mandatory quality-card gate nor authentication of supplied evidence.

## Live Windows CI pilot (candidate)

The existing `check_official_catalog_pins.py` adds an isolated R02.1 pilot. Fixed catalog v0.1.4, Microversion Release v0.0.13: exact tag objects, commits and tree are independently checked against GitHub API and local hosted-runner Git objects. Compare Git export, raw API download, fresh pinned gh installation, listing, lockfile and permitted frontmatter transformation. No new workflow, token, external dependency or owner profile required. Skill code is not executed.

Context includes platform, Python/gh versions, run ID/attempt and exact checkout. Existing GH_CATALOG_PINS_PASS aggregate JSON retains context, resolution, register, stage proof and card, without raw CLI logs or token. Only integrity and installation become PASS_RECORDED after live checks; the remaining 13 are NOT_VERIFIED. Source authenticity, readiness and client activation are not certified by the card. Four offline regressions; actual live CI required. Never substitute floating main for the historical catalog.

Integration baseline for 0.1.6: main v0.1.5, CI 48535481078 (6/6 PASS), annotated tag matches e5c7e97d32fb281a64afee304dec531a8e9cf7fe. Last baseline Windows job from job start to GH_CATALOG_PINS_PASS took about 501 s (11:27:04–11:35:25 UTC); limit 600 s. This is not a measurement of the new pilot. Retain the time limit and coverage; diagnose the exact failed step, never accept a partial result.

## First live result and platform-scope correction (PR #154)

CI 48538672817, exact PR head ff049d65cd599009e1d83fc8d101af18477d3476, merge checkout 3806d18b1c62ccbaa57395264d7b829ff1d659de. Windows job 149124693350 SUCCESS: gh 2.106.1, Python 3.14.10; microversion-release 0.0.13 card: integrity/installation PASS_RECORDED, remaining 13 NOT_VERIFIED, readiness NOT_VERIFIED. Register SHA-256 7d6b4314cb03b6634873500f53beb1dd69e6fafef00c91b657347a1eb04eef72; snapshot 0a5419ad2db70522f65c1e48a0f674532fce1eccec5189094024b1c2afd1f523. Evidence of that first candidate and Windows only, not the new SHA. Full PR CI FAIL: Linux catalog job 149124693339 ended in QUALITY_PILOT_CONTEXT in shared accept_catalog called by check_official_skill_update.py. Cause: incorrect platform == win32 predicate; the shared driver also runs on Linux. Accept only win32/linux, installation limitation now names the actual platform. Context hashes distinguish platforms; do not transfer PASS between them. Two additional offline regressions. All checks retained; both live results required for the new candidate.
