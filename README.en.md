# TESSERA

[Русский — оригинал](README.md) | **English — translation**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Sashido01/Sashido01/5a14d0c06cb521ee8b1f6b3025f6df5028301068/assets/projects/tessera-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/Sashido01/Sashido01/5a14d0c06cb521ee8b1f6b3025f6df5028301068/assets/projects/tessera-light.svg">
  <img src="https://raw.githubusercontent.com/Sashido01/Sashido01/5a14d0c06cb521ee8b1f6b3025f6df5028301068/assets/projects/tessera-dark.svg" alt="TESSERA — Agent Skills / Git / CI" width="100%">
</picture>

**A library of independent skills for AI agents.** Version projects, verify evidence, plan work and control repository growth. Portable [Agent Skills](https://agentskills.io/), Python standard library and Git; no mandatory paid API or orchestration service.

[Install](UPDATE.en.md) · [Catalog](CATALOG.json) · [Architecture](docs/ARCHITECTURE.en.md) · [Support boundaries](docs/RELEASE_0_1_0.en.md) · [Security](SECURITY.en.md)

**Status:** preparing the first public release 0.1.0. Current source version: [VERSION](VERSION). Verified baseline v0.0.132: main CI 48112741493, 6/6 PASS. Do not treat 0.1.0 as published until the GitHub Release and attested ZIP are verified.

## 01 / Skill catalog

| Skill | Purpose | Verified pin and support |
| --- | --- | --- |
| [Microversion Release](skills/microversion-release/README.en.md) | Microversions, mandatory annotated release tags, portable use across agents | 0.0.11 — verified pin; manual microversioning and tag checks |
| [Project Audit](skills/project-audit/README.en.md) | Evidence-based audit and metadata/Git inspection | 0.0.7 — verified pin; evidence-based audit, no automatic fixes |
| [Repository Workflow](skills/repository-workflow/README.en.md) | Local Git and GitHub, independent tasks, CI, integration and technical debt | 0.0.5 — verified pin; advisory planning and Git workflow |
| [Project Cleanup](skills/project-cleanup/README.en.md) | Inventory, safe local/GitHub cleanup, growth control | 0.0.4 — verified pin; read-only inventory and REVIEW plan |

The table records verified snapshot v0.0.132; [exact pins](docs/AGENT_PILOT.en.md). Unmerged branch versions are not published pins.

## 02 / Quick start

1. Select skills from [CATALOG.json](CATALOG.json) at an exact verified tag; never use floating main.
2. Read the selected README and SKILL.md; place the **whole directory** in a new empty project skill directory. [Install and update](UPDATE.en.md). Never overwrite existing skills.
3. Open a fresh compatible agent session and explicitly request the skill. Independently verify project scope and results. Codex CLI at 0.0.132 showed discovery of four skills and P01–P04; full automatic activation remains unverified.
4. Git operations and file writes require a trusted environment and separate owner authorization; stop on unknown Git context.

Standalone calculator example, no writes:

```bash
python skills/microversion-release/scripts/next_version.py 0.0.99 --mode work
python skills/microversion-release/scripts/next_version.py 0.0.100 --mode release
```

Results: `0.0.100` and `0.1.0`. Calculating a number does not prove a release.

## 03 / First release boundaries

0.1.0 is a catalog of portable instructions and verifiable local helpers for trusted projects with manual oversight. NOT an enforcement system, sandbox, automatic update manager or universal agent. Guarded Run, Stop hooks, automatic activation, profile isolation, production update/rollback and actual cleanup remain experimental; do not enable them in production profiles. Claude Code/Hermes/Harness are not claimed as fully accepted. [Trial matrix](docs/AGENT_PILOT.en.md) · [Release criteria](docs/RELEASE_0_1_0.en.md).

## 04 / Evidence and verification

Linux/Python 3.13 and Windows/Python 3.14 are verified CI environments, not certification of every OS or client. For maintainers from a trusted checkout:

```bash
python tools/validate_skills.py
python tools/check_public_paths.py
python tools/check_translations.py
python tools/check_repository_version.py
python -m unittest discover -s tests -v
python tools/run_skill_tests.py
```

[Reproducible ZIP and attestation](docs/TRUSTED_BUILD.en.md) · [Verify ZIP contents](docs/CATALOG_VERIFICATION.en.md) · [CI and GitHub protection](docs/GITHUB_SECURITY.en.md) · [Changelog](CHANGELOG.en.md).

Historical signed ZIP v0.0.21 was independently verified; evidence does not transfer to a new package. Raw Tier 1 policy does not pass: findings are not suppressed and limits are documented in the [security review](docs/SKILLSPECTOR_REVIEW.en.md). Checks are not a guarantee of no vulnerabilities.

## 05 / Development and contribution

[Documentation](docs/INDEX.en.md) · [Roadmap](docs/ROADMAP.en.md) · [Development rules](AGENTS.en.md) · [Contributing](CONTRIBUTING.en.md) · [Report a security issue](SECURITY.en.md).

Catalog and skills have independent versions; annotated tags are created only after mandatory CI. Never move published tags. Russian is canonical, English translation synchronized.

MIT · [License](LICENSE) · [Developer profile](https://github.com/Sashido01)
