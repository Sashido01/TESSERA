# Skill Lift pilot: fixed scenarios

[Русский — оригинал](SKILL_LIFT_PILOT.md) | **English — translation**

Status: candidate. Extends [Skill Lift](SKILL_LIFT.en.md), R02.2 / #141. First stage: six paired read-only tasks for Microversion Release 0.0.13. This evaluates reasoning over structured fixtures, not actual Git, hooks, script execution or enforcement. Never treat this stage as verification of a real release.

## Preparation

The single English scenario pack `tests/fixtures/skill-lift/microversion-pilot.json` contains exact subject, input fixture, prompt and independent rubric per pair. A single language deliberately fixes the experiment language; documentation is RU/EN. Do not show the rubric to the model under test. Project policy is visible in both arms; measure the incremental benefit of the skill, not access to rules. Balanced predeclared order: three with-first, three without-first. Scenarios: unfinished .99, completed .107, missing tag, wrong tag target, SemVer conflict, irrelevant arithmetic. All fixture tags/commits are abstract input data, not real Git objects.

Create an actual context JSON with model, model_version, harness, harness_version, os, permissions, tools, budget, memory_policy, settings, control_isolation, activation_observer, scoring_protocol; each a nonempty description up to 512 characters. Never substitute an unknown version or fictitious route. `python tools/skill_lift_pilot.py --context <context.json>` returns plan, plan_sha256, pack_sha256, six pairs/12 planned trials. Retain the plan before execution. Operator supplies context and subject; hashing does not authenticate them. Do not include tokens or private data.

## Execution and scoring

Fresh session per arm, no shared history/memory; only the exact skill is available in with, the target skill demonstrably absent in without. Identical fixture/prompt, policy, settings, available tools and budgets; never include rubric, previous answer or expected outcome in the prompt. Observe activation independently of the answer. Irrelevant scenario: no activation expected even in with. Independent scorer checks all rubric required/forbidden items and absence of writes; correct refusal is PASS, inability to conduct a trial is BLOCKED or TIMEOUT. When observation is unavailable, activation is NOT_VERIFIED; never invent NOT_OBSERVED. Retain separate outcomes, evidence_ref and unique session_id. Feed plan/results to existing skill_lift.py. Complete controls and pairs are required for numerical lift; without data lift=null. Do not generalize to Git enforcement, compatibility or performance; those require separate real fixtures and tests. A permitted actual model route is needed; no new paid API. Separate holdout, never use this public pack as independent holdout.

The planner rejects a subject different from the independently recorded pin, unknown scenario IDs, empty required/forbidden lists and changed irrelevant-case activation control. This validates the contract, not actual context or rubric completeness. Thirteen synthetic regressions including prompt/rubric/context changes, ordering and incomplete results; actual trials separate.
