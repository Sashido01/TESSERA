# ADR: paired Skill Lift evaluation (R02.2)

[Русский — оригинал](SKILL_LIFT.md) | **English — translation**

Status: candidate. Extends the [quality card](SKILL_QUALITY_CARD.en.md) and [AGENT_PILOT](AGENT_PILOT.en.md). Not a new model evaluator, agent runtime or replacement for independent checks.

## Experiment

Before execution retain a separate exact skill manifest (catalog/tag/commit/skill tree), common context (actual model/version, harness, OS, policy, settings, available tools, permissions, budget, memory state), original fixtures and independent rubrics. No floating main. Same task, fixture, rubric and context per pair: control without skill, intervention with the single exact skill. Independent fresh sessions and disposable copies, balanced predeclared order, no transfer of answers or state across arms. Do not change model/limits for one arm. Initial P02/P03 set: unfinished .99, completed .107, missing tag, wrong tag SHA, policy conflict, irrelevant task. Score actual fixture state, not just text; never require tag/commit creation without authorization. Separate correctness, activation, execution, enforcement and performance. Invocation only by an observed event, never infer activation from a correct answer. Test implicit/no-skill separately; one experiment is not evidence for all clients. Holdout is a separate predeclared plan; do not reuse pilot as independent evaluation.

## Read-only contract

`tools/skill_lift.py --plan <plan.json> --results <results.json>` reads two v1 JSON inputs, does not execute a model, access the network or modify files. Plan: schema_version, subject_sha256 (digest of retained exact pin manifest), context_sha256 (digest of common context), cohort (pilot or holdout), pairs (1–500; id, fixture_sha256, rubric_sha256, first_arm: without/with). Results: schema_version, plan_sha256 (SHA-256 of canonical plan JSON), trials: pair_id, arm, fixture_sha256, rubric_sha256, context_sha256, session_id, result, activation, evidence_ref. Unique session_id and exactly one record per arm per pair; incomplete reports allowed. Result PASS/FAIL/BLOCKED/TIMEOUT/NOT_RUN; activation OBSERVED/NOT_OBSERVED/NOT_VERIFIED. Evidence_ref is a reference or ID of independently retained scoring evidence, not a secret/raw transcript. All digests are 64 lowercase hex. Canonical JSON: sorted keys, compact separators, ASCII escapes, no NaN.

Calculate lift only when every planned pair has both PASS/FAIL outcomes and no observed target-skill activation in the control. Never silently exclude missing, blocked or timed-out trials to inflate the metric: lift=null until a complete comparable set. Retain raw counts, activation and the four paired outcomes (both PASS, with only, without only, both FAIL). Lift pp = 100*(PASS_with − PASS_without)/N, N is all predeclared pairs; exact numerator/denominator output permits negative values. Do not combine pilot and holdout. Exit 0 means a valid report (including incomplete), exit 2 invalid input. NOT_VERIFIED activation does not block arithmetic for complete outcomes but does not establish use.

## Boundaries

Matching digests and supplied session IDs do not authenticate contents, model identity, order, isolation or actual execution. No observed activation does not prove absence. Verification of original logs, independent scoring, completeness, arm assignment, repeats and available time/cost metrics remains separate. Do not infer statistical significance, cost or performance from missing data. No aggregate PASS or automatic promotion into a quality card. Synthetic regressions are not agent results; a permitted actual model/harness route without new paid APIs is required. Source-only tool, not in the ZIP and no skill/pin changes.
