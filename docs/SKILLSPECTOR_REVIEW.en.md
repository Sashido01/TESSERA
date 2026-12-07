# T12.02.02.03 — SkillSpector static review

[Русский — оригинал](SKILLSPECTOR_REVIEW.md) | **English — translation**

Selected [SkillSpector 2.13.6](https://github.com/NVIDIA/SkillSpector/releases/tag/v2.13.6), Apache-2.0, commit e2674da339b0bddc6e565d059c0577c6d9cd25da: the source pinned in SkillEvaluator 1.2.0 ci/requirements/skillspector.in. Newer 2.13.7 is not adopted automatically. Official wheel SHA-256 e7b46c55e726405b2a068d375d1ee8e799e15d86f3fc05f84feb5ba962198b15. Transitive dependencies are exported from immutable upstream uv.lock using already-pinned uv in offline/frozen mode; install only wheels with --require-hashes in a separate environment. No extras, Tier 2/3, API keys or agent clients required. The base package contains LLM client libraries even in static mode: a separate supply-chain and installation-size concern, not authorization for model calls.

Direct scan contract: temporary snapshot of each skill, explicit --no-llm, JSON in private temporary directory, version/no-inference validation, actual components and sizes, completeness and rule IDs, snapshot immutability. Synthetic clean and P1-negative fixtures are never loaded into an agent. No shipped baseline, transitive scan or inspect-dependencies. Only aggregates in logs, no raw lines or paths. Environment isolation is not a network sandbox. Partial coverage and caveats are retained as such, not evidence of skill security; execution failure and inconsistent reports block CI.

Run: `python tools/check_skillspector_review.py --repo . --cli <path-to-skillspector>`.

[CI 45370414762](https://github.com/Sashido01/TESSERA/actions/runs/45370414762) PASS: 454+19 tests; 16/16 files, 100% coverage, complete_with_caveats (4 reference_missing), risk 78/100 HIGH, exit 1 (threshold 50 exceeded), 12 findings (10 MEDIUM, 2 HIGH), zero suppressions, both synthetic fixtures PASS, 13.32 s. T12.02.02.03 COMPLETE within direct static execution scope; findings and full NVIDIA security acceptance remain open.


## Finding inventory

| Rule | Severity | Count |
| --- | --- | ---: |
| AE4 | MEDIUM | 6 |
| AST4 | MEDIUM | 3 |
| LP3 | MEDIUM | 1 |
| MP3 | HIGH | 1 |
| RA1 | HIGH | 1 |

The pinned upstream CLI exits 1 if the risk score exceeds 50 even when execution is successful. The first CI interpreted this as an execution failure. The corrected wrapper distinguishes the documented risk exit from execution errors (exit 2) and checks agreement with the score. Findings are advisory, not confirmed vulnerabilities. Four missing references require portability review. No LLM calls are requested or reported; network isolation remains NOT_IMPLEMENTED.

## Reported HIGH/CRITICAL occurrence coordinates — candidate

Pinned [Finding model 2.13.7](https://github.com/NVIDIA/SkillSpector/blob/v2.13.7/src/skillspector/models.py) serializes occurrences as a list with file/start_line/end_line; an empty internal list gets the primary location. A finding can group multiple occurrences. Bounded high_occurrence_locations emits only approved observed component inventory paths, checked numeric coordinates, severity and rule; no snippets, raw URLs, fingerprints, messages, provenance or arbitrary metadata. Separately count missing groups, reported occurrences, unresolved and omitted; limit 1000 rows, remaining counted as omitted. Not proof of completeness of internal deduplication, not automated triage, no findings/score/suppression changes. Two regression methods; live CI required. G09: review each reported HIGH/CRITICAL occurrence against exact Git snapshot, never accept safety based on primary location alone.

## 4 December 2026 — G09 review, v0.0.116

Exact commit `907cc16a3c5aa0943ae54a91c554431d86ebb70e`, [main CI 47313244713](https://github.com/Sashido01/TESSERA/actions/runs/47313244713), catalog job 144973678232. SkillSpector 2.13.7, direct coverage 26/26, 35/35, 24/24, 30/30 files, 100%; integrated execution PASS; raw policy FAIL for all four skills. 20 HIGH (6+1+11+2), 0 CRITICAL findings; aggregate CRITICAL severity is not a CRITICAL finding. No suppression. All 20 reported coordinates, including repeated occurrences, were checked against this exact commit.

| Skill / rule | Coordinates (count) | Specific-match review |
| --- | --- | --- |
| Microversion / AR3 | references/INTEGRATION.en.md:57; scripts/completion_gate.py:218 (2) | Negative safety directions, not permission to bypass policy; external Stop marker needs trusted configuration. |
| Microversion / E2 | scripts/completion_gate.py:65; scripts/release_tag.py:131 (2) | Name enumeration for rejection/classification; COUNT and KEY read separately, never VALUE. Actual wrapper provenance/policy open. |
| Microversion / YR4 | references/INTEGRATION.en.md:57; scripts/completion_gate.py:34 (2) | UNRESOLVED: generic YARA ID covers multiple signatures; exact signature not identified. Reproduce with pinned scanner. |
| Audit / E2 | tests/test_git_inspector.py:24 (1) | Names-only guard rejects before disposable fixture. |
| Cleanup / AR3 | references/CLEANUP_PLAN.en.md:23 (1) | Prohibits bypass and limits scope; no authorization. |
| Cleanup / E2 | tests/test_cleanup_plan.py:33 (1) | Names-only guard before fixture. |
| Cleanup / PE3 | scripts/inventory.py:21 ×2, :86; tests/test_inventory.py:50, :55 ×3, :56 ×2 (9) | Protected-name constants and synthetic fixture literals; category compares names; test forbids open/Path.open/os.open. No evidence of secret reads in these matches; metadata traversal and races separate. |
| Workflow / E2 | tests/test_github_preflight.py:402; tests/test_worktree_inventory.py:30 (2) | Names-only guards before disposable fixtures; actual Git transport/authority separate. |

Totals AR3=3, E2=6, PE3=9, YR4=2. Contextual explanations for 18 matches are not automatic exclusions, severity reductions or risk closure. Two YR4 matches require exact signature identification. G09 PARTIAL; review YR4, advisory applicability, TOCTOU and resource bounds separately. Client gate #81 OPEN.

## YR4 clarification — candidate 0.0.118

Comparing the two findings with pinned [agent_skills.yar v2.13.7](https://github.com/NVIDIA/SkillSpector/blob/v2.13.7/src/skillspector/yara_rules/agent_skills.yar) (blob bd9f0064fdfb9906824a98419c43c334a86540b4) points to agent_skill_prompt_injection_hidden_instructions. INTEGRATION.en.md matches model context and a negative direction preserving policy (line 57); completion_gate.py matches the LLM substring in fullmatch (line 34) and the negative direction (line 218). This is source-level condition checking, not an actual YARA rerun.

For confirmation by the pinned scanner, yara_signature on HIGH/CRITICAL occurrences with ID YR4 contains only the fixed reviewed signature identifier for an exact match of the public explanation, or UNRESOLVED. Format checked against [static_yara](https://github.com/NVIDIA/SkillSpector/blob/v2.13.7/src/skillspector/nodes/analyzers/static_yara.py), [Finding.to_dict](https://github.com/NVIDIA/SkillSpector/blob/v2.13.7/src/skillspector/models.py) and [deduplicate](https://github.com/NVIDIA/SkillSpector/blob/v2.13.7/src/skillspector/nodes/deduplicate.py). No raw messages, arbitrary identifiers or snippets are exported. Limits, findings, severity, score and suppression remain unchanged. Added a regression test for exact matching and refusal of unknown formats. Actual host/container CI pending; G09 PARTIAL.

## Report contract fix — candidate 0.0.119

In [CI 47625445506](https://github.com/Sashido01/TESSERA/actions/runs/47625445506) for v0.0.118 both YR4 findings remained UNRESOLVED; 20 HIGH, 0 CRITICAL, raw policy FAIL for all four skills. The identification defect is explained by pinned [static_runner.py](https://github.com/NVIDIA/SkillSpector/blob/v2.13.7/src/skillspector/nodes/analyzers/static_runner.py): it copies `AnalyzerFinding.message` into `Finding.pattern` and separately populates `explanation` from the generic rule ID description. `Finding.to_dict` retains both fields. Match only the exact public pattern, without an explanation fallback or raw text output. The actual scanner must identify the signature in an inert negative fixture never loaded into an agent. Rules, scores and suppressions are unchanged. CI and actual identification of the two original findings are pending; G09 PARTIAL.

## Confirmed YR4 identification

[PR CI 47772235134](https://github.com/Sashido01/TESSERA/actions/runs/47772235134), catalog job 146471159995, head 73c5e177a35a9a49479941b047291c4d154c1399: the actual scanner identified both YR4 occurrences as agent_skill_prompt_injection_hidden_instructions. Review of unchanged INTEGRATION.en.md line 57 and completion_gate.py lines 34/218: prohibition of policy bypass, not permission to bypass; contextual match of the fullmatch name. 20 HIGH = 3 AR3 + 6 E2 + 9 PE3 + 2 YR4; 0 CRITICAL; raw FAIL of all four without suppressions. All twenty are attributed and reviewed in context, not proof of safe execution. Main v0.0.119 CI 47774351233 6/6 PASS; tag d0f49ae851f32032678e8056d7dfcd0e52901429 → c8208418656a6ecb9c116568d6808107bbb7009d. G09 remains PARTIAL: advisory/TOCTOU/resources and client context.
