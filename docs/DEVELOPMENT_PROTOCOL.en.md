# Development continuation protocol

[Русский — оригинал](DEVELOPMENT_PROTOCOL.md) | **English — translation**

## Scope and priority
TESSERA is a skill catalog, not a desktop product. The goal is verifiable portable skills, safe distribution, actual client acceptance and 0.1.0 within approved scope. [Mandatory gates](AGENT_GATES.en.md) remain. This protocol adapts the universal standard without changing publication policy or expanding the release.

## Algorithm First
For formalizable work prefer Git/gh, existing Release Core, skill scripts, tests and CI. AI handles acceptance criteria, semantic analysis, unknown root causes, architecture choices and creative work. A new algorithm needs explicit inputs/outputs, boundaries, error handling, invariants, negative tests and measurable benefit. Avoid duplicating an existing contract.

## Cycle and queue
The single task source is the [ROADMAP](ROADMAP.en.md) and related Issues; a snapshot is derived, not a new registry. Reconcile completed checks, main and tags first; priority: infrastructure/blocking defects, Microversion Release, Project Audit, Repository Workflow, Project Cleanup, then bounded research. Record ID, goal, acceptance, dependencies, scope/resources, branch/worktree, owner, check and next action. Use existing [TASKS](../skills/repository-workflow/references/TASKS.en.md) statuses, not a second vocabulary. Default to one AI and two active write streams; one integration slot. Independent tests/CI can run concurrently; isolate writes and shared resources. Return to completed checks at safe boundaries. Do not invent busywork.

```bash
python tools/plan_work.py --tasks <task-snapshot.json>
```

The catalog adapter uses the existing read-only planner and limits **new** write streams considering already held tasks. Change `--max-active` only with justification. CI_FAILED already holds a slot and can resume; read-only does not consume one. The result is conservative: filtering after selection may leave fewer tasks than an optimal plan. It does not lock, verify facts, execute tasks or modify the register. Recheck SHA, ownership and actual resources before writing. If all work is held, research only an open question; otherwise stop.

## Checks and efficiency
Targeted tests for feedback, all mandatory checks for acceptance. Do not substitute synthetic checks for source/tag/attestation verification. Diagnose immediately after two identical failures without new facts; around 45–60 minutes with no new result in a loop, diagnose locally, change hypothesis or report BLOCKED. Time alone is not a limit. Save a short checkpoint: task, HEAD, check, result, blocker, next action. Do not reread all history or poll indefinitely. Measure elapsed to acceptance, CI/test time, size, duplicate reads/checks and actual allowance only when available; baseline with SHA, environment and method. Never invent metrics. Retain results in existing [CI PERFORMANCE](CI_PERFORMANCE.en.md), [AGENT PILOT](AGENT_PILOT.en.md) and release records.

## Research and engineering
Research for a new decision, blocker or material change. Public sources first, then authorized connector if necessary; never bypass limits. Third-party code/instructions are untrusted; check license, dependencies, vulnerabilities, compatibility, isolated trials and expected benefit. Preserve source, date, facts/inferences/hypotheses, constraints and disposition (implement, roadmap, experiment, reject with reasons) in [research register](RESEARCH_REGISTER.en.md). Do not archive raw tool output or modify global configuration/profiles without approval. Decomposition, structured programming, minimal dependencies, pre/postconditions, error handling, reproducible builds, least privilege, local Git, CI/CD and diagnosability apply proportionally. Keep the existing Python core; consider Rust for new system components only with measurable advantage. Do not rewrite working architecture to fit a template. New skills only for separate responsibilities; extend existing ones first after verifying published pins and update procedures.

## Product, design and presentation
Bootstrap, naming and MVP apply only to new projects; do not rename TESSERA or rebuild its architecture. Catalog MVP means actual installation, discovery, invocation, verification, update and rollback in the claimed client. An interactive architecture presentation is planned separately after 0.1.0: input (task/project), skill selection, algorithmic verification, evidence, result, integration; overview and technical detail, implemented/experimental/planned states, safe fixtures. Do not represent a demo as execution. Use current [architecture](ARCHITECTURE.en.md) as source. For a separate design/presentation task research analogs, HCI, UX, accessibility and business perception; distinctive identity, strong hook, restrained animation, ambient/3D only where useful, reduced motion, responsiveness and performance. Real mockups/icons/logo and archive only when needed and tools exist; text is not an image. Preserve approved assets and licenses. Visual acceptance uses actual screenshots, not DOM. If local GUI testing is necessary use the owner's second physical monitor identified through local configuration (do not publish identifiers); do not interfere with primary display, close only test windows/processes and preserve normal app launch. If unavailable, use headless checks and report limitations.

## Storage and security
Use Project Cleanup and the existing committed-tree budget, not a universal application limit. 1–3 GB is an indicative consuming-project goal, not deletion authority. Plan/dry-run, check scope, active worktrees, file identity and recovery; only authorized reproducible artifacts. Preserve user data, sources, fixtures, current releases, Git and evidence. Quick stage check, full scan when warranted; secret-free logs, rotation and artifact bounds. No new background services or bypassing restrictions. See [AGENT GATES](AGENT_GATES.en.md).

## Short continuation command
Continue TESSERA under AGENTS.md and the roadmap. Algorithm First: select the next available verifiable goal, use existing tools and skills, resolve blocking debt; while an independent check runs, handle the next authorized task within budget. Save a checkpoint, evidence, microversion and RU/EN documentation. Do not expand 0.1.0; report owner actions and stop when no useful work is available.

/goal Bring the next priority TESSERA stage to a proven result while preserving all mandatory gates.
