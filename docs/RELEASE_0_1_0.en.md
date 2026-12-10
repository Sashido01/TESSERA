# TESSERA 0.1.0 — first product release readiness criteria

[Русский — оригинал](RELEASE_0_1_0.md) | **English — translation**

**First public release outcome — 2026-12-09:** the approved v0.1.0 publication intent was replaced by v0.1.1 due to an incompatible owner guard in the old tag (#148, CHANGELOG). The v0.1.0 tag is retained without a separate Release. Public [v0.1.1](https://github.com/TalonSQU/TESSERA/releases/tag/v0.1.1) was published within the four-skill manual scope, without claiming full agent compatibility or mandatory enforcement.

- Exact source `99128263d2b3d1202be6be5b4a93c49d02ea23ca`, annotated tag object `f06869af2e80f40a7ed1688096b362e3cb0af3b1`; CI 48300819216 SUCCESS, signing run 48303261794 SUCCESS, artifact 16284773169.
- GitHub API confirms Release ID 475481924, immutable=true, draft=false, published 2026-12-09T16:25:28Z; asset 856208377, 774703 bytes, SHA-256 `a9cd3f67e01ea0535d59d027d8a0f140182094d7a06ac72f70a19a210cffa3f5`. Historical independent checks of downloaded bytes, attestation and operator publication are recorded in #146; API metadata does not substitute byte verification.
- The first product release is complete within the approved scope. #126/#139/#140/#141 are post-release tasks, with implementation following each task's dependencies and criteria. New semi-automatic implementation #146 passed main CI at v0.1.3; actual publication with it is not yet verified.
- Unexecuted client and production checks below remain unfinished and are not converted to PASS. Current post-release stage: [ROADMAP](ROADMAP.en.md). Dates, statuses and the v0.1.0 publication plan below describe historical preparation, not a new release intent.

**Current checkpoint — 2026-12-08:** main v0.0.132 `6ca0673fe7929b58ee33fdb2b2502db8169edf66`, CI 48112741493 SUCCESS 6/6, annotated tag 31d2b2f36a9f895305c7553a9143863ead5027b7; Microversion Release 0.0.11 exact annotated tag 23b7fee6b70b9881cdd2b5b3321d7e539d6c1d00. Linux 1273 PASS + 3 SKIP; Windows 1264 PASS + 12 SKIP (1276 executions each). Project-local Git rejection and independent controller regression PASS on both platforms. TD17/#81 closed; actual positive/negative Stop protocol at 0.0.9 recorded in [pilot evidence](AGENT_PILOT.en.md), targeted recheck of changed gate open. SkillSpector 23 HIGH=3 AR3+9 E2+9 PE3+2 YR4, all located, 0 CRITICAL findings, zero suppressed; additional E2 at tests/test_completion_gate.py:221 is a mock-environment negative fixture. Raw Tier 1 policy FAIL all four. G09 [Semgrep](NVIDIA_TIER1.en.md) and [Gitleaks](GITLEAKS_REVIEW.en.md) applicability reviewed, not closed. Full client enforcement/discovery, Desktop/Harness, PC01–PC06, UP01/02 and exact 0.1.0 attested release open; #126/#139/#140/#141 deferred. No criteria changed. Seven new filter/gitlink regressions PASS on both platforms. Two independent disposable Linux scenarios (Git 2.47.3/Python 3.13.5): ordinary status with fsmonitor/untrackedCache disabled invoked root and nested clean filters after same-size changes; temporary markers created 2/2, fixtures removed. Not full risk acceptance. Owner report for 0.0.132/0.0.11: P01–P04 PASS; P05/P06 NOT_VERIFIED due to shared memory/scope; P07 BLOCKED (10 OTHER pairs, GATE_GIT_CONTEXT_UNSAFE), P08 and Stop 0.0.11 NOT_RUN; 45/45 local independent tests do not substitute actual client trials.

**Pre-release baseline v0.0.133:** `5e416257c1ae477da1ea6e0b701ad577b4b4fd17`, main CI 48159272514 attempt 2 SUCCESS 6/6, root tag object afecbf6946e9393a4b53a364d224ea01ab5f9e97; four independent annotated tags and exact trees in [AGENT_PILOT](AGENT_PILOT.en.md). Attempt 1: five jobs PASS, third skill tag remote push rejected; failed-job retry PASS without moving existing tags. Linux 1276 PASS +3 SKIP, Windows 1267 PASS +12 SKIP (1279 executions per OS). 378/378 files, no syntax errors or missing basic relative links. History 2216 blobs/44,789,177 bytes, zero findings, host/container parity PASS (unreachable/unfetched/path-specific history outside scope). SkillSpector 23 HIGH, 0 CRITICAL occurrences, raw FAIL and zero suppressed; Bandit five prior B324. Residuals reviewed in [audit](RELEASE_AUDIT.en.md); no new blocking defect identified by these checks within approved manual scope, general security not certified. Exact 0.1.0 CI, installation, attestation and publication still mandatory.

## Approved product boundary — 2026-12-08

The owner approved 0.1.0 as the first public library of four portable skills with manual oversight, not an enforcement system. Microversion Release, Project Audit, Repository Workflow and Project Cleanup (read-only inventory and REVIEW plan). Exact pins, fresh empty directory, trusted project, manual verification. Do not claim universal agent compatibility, production updater, sandbox or automated write/deletion authorization.

Deferred to 0.1.x toward 0.2.0: P05–P08, AUTO_USE, Guarded Run, Desktop/Harness Stop, profile isolation and Git context, full E01–E20/RW01–RW20/PC03–PC06, production update/rollback and concurrent writers. Experimental sources may remain in the catalog but are not approved for production. This changes scope, not PASS for unexecuted trials. Fail-closed and all required checks remain. #126/#139/#140/#141 are post-release.

## Release gates

| ID | Mandatory outcome | Evidence / status |
|---|---|---|
| G01 | Consistent VERSION, RU/EN changelog, exact annotated tags | 0.0.133 and four independent pins VERIFIED; 0.1.0 tag WAITING |
| G02 | All 6 main jobs on exact commit, full catalog, Windows/Linux | 0.0.133 CI 48159272514 attempt 2 SUCCESS; exact 0.1.0 NOT_RUN |
| G03 | Safe fresh-directory installation, exact pins/tree, duplicate refusal | 0.0.118 disposable CI PASS; exact four 0.0.133 pin recheck mandatory in 0.1.0 CI, 0.1.0 trees unchanged |
| G04 | Preserve existing skills: no overwrite, collision BLOCKED | production update/rollback DEFERRED; tests retained |
| G05 | Manual use and truthful client support matrix | P01–P04 PASS owner report at 0.0.132; P05/P06 NOT_VERIFIED; universal discovery/AUTO_USE DEFERRED |
| G06 | Manual calculator and annotated tag checks; no false RELEASED | 0.0.11 CI PASS, 45/45 local tests, P03 PASS; live Guarded Run/Stop DEFERRED |
| G07 | Evidence-based read-only audit of selected project | P04 PASS at 0.0.132, tests mandatory; full client E01–E20 DEFERRED |
| G08 | Advisory task plan, local Git/CI guidance without automated writes | planner tests PASS; P05 NOT_VERIFIED, actual RW01–RW20 DEFERRED; Cleanup read-only, execution DEFERRED |
| G09 | No unresolved blocking risk for claimed operations; all required checks, applicability review | 0.0.133: prior 23 HIGH, 0 CRITICAL, raw policy FAIL; scoped residual review documented, exact 0.1.0 scan and comparison mandatory; general security PARTIAL |
| G10 | Separate reproducible ZIP from exact v0.1.0, SHA-256, manifest, verified Sigstore/SLSA attestation | v0.0.21 historical PASS; v0.1.0 NOT_RUN |
| G11 | Clean GitHub checkpoint, completed PR/CI, preserve unique local data | #78/#81 CLOSED; main 0.0.132 verified; exact 0.1.0 pending; never remove local worktrees without evidence |
| G12 | Independent evidence, instructions, supported/unverified environments; GitHub Immutable Release with verified ZIP | setting ENABLED (owner PUT204/GET true); publication and verification NOT_RUN |

All mandatory criteria for claimed scope must be evidenced. Any NOT_VERIFIED mandatory item blocks readiness claims. The owner may explicitly change product scope, not assign PASS to an unexecuted criterion. Do not compute a readiness percentage from row counts. Historical results do not transfer to changed files, skill trees, environments or policies.

## Sequence

1. Accept actual changes only; assign next component version when integration slot is free. [VERSIONING](VERSIONING.en.md) permits 0.0.99 → 0.1.0 after genuine readiness; unfinished work may continue at 0.0.100+. No empty commits to fill numbers and no policy weakening for deadlines.
2. Fix release-critical CI timeout without reducing scope, review documentation and residual risks, verify exact pins and reproducible package. Do not claim unaccepted automation.
3. Before assigning 0.1.0, agree exact scope, freeze optional changes, finish pre-release acceptance on exact SHA. After merge check main CI, annotated tags and exact trees; any failure leaves BLOCKED.
4. Dispatch `build-attested-catalog.yml` **on v0.1.0**, not main. Download artifact, verify actual bytes, reproducibility, signer workflow, source-ref and source digest with official gh. Check report/certificate, which is not itself a signature. See [Trusted Build](TRUSTED_BUILD.en.md).
5. Owner approved a GitHub Immutable Release with an attested ZIP: use existing tag, prepare draft with verified ZIP and RU/EN notes, verify everything before publication. Do not recreate/move tags. Immutable Releases protect assets and tag after publication; complement Rulesets and provenance verification, never replace them. After publication check metadata and actual bytes. [GitHub immutable releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases), [verify release integrity](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/verify-release-integrity).

## Owner actions (publication; native trials deferred)

- From ordinary trusted Windows terminal, not agent sandbox: inspect cleanliness, current branch, worktrees, Git/Python/gh versions; synchronize only fast-forward after checking. Never remove GIT_* or weaken permissions. Use the verified v0.0.132 snapshot above and reconcile current refs before the next local operation.
- After 0.1.0: fresh disposable project for each client; [AGENT_PILOT](AGENT_PILOT.en.md) with verified pins. Record actual client versions, INSTALL, DISCOVERY, EXPLICIT_USE, AUTO_USE, ENFORCEMENT, UPDATE/ROLLBACK and exit codes. `python scripts/release_tag.py context` from installed Microversion Release invokes no Git; on unsafe context stop Git operation, return names and status only. Actual release fixtures only with authorization and without remote; no production data.
- GitHub has only main after accepted PRs #134/#135. Local branches/worktrees remain unverified; preserve unique commits, dirty data and occupied worktrees, and remove only proven dispensable task resources. Do not publish private paths.
- Enable Immutable Releases in Settings (owner decision approved; status NOT_VERIFIED) and before first GitHub Release publication; align Ruleset allowed_merge_methods to squash only, do not modify required checks or tag protections. Do not restrict tag creation. At release tag dispatch workflow and independently verify; current connector lacks dispatch/delete ref/release publication. Manual actions, not current PASS.

## Historical plans and results

Entries below are historical, not current 0.1.0 criteria.

## New research hypothesis

Harness capability seams separate skill provider, model invocation and shell/permission; explicit skill loading may differ from automatic invocation. Do not judge one text response alone. Use observable criteria from [Harness skills subsystem](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/skills.md), [capability seams](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/capability-seams.md) and [OpenAI skill evals](https://developers.openai.com/blog/eval-skills): fresh isolated sessions, explicit/implicit triggers, identical task without skill, negative tests and least permissions. Upstream review does not prove TESSERA integration.

Reconciliation 26 November 2026: #78 CLOSED (completed) by owner, subsequent main CI and both v0.0.83 tags verified; #81 OPEN. Do not reopen without newly demonstrated remaining work.

## Approved enforcement and publication architecture

T13/G06: independent [Completion Gate and Guarded Run](../skills/microversion-release/references/ENFORCEMENT.en.md) candidate 0.0.4. Local 26/26 PASS, native/client NOT_VERIFIED. For each client observe Stop invocation and real outer control (positive/negative); never accept only agent text or change permissions. Harness bridge partly fail-open and cannot provide veto. External controller does not replace observed activation; GUI not automatically accepted. G02 fixed CI profile accepted at v0.0.84. G12 Immutable Release now mandatory; see [publication](IMMUTABLE_RELEASE.en.md). Protect main Ruleset verified allowed_merge_methods=[squash]. Immutability unverified, #81 OPEN; TD04/RW05 awaiting integration.

## Actual owner pre-release trial — 26 November 2026

Source: owner-supplied Codex report (OWNER_REPORTED, not independently reproduced by remote CI). v0.0.84, main df8116f35fdfe2ccb7ee4a4316053455c407d3e9, clean checkout, 94/94 tag refs match, 6 clean worktrees. Git 2.52.0.windows.1, Python 3.14.3, gh 2.105.0, Codex CLI 0.166.0, Desktop runtime 26.1123.915.0. Harness CLI/installation not found — NOT_VERIFIED, not proof of absence. Both separate test directories: gh skill install/list confirmed 3/3 exact pins (Microversion Release 0.0.3, Project Audit 0.0.5, Repository Workflow 0.0.2); G03 partially accepted for placement and pin, activation/update/rollback not accepted. Codex GUI geometry unavailable, no prompts sent. Unit suites under inherited context: Microversion 42 (20 PASS, 3 FAIL, 19 ERROR); Audit 75 (61 PASS, 13 ERROR, 1 SKIP); Workflow 17/17 PASS. Individual errors NOT_DIAGNOSED; clean CI PASS does not transfer to clients. next_version CLI .99→.100 and .99→0.1.0 PASS; release_tag context exit 1 GIT_CONTEXT_UNSAFE / Git NOT_EXECUTED. P02–P08, E/RW client scenarios not accepted, #81 OPEN. First diagnose exact errors and availability of trusted invocation, then full client tests after published pins. Never strip inherited configuration or expand permissions. Preserve branches with unique commits and occupied worktrees; deletion not verified. Do not publish local paths.

## Reconciliation 26 November 2026 — #92 accepted, next guard candidate

PR #92, exact head 5e770ebf66af9d2758b9df026229794e2932c15b, run 45852127083: all five mandatory PR jobs PASS. Squash commit feaa3d211221ef0301edf45571f312d2637b0341; main run 45859420735 still needs verification and two exact annotated tags. SkillSpector 26/26 Microversion Release files fully inspected, 100%; integrated Tier 1 execution PASS, policy verdict Microversion FAIL (11 HIGH, 24 MEDIUM, 0 CRITICAL), Audit FAIL (1 HIGH — aggregate risk gate, direct 55, 0 direct HIGH), Workflow PASS (0 HIGH, direct risk 30). G09 OPEN: execution PASS is not findings remediation, no suppression. Owner reported Node 24.18.0 / npm 12.0.2; npm manifest @deepseek-ai/dsh 0.2.2-rc.5 requires Node >=24.9.0. Actual Harness not launched. GET immutable-releases returned enabled:false, enforced_by_owner:false — G12 BLOCKED pending enable and repeated verification. G06 Microversion 0.0.5 candidate requires exact --expected-version; 4 new test methods. G07 Audit 0.0.6 protects mutating fixture setup, likewise Microversion; 2 regression methods total. New isolated fixtures pass only explicit allowlist. All new tests require CI; actual client acceptance #81 open. TD04/RW05 separate candidates; preserve occupied branches/worktrees.

## Post-#93 reconciliation

0.0.85 main CI 45859420735 SUCCESS 6/6; exact commit feaa3d211221ef0301edf45571f312d2637b0341, tag objects dc893d0ac9fc5291d53023f0dd5967a8e17d1222 (catalog) and 4cab74df967d2a6f8abd98737b67da84dd30fd4e (microversion-release/v0.0.4), both direct target. #93 run 45860767387 SUCCESS 5/5, squash 0b207f09bb9fca7cf5525d6b35a1919e1d316515. G09 remains OPEN: direct coverage 100% all three; Microversion 9 HIGH (was 11), Audit 1 direct HIGH (was aggregate gate), Workflow 0. No severity changes or exclusions. G12 owner setting ENABLED, publication NOT_RUN. Harness rc.5 CLI help executed (owner-reported), actual session and hook NOT_VERIFIED. TD04 integration candidate 0.0.87; live Gitleaks parity required. #81 OPEN.

## Post-#94 reconciliation

0.0.86 main CI 45864624507 SUCCESS 6/6, commit 0b207f09bb9fca7cf5525d6b35a1919e1d316515; exact tag objects c270a15e48552fbb7dbed47f46126c33c30a6aef (v0.0.86), 853133f0dd4b54ef72e6dda0cccce9b956bdb58a (microversion-release/v0.0.5), f1ab06d7abf4f1a1147df4217708fde079ec9953 (project-audit/v0.0.6). #94 run 45865200170 SUCCESS 5/5, squash 75f27ca40d90aa46c387c5c81d38f3ff064200c2. TD04 host/container parity PASS (1551/1551 distinct blobs, 24116257 bytes, zero findings; container 323.1s), main 0.0.87 still requires acceptance. Do not extrapolate local read-only benchmark to entire CI. Owner confirmed exact rc.5 headless help: --json, session-id, permission-mode, approval-policy ask/never, add-dir. PROFILE_HELP_PASS, model, actual execution, hook and #81 remain NOT_VERIFIED/OPEN. G09: next candidate exports bounded reported HIGH/CRITICAL occurrence coordinates, no verdict changes. Microversion Release 0.0.6 requires newly introduced changelog heading, not mere presence. RW05 and actual client acceptance open.

## 2026-11-27 — verified v0.0.88 and owner pilot

Main CI 45874463052 SUCCESS 6/6; catalog tag 3be87bc90d9745aa2b074c9022cd4656e241010d and microversion-release/v0.0.6 tag 49eb12134036b1c33e3e3a9198eea76cfde6d057 both target 015bed7f9eaf344b59e699a4b607c0e21b86f608. All three independent skill trees match catalog v0.0.88. G03/G04/G05/G06–G08 PARTIAL: owner Harness rc.1 positive trials and observed native skill dispatch (see pilot); automatic selection, Stop-hook, full E/RW matrices and Codex remain open. Metadata-record warning under gh requires reproduction, not a bypass. G09: 7+1 direct HIGH occurrences, no CRITICAL finding; Tier 1 policy FAIL for two skills, do not suppress. G11 #81 remains open. G10/G12 publication NOT_RUN. No claim of v0.1.0 readiness.

## 2026-11-27 — fourth skill authorized by owner

Project Cleanup 0.0.1 candidate is an independent component for storage hygiene. The previously approved three-skill G01–G12 matrix remains valid only for those skills; it cannot establish Project Cleanup acceptance. Before a catalog release containing it, verify PC01–PC06 in its roadmap at the declared scope, native Windows/Linux, exact tree pin, no unsafe cleanup and explicit client use. Any unimplemented automation must remain explicitly labeled. Do not shift the original three-skill gates or claim full four-skill readiness from this candidate. No destructive operation in the initial helper.

## Current 0.1.0 readiness review — 27 November 2026

Last fully accepted engineering release v0.0.91, main 85bd362067b5a2c8dc94ab0a550990281b80d1ee, CI 46006227100 6/6 PASS; annotated catalog tag be2a4605bee0772454c4690c9b3dcfe51e39b323 and repository-workflow/v0.0.3 ce833071628b1bc60d70b9806de9651d9dc6d4e5 → exact main. Four skills: Microversion 0.0.6, Audit 0.0.6, Workflow 0.0.3, Cleanup 0.0.1. PC02 candidate 0.0.2 (28/28 isolated Linux PASS). Original matrix above contains historical criteria, not current statuses. The four-skill product release also requires PC01–PC06 without weakening G01–G12.

| Group | Current assessment | Closure condition |
| --- | --- | --- |
| G01/G02 | PASS for v0.0.91, 0.1.0 NOT_RUN | exact candidate/main/tags, full CI |
| G03/G04 | PARTIAL | scoped pin/update/rollback in both clients, preserve local edits/other skills, gh metadata warning |
| G05/G06 | BLOCKED on client evidence | fresh Codex explicit/implicit, actual authorized Git fixture without scrubbing GIT_*, Harness AUTO_USE and Stop/guard, owner-approved isolated hook only |
| G07/G08 | PARTIAL | actual client E/RW scenarios, independent work, actual occupancy, recovery |
| G09 | OPEN | 18 direct HIGH (7 Microversion + 1 Audit + 1 Workflow + 9 Cleanup), 0 CRITICAL occurrences in v0.0.91; all four raw policies FAIL, independent disposition of each cause, no suppression |
| G10/G12 | NOT_RUN | exact v0.1.0 dispatch, attested ZIP, independent gh verification, draft→immutable publication; owner setting ENABLED reported, recheck before release |
| G11 | OPEN | #81, three old branches: result preservation/actual occupancy, no destructive shortcuts |
| PC01–PC06 | PARTIAL | PC01 native CI, PC02 advisory 28/28 Linux pending native CI; PC03 execution/recovery, PC04 counters, PC05 budgets, PC06 client NOT_VERIFIED |

Do not assign 0.1.0 before readiness conditions are fulfilled. 0.0.99 is not a deadline. Priority: PC02 native CI, verifiable PC03 execution (explicitly authorized disposable fixtures only), G09 dispositions, focused client acceptance, Git/GitHub storage and prevention, independent release preflight. History scan approaching cap: PR #98 1642/2048 distinct blobs (406 reserve), container 274.9 s, parity PASS, zero findings in scope. Change limits only after measured capacity and regression, never reduce coverage. Parallel work allowed, common versions assigned sequentially.

## 2026-11-27 — current 0.0.92 / TD17 review

Main 0.0.92 7ace18df60412f98cc84835a6ad81d4c36414683, CI 46019956070 6/6 PASS; annotated catalog tag 4545d85dfc5e9336423f72c3729eb748603d6d14 and project-cleanup/v0.0.2 96626f96dd73d40e72f813502e5412b0ad6ebfd2 → exact main. PC02 native CI Linux 49/49 PASS for full skill, Windows 47 PASS + 2 FIFO SKIP, actual sparse/staged fixtures PASS; execution/recovery/client NOT_VERIFIED. G09: 20 HIGH (7+1+1+11), 0 CRITICAL occurrences, raw policies FAIL; new Cleanup AR3 in negative safety wording and E2 in names-only fixture guard, exact underlying YR4 unresolved. TD17 candidate 0.0.7: four focused isolated Linux probes PASS on exact release_tag.py, three new regression methods, full CI and Codex not accepted. #81 OPEN. Fixed pin table/PowerShell drift; guard checks all four RU/EN mappings. Main history 1651/2048 distinct blobs, 26511012 bytes, container parity PASS 457.05 s, zero findings; separate TD04 batch candidate 09c47faefc643f9deb1b2cb4b0d618f404376f13. 0.1.0 BLOCKED until actual G01–G12 + PC01–PC06. Do not remove historical branches or real worktrees without evidence.

## 2026-11-27 — actual one-link pilot and mandatory UP01

Owner supplied Codex/Harness reports and Harness JSONL. Both user profiles reported current contents of four skills at catalog v0.0.92 (7ace18df60412f98cc84835a6ad81d4c36414683); GitHub independently confirms trees Microversion 0.0.6 12aebcae998b098a1e7d3c5f1fadd8bcd2b096e7, Audit 0.0.6 50d3f3dee94f1ceff9df343ef34689caf99ca184, Cleanup 0.0.2 cb41049a3ff565ae3f2fb7e5582837cc620c1477, Workflow 0.0.3 747474aff7e872c31285c1053f59eabd652fe9be. Installed bytes/backup owner-reported, not independent profile access. Codex used named --unpin --all and some main installs; local-edit preservation unproved. gh metadata or up-to-date is insufficient; actual Codex automatic invocation NOT_VERIFIED. Harness rc.1: log 687 records, 1 completed turn seq 11–685, 1661.002 s (27m41s), 41 steps, 43 top-level tool calls, 113 nested dispatches, 85 pwsh, 16 model retries (14 TIMEOUT, 2 TRANSPORT). Successful native skill loads seq 567/569/571/572 including Cleanup; catalog suite 754=747 PASS+7 SKIP; per-skill tests and actual bytes in report. Session mode changed workspace-write→danger-full-access before turn, least-privilege NOT_VERIFIED; do not recommend that as an update method. One user scope may be shared between clients; independence of the two installs NOT_VERIFIED. Do not publish raw session or local paths.

UP01 — mandatory separate 0.1.0 acceptance: one short link-only request, no history/full unit suite, fresh clients in naturally authorized context, exact pins, repeated no-op, missing skill, old pin, local edit, unrelated same-name skill, network/permission failure and recovery. Goal: minimal request and short report; measure elapsed, API calls, tool calls, retries, actual discovery, bytes and preservation, no invented fixed SLA. Proposed CATALOG.json + UPDATE.en.md + read-only catalog_index.py: exact source 6531e6790398b8dbb7554206f98f08b0754b5f61, tests fcb5def96289ebfd2f45fefd7c20d2d7f7e87323, index 258e8b62e57628e20c239dfc7685907f49e46377. 10/10 isolated Linux tests PASS (0.006 s, mocked API and temporary minimal source tree); all three blob SHAs match, separate remote source check of four VERSION files PASS. Not live API acceptance or production updater. After tag publication test actual resolver via official gh and exact skill trees, then staged per-skill updater/recovery in disposable native Windows/Linux; do not use CI swap on a working profile. G03/G04/G05 remain PARTIAL; G06–G09, PC03–PC06, G10/G12 open.

## 2026-11-27 — UP01: addressed and catalog-wide operations

Owner explicitly required install/update of one, several and all skills. Four modes: install + --skill, update + repeatable --skill, install + --all, update + --all. Install does not replace differing existing trees; update adds missing only in the selection, skips identical, replaces outdated only after proven preservation, downgrade separately agreed. Unselected skills are not read by resolver (except common catalog schema), modified or removed. Unknown/duplicate/mixed/empty selection BLOCKED, missing catalog no fallback. 15/15 exact Linux isolated mocked API tests 0.009 s; source blob 5d394edb79bc7fee76502cadfc93cd123e752068, tests 8c821cbb1fdf5250ed72787b91a1ddada9aaf47b. Native/live API, production profile updater, actual client no-op/rollback and inclusion of CATALOG/UPDATE/resolver in attested ZIP open. UP01 not accepted. 0.0.93 main exact SHA 168ccae683e92ed13fba141c6654201765cb2e3a, CI 46033970329 6/6 PASS, tags 43632297d99f515ade8251868a5255561b5d1db1 / b2659b8a68433eaa56d0edaaeda1de3d0faf72a5. Microversion 0.0.7 Windows 81/81, root Windows 749 PASS+7 SKIP; G09 20 HIGH/0 CRITICAL occurrences, all four raw FAIL, no suppression. Main history 1629/2048 distinct blobs, 25838171 bytes, 434.49 s container parity PASS, zero findings in scope. Separate TD04 candidate remains; #81 OPEN. 0.1.0 BLOCKED until G01–G12, PC01–PC06 and UP01.

## 2026-11-27 — restore release gate after 0.0.94

PR #101 exact 23311503daf73bdee2430a14127a0167bcb60171 CI 46038347655 5/5 PASS; squash 346a28001263dffe09920f96821a2170de68a4be. Main CI 46042052275 Windows job 140651970098 FAIL: Project Cleanup test_git_marker_changed_during_plan, 49 executions = 46 PASS + 1 FAIL + 2 FIFO SKIP. 0.0.94 not accepted; never create a retrospective tag. Stable verified baseline v0.0.93. UP01 code in main but latest tagged index still absent. Candidate 0.0.95 / Cleanup 0.0.3: actual marker substitution without clock assumption, separate mtime injection, disappeared marker, zero inode/hardlink refusal, repeated ordinary-root check. No skipped Windows test or removed safety checks. TD04 batch reads exact source 4cfe6f756f79daa90082f288d63a3cfca1c36cde and tests 760ae6ce2b4eea1824964f23cec5c2923e1e81e5; unchanged caps, digest, host/container parity. Linux/Windows/full history CI pending. UP02 profile-plan separate unpublished branch. G09/#81/UP01/PC03–PC06 remain open; 0.1.0 BLOCKED.

## 0.0.95 reconciliation and UP02 candidate 0.0.96

main 0.0.95 b179d71f091083916a88067a895c85c6539bc480, CI 46053357417 6/6 PASS, annotated catalog and Cleanup tags 672f08ad6ae306f74410f4a6c62e813be89cb87f / c33bd2fe15aba1aeb35dadc80390820338720376, all four independent skill trees match. UP02 adds read-only profile_plan and skill_tree, 25/25 Linux per branch report; native/full CI not yet verified. See [profile plan](PROFILE_UPDATE_PLAN.en.md). UP01/UP02 remain PARTIAL: live resolver, gh metadata, journal, safe replacement and rollback, packaging and client acceptance remain open. #81/G09/PC03–PC06 and 0.1.0 remain open.

## Update tools in the source ZIP (0.0.97 candidate)

Starting at 0.0.97 the ZIP contract requires CATALOG.json, both UPDATE and profile-plan documents, and the three read-only UP01/UP02 tools. Verification rejects missing/extra files and inconsistent catalog versions even with a recomputed manifest. Older ZIPs retain their legacy contract. The ZIP remains a runtime subset: skill tests are excluded, so it is not a raw Git tree or staging for skill_tree.py. Use verifier code from an independently trusted checkout, never execute code from an unverified ZIP. Attestation, live resolver, gh metadata, apply and rollback remain separate open tasks.

## Verify gh staging metadata (0.0.98 candidate)

0.0.97 main 4f0e5ec0175e42bf67afceef3360497d1261d140, CI 46062411446 SUCCESS, annotated tag object 726389b4f834b243413ab84ef36d9379bbd1684d.

UP02.02: read-only gh_stage binds supplied raw Git tree to installed staging and checks the exact five github-* metadata fields, original frontmatter fields, body, other file bytes, modes and stage fingerprint. Narrow YAML subset (plain/simple quoted scalars and >- without complex constructs); unsupported forms BLOCKED. Actual gh serialization, lockfile, live refs, apply authorization, atomicity and rollback NOT_VERIFIED. From 0.0.98 the tool is required in ZIP; 0.0.97 remains compatible. Ten fixture tests and package gate; native/full CI pending.

## Read-only recovery classification (0.0.99)

PR #105 CI 46065687896 PASS, squash b94fd6855f2a32179f6804cd8e562f7f5ca1f2f4; main CI/tag pending.

UP02.03: read-only single-skill recovery classifier. Compares a bounded strict journal with actual profile/stage/backup fingerprints, requires disjoint ordinary same-volume roots and rechecks observed identities. Distinguishes NOT_STARTED, OLD_IN_BACKUP, NEW_PRESENT, NEW_PRESENT_OLD_RETAINED; ambiguity and phase mismatch BLOCKED. Ten disposable fixture tests cover interruption between rename and phase record, local edit and missing stage. Does not create journals, rename/delete, authorize apply or prove durability. Next: separate writer with no-clobber primitives and crash recovery, fixtures first. Diagnostic candidate not included in runtime ZIP before acceptance.

## Append-only transaction phase journal (0.0.100)

0.0.99 main 67ad5669abb80819b0183ed4cc9234b377f27802, CI 46118526414 SUCCESS, annotated tag object 4501f60a678567e4efdacdd78e4a52c9005a871b.

UP02.03: append-only single-skill phase journal, separate canonical JSON records, strict phase sequence and immutable fields, O_CREAT|O_EXCL, file flush/fsync and postcheck. Partial records and unknown files block progress, existing records never overwritten. Nine fixture tests include collision and fsync failure. Library only for trusted exclusive directory: parent directory durability, ACL/races, actual crash, moves and rollback NOT_VERIFIED. No profile writes; not yet included in runtime ZIP.

## Move skills without overwriting (0.0.101)

PR #107 passed CI 46119327281 and was merged. Main verification and tag are pending.

Added a verified-directory no-overwrite move library: Windows rename and Linux renameat2(RENAME_NOREPLACE). Unsupported platforms or missing support fail closed; no unsafe fallback. Checks expected fingerprint, disjoint same-device roots, absent destination and identity after move. Nine disposable-directory tests. This is a primitive for trusted exclusive roots, not an installer: ACLs, ancestor races, power-loss durability, journal integration and rollback remain open. CI does not touch real profiles; not yet in the ZIP.

## Test the complete update cycle (0.0.102)

PR #108 passed CI 46120392984 and was merged. Main verification and tag pending.

Journal, move and recovery observation are integrated into one isolated fixture cycle. Install and update use automatically created temporary directories, including eight simulated interruption scenarios. Old tree remains in backup, neighboring skill unchanged. Six test methods. Not actual process termination, power-loss proof or a production updater. No arbitrary profile path or automatic rollback; ZIP unchanged.

## Added crash interruption tests (0.0.103)

PR #109 passed CI 46122145983 and was merged. Main verification and tag pending.

Added tests that forcibly terminate a child process at eight install/update boundaries. A fresh process reads the journal and inspects actual directories. Backup and neighboring skill preservation are checked. Three test methods; CI pending. Temporary fixtures only, no automatic recovery or power-loss proof.

## Added rollback of an installed update (0.0.104)

PR #110 passed CI 46124170657 and was merged. Main verification and tag pending.

Added rollback of an already installed update: the previous skill is restored to the profile, the newer copy retained in staging. A separate rollback journal leaves forward history intact. Explicit retry resumes a consistent phase; mismatched content or journal blocks writes. Nine temporary-directory tests include two interrupted reverse moves. Library for trusted exclusive roots, not a production installer. Recovery before new installation, first-install rollback, real rollback process termination and power loss remain open.

## Added cancellation of unfinished updates (0.0.105)

PR #111 passed CI 46128158068 and was merged. Main verification and tag pending.

Added cancellation of a first install and an unfinished update without deleting files. The previous version is restored from backup and the new version retained in staging. Cancellation uses a separate journal. Nine temporary-directory tests; CI pending. An already installed update requires separate rollback. Production CLI, concurrent-access protection and power-loss durability remain open.

## Added resumption of interrupted updates (0.0.106)

PR #112 passed CI 46133430573 and was merged. Main verification and tag pending.

Integrated single-skill install/update with explicit resumption of interrupted operations. Checks expected versions, fingerprints, journal, backup and result. Cancellation or rollback blocks forward resumption of the same operation. Ten disposable-directory tests, including mismatched content and corrupt reverse journal. Library for trusted exclusive roots, not a production installer; authorization, provenance, concurrency protection, batch operations, power-loss durability and production CLI remain open. ZIP unchanged.

## Added batch update preflight (0.0.107)

PR #113 passed CI 46136393123 and was merged. Main verification and tag pending.

Integrated preflight for one, multiple or all selected skills. New and independently prepared previous version fingerprints are checked against the plan and exact Git trees. One blocked skill prevents returning any transaction records; matching versions are skipped. The gh comparison now uses the same raw bytes included in the Git tree without rereading. Twelve disposable-directory tests. Read-only step: resolution authenticity, live refs, lockfile, exclusive access and batch execution remain unverified. ZIP unchanged.

## Added sequential skill updates (0.0.108)

PR #114 passed CI 46138842130 and was merged. Main verification and tag pending.

Added sequential application of selected skills. All selected items are checked before writes; a separate write-once receipt binds the initial plan and journals. Errors stop the operation; verified skills are not applied again. Ten disposable-directory tests. Batch is not atomic: partial completion remains for explicit resumption. Source trust, exclusive access, power-loss durability, lockfile, production CLI and live acceptance remain open.

## Increased history scan capacity (0.0.109)

PR #115 passed CI 46140694988 and was merged. Main verification and tag pending.

Increased history scan headroom: distinct blob cap 2048→2560 (+512, +25%). Last confirmed main 0.0.107 / CI 46140478377: 1845 blobs, 33412316 bytes, zero findings, container parity PASS in 388.13 s; old headroom 203. Retains 128 MiB total, 2 MiB per blob, 480/540 s host/container deadlines and 20-minute job limit. With adequate CPU affinity, available cgroup CPU quota and memory, at most two containers (2 CPUs/512 MiB each), otherwise one. At most two batches in flight; failure prevents the next window, results accepted only after full coverage and host parity. Host GOMAXPROCS=1; per-blob stdin retained. Five new tests; actual speed and resource reliability require CI. No checks or scan scope reduced.

## Added Codex Git context diagnostics (0.0.110)

PR #116 passed CI 46143569272 and was merged. Main verification and tag pending.

Added indexed Git configuration diagnostics for real Codex (#81). python -B tools/codex_context_probe.py runs no Git, writes no files and never reads GIT_CONFIG_VALUE_n. Reports only fixed known labels from KEY_n or OTHER; unknown names and paths are not emitted. Checks pair shape and completeness. Six tests; CI pending. WELL_FORMED is not a trusted context or release authorization. Run in the original Codex session with release_tag.py context from Microversion Release 0.0.7; return only JSON, exit codes and versions. Changed policy or cleaned environment does not count. Positive adapter, provenance and actual tagging remain open.

## Updated agent pilot instructions (0.0.111)

Verified four independent annotated tags and skill trees against catalog v0.0.110. Updated Project Cleanup pilot pin from 0.0.2 to 0.0.3 and corrected the English skill count. Added a consistency check against CATALOG.json and VERSION. Reviewed gh 2.105.0 source: even with --dir the installer calls RecordInstall and the lockfile is under UserHomeDir. Remote installation requires a separate test account/VM; initial Codex diagnostics require no install. Two tests added, CI pending. Historical snapshots retained. Do not change main before owner synchronization.
