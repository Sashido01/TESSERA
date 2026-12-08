# T12.01 — NVIDIA SkillEvaluator focused Tier 1

[Русский — оригинал](NVIDIA_TIER1.md) | **English — translation**

## Decision and scope

As of 24 November 2026, reviewed the official [v1.2.0 release](https://github.com/NVIDIA/SkillEvaluator/releases/tag/v1.2.0), source commit `5625c2534bf266f810aea489ffbe69da0bb2645e`, Apache-2.0 license. Only the base wheel, no extras. Release metadata records SHA-256 `cd367d655b567bb6015aa79b0229d1f268ad4fa0429619f896f5dccef8e6948a`. The 19 direct/transitive dependencies for Linux x86_64 CPython 3.13 are pinned to wheel versions and hashes from the [commit's uv.lock](https://github.com/NVIDIA/SkillEvaluator/blob/5625c2534bf266f810aea489ffbe69da0bb2645e/uv.lock). Separate venv, pip --require-hashes --only-binary=:all and pip check. This is neither cryptographic signature verification of NVIDIA's release nor a complete dependency licensing/vulnerability audit.

The official [Tier 1 reference](https://docs.nvidia.com/skills/skillevaluator/tier1-reference) distinguishes static and LLM stages. Generic validate may enable other tiers by default and is forbidden. Only the focused command `skillevaluator tier1 PATH --no-llm --checks schema,quality --min-score 70 -r json -o REPORT_DIR` is permitted. Isolated HOME and environment; no provider keys or GitHub token passed; PIP_NO_INDEX and UV_OFFLINE during evaluation. This is not an OS network sandbox; downloading pinned wheels in CI requires network access. Never execute skill contents, LLM stages, Tier 2/3. Never install [all], [llm], [tier2], [tier3].

## Acceptance

`tools/check_nvidia_tier1.py` checks exact version, copied catalog, completion of both validators, JSON, disabled LLM, consistent exit code and verdict, score from 0 to 100. A separate malformed synthetic skill must fail schema. Report contents and local paths are not published: only check identifiers, severity and score. Original sources must remain unchanged.

**Initial policy is advisory:** a valid report with a quality/schema FAIL does not make the skill PASS. CI blocks missing execution, incomplete/inconsistent reports or a missed negative test. Findings require review rather than automatic suppression. Evaluate English-language quality heuristics separately against the Russian original.

**T12.01 result (24 November 2026): selected checks PASS.** [CI 45358283596](https://github.com/Sashido01/TESSERA/actions/runs/45358283596) confirmed `NVIDIA_TIER1_FOCUSED_EXECUTION_PASS`: official wheel and 19 dependencies installed with hashes, pip check PASS, schema PASSED, quality PASSED, score 75.0/100 at threshold 70, 18 findings (7 medium, 11 low), negative fixture PASS, LLM DISABLED. 393 catalog tests and 19 skill tests PASS. First CI 45358033088 failed because the expected validator display name differed from its actual machine identifier `QUALITY`; corrected and verified in the second run. Findings were not suppressed. Full security and language-specific false positives remain unassessed. T12.01 COMPLETE within schema/quality scope. Overall T12 PARTIAL: security, PII, license, code-integrity, unicode, lint, dependency and harness-check are untested; full Tier 1, client-agent compatibility, false positives, complete cost and dependency license audit remain NOT_VERIFIED. No paid AI APIs. CI resource costs are not necessarily zero.

Next isolated stage: [T12.02.01 — static checks and profiles](NVIDIA_STATIC_REVIEW.en.md).

## T12.03.13 — integrated static run (candidate)

Explicit 11 check groups and 13 validator rows including dependency. Pinned SkillEvaluator 1.2.0, SkillSpector 2.13.7, Bandit 1.9.4, Gitleaks 8.30.1; version and Gitleaks binary SHA checks, absolute scanner overrides, private PATH Gitleaks adapter with fixed detect contract and --redact=100, --max-archive-depth 0. No LLM or raw CI reports; temporary copy and content checks. Managed fallback check limited to known directories; PIP_NO_INDEX/UV_OFFLINE are not network isolation. Semgrep NOT_RUN (not installed), future dependency manifests block until a separate pinned contract. Policy verdict distinct from execution; all rows do not constitute certification. Seven offline regressions, live CI required; live synthetic redaction control of integrated adapter and full sandbox remain open.

## T12.03.13 — PR result

[CI 45403712350](https://github.com/Sashido01/TESSERA/actions/runs/45403712350) PASS: 543+29 tests, 13 rows, execution PASS, policy FAIL (Security Scan 1 HIGH, 19 MEDIUM), the other 12 PASSED; SkillSpector 53/100, 0 suppressions. Semgrep NOT_RUN, certification NOT_VERIFIED. Merged into main; main and tag acceptance separate.

## T12.03.14 — live Gitleaks adapter control (candidate)

The real pinned binary is invoked through the same private shim with the exact upstream argument contract in a separate temporary directory with a synthetic TOML rule. Clean file: exit 0, empty JSON; nonfunctional synthetic marker: exit 10, one finding of the expected rule and file, Secret=REDACTED, marker absent from stdout and stderr. Fixture/config bytes and fixture directory entries are checked. Five offline regressions. Do not emit the marker or raw report; live CI acceptance required. This is a shim control with a custom rule, not proof of upstream allowlist/detector completeness, network isolation, or NVIDIA certification. T12 PARTIAL.

## T12.03.14 — PR result

[CI 45405865725](https://github.com/Sashido01/TESSERA/actions/runs/45405865725) PASS: 548+29=577 tests; real shim clean/detection/stdout-stderr redaction/fixture entries PASS. Overall policy FAIL, 1 HIGH and 19 MEDIUM in Security Scan; Semgrep NOT_RUN. v0.0.45 main CI 45405654421 and annotated tag verified; v0.0.46 merged into main, its own acceptance separate.

## T12.03.15 — aggregate HIGH finding attribution (candidate)

[Pinned upstream](https://github.com/NVIDIA/SkillEvaluator/blob/5625c2534bf266f810aea489ffbe69da0bb2645e/src/skillevaluator/validators/security.py#L5693-L5703) adds a separate HIGH finding with category SECURITY and check_name skillspector_risk_score when effective_score > 50 and there are no individual CRITICAL/HIGH findings. The JSON reporter preserves structured check_name through Finding.to_dict(). Thus the integrated report's 1 HIGH alongside direct SkillSpector's 0 HIGH and 53/100 is consistent with the aggregate gate, but the previous integrated report did not publish the exact identifier. New high_attribution counts only the exact category/check_name combination for HIGH in Security Scan; all other HIGH findings count as other_high. No findings, severity, policy verdict, thresholds or scanner execution are changed. Messages, paths and arbitrary identifiers are not emitted. Three regressions; live CI must confirm actual counts. T12 PARTIAL; Semgrep and network sandbox remain open.

## T12.03.15 — PR result

[CI 45418208676](https://github.com/Sashido01/TESSERA/actions/runs/45418208676) PASS: 551+29 tests, aggregate_risk_gate=1, other_high=0, MEDIUM=19, policy FAIL. v0.0.46 main CI 45417975016 and annotated tag verified; v0.0.47 merged into main, its acceptance separate.

## T12.03.16 — Semgrep in Tier 1 (candidate)

Use NVIDIA upstream lock 5625c2534bf266f810aea489ffbe69da0bb2645e, blob 11859086088d6720e5f4f303de0740a4830b065b (66 pinned package rows, 915 SHA-256 lines), separate venv, wheel-only, require-hashes, pip check, OSV and license metadata of the actual environment. Semgrep 1.182.0, six local NVIDIA rules (blob 3ef2067b69ef50f09b39c933771f751bc227b3db), exact version, explicit override and REQUIRE_SEMGREP=1. Clean and positive Python fixtures are scanned but never executed; check exit, no errors, scanned path, exact ID and preservation. The Tier 1 report must record the exact Semgrep version in Code Risk Analysis; absence/incompleteness blocks execution. Five regressions. Metrics and version check disabled, no registry/Pro/LLM; not an OS network sandbox, native OCaml binary audit or certification. Upstream excludes tests/test in integrated analysis; independent Bandit/Gitleaks/SkillSpector remain. Live CI required, T12 PARTIAL.

## T12.03.16 — PR result

[CI 45419767513](https://github.com/Sashido01/TESSERA/actions/runs/45419767513) PASS: 556+29=585 tests, Semgrep 1.182.0 EXECUTED, clean/detection/coverage/fixture PASS, Code Risk Analysis PASSED. 67 Python distributions, OSV 8 IDs in 3 packages (mcp 1.29.0:5, opentelemetry-api 1.37.0:2, wcmatch 8.5.2:1), 3 UNKNOWN license metadata, native binaries NOT_SCANNED. Separate open risks; policy FAIL 19 MEDIUM + aggregate HIGH unchanged. v0.0.47 main CI and annotated tag verified; v0.0.48 merged into main, its acceptance separate.

## T12.03.17 — skill Git helper hardening (candidate)

Based on the 19 MEDIUM review (PR 48, comment 7135272307): production AST4 corresponds to actual Git invocation; each call limited to 60 s, absolute executable from absolute PATH entries, closed stdin, shell=False, fixed errors without raw diagnostics, post-capture limit of 1,048,576 characters. Six regressions; memory/pipe risk, trusted PATH/config, Windows and races remain limitations. AST4 may remain as an expected subprocess finding; no suppressions. CI required, T12 PARTIAL.

## T12.03.17 — PR result

[CI 45421559705](https://github.com/Sashido01/TESSERA/actions/runs/45421559705) PASS: 556+35=591 tests, all six new regressions. SkillSpector 53/100, 19 MEDIUM, 0 suppressions, coverage 100% of inspected files, Code Risk Analysis PASSED; policy FAIL unchanged. v0.0.48 main CI 45421312225 and annotated tag verified; v0.0.49 merged into main, its acceptance separate.

## T12.03.18 — static test imports (candidate)

Three test modules replace fixed-file importlib loading with ordinary imports from scripts in the current trusted checkout: reject conflicting sys.modules cache, temporarily prepend the directory to sys.path, restore after import, verify __file__ against the expected source. Three module-origin checks; existing scenarios retained. This simplifies test code, not a sandbox; checkout and Python import hooks must remain trusted. No changes to scanners, thresholds, suppressions, production skill code or permissions. CI must confirm regressions and actual AST3 counts; score reduction is not promised. T12 PARTIAL.

## T12.03.18 — PR result

[CI 45423325658](https://github.com/Sashido01/TESSERA/actions/runs/45423325658) PASS: 556+38=594 tests, AST3 6→0, SkillSpector 53→36/100, MEDIUM 19→13, aggregate HIGH 1→0, 0 suppressions, coverage 100% of inspected files. Integrated static policy PASS, not security certification. v0.0.49 main CI 45423143946 and annotated tag verified; v0.0.50 merged into main, its acceptance separate.

## T12.03.19 — Russian terminology clarity (candidate)

22 editorial substitutions in six skill files: ordinary phrases instead of mixed hyphenated tokens. Preliminary review of 17 files; independent ASCII Latin + Cyrillic/Greek token count in modified files 22→0. Five Russian documents and two release_tag.py exception messages; English translation retains its existing meaning, executable commands, error codes, access policy and algorithms unchanged. Not a full Unicode audit or proof of AE4 removal; live CI required. No rules disabled or suppressions used. AST4 and LP3 remain subject to review; T12 PARTIAL.

## T12.03.19 — PR result

[CI 45425640926](https://github.com/Sashido01/TESSERA/actions/runs/45425640926) PASS, 556+38=594 tests, AE4 6→0, MEDIUM 13→7 (AST4 6, LP3 1), SkillSpector 36→22/100, 0 suppressions, integrated policy PASS. v0.0.50 main CI 45425408841 and annotated tag verified; v0.0.51 merged into main, its acceptance separate.

## T12.03.20 — Linux namespace preflight (candidate)

Required synthetic control, separate from scanners: positive parent connection to IPv4 loopback listener, negative inside separate network namespace, distinct net namespace inodes, PID=1, exact soft/hard rlimits CPU 10 s, AS 1 GiB, FSIZE 16 MiB, NOFILE 256, CORE 0; closed stdin/inherited FDs, minimal environment, output to temporary files, timeout and PID namespace termination (descendant created separate setsid session, did not write marker). Prototype actually passed in separate Linux x86_64 container UID=0, util-linux 2.41.5, not GitHub Runner. Five offline regressions. CI blocks on failure, no sudo/fallback. Test limits are not scanner profiles; filesystem isolation, AF_UNIX, aggregate cgroup budget, real scanner workloads and Windows NOT_VERIFIED. Not a sandbox, T12 PARTIAL. Semgrep 8 OSV IDs remain open.

First PR CI 45427345462: 561+38=599 tests PASS, required preflight FAIL on Ubuntu 26.04. Root cause undetermined (overly generic error code). Within the same candidate, add bounded numeric user/net/pid namespace policy indicators and fixed unshare/prlimit error codes without publishing stderr, one more offline regression (six total). No fallback, control requirements and runner permissions unchanged. Repeat CI required.

Second PR CI 45427736161: 562+38=600 tests PASS, NAMESPACE_UNSHARE_PERMISSION_DENIED; kernel/unprivileged_userns_clone=1, apparmor_restrict_unprivileged_userns=1, user/net/pid max=55883. AppArmor likely, exact audit denial unavailable. Instead of changing host policy, select an explicit Docker synthetic preflight on the trusted disposable runner: Python 3.13.18 slim trixie linux/amd64 image pinned to manifest SHA-256 48d884813cf44e927cf64c5529dd630dd3b18338c6dc727991eef9b71e934a20; source https://hub.docker.com/layers/library/python/3.13.18-slim-trixie/images/sha256-48d884813cf44e927cf64c5529dd630dd3b18338c6dc727991eef9b71e934a20 . Image has published advisories, not a verified supply chain; synthetic only, no repository, secrets or mount/socket. Nonroot, no caps, no-new-privileges, seccomp, network none, read-only root, tmpfs, cgroup memory/swap/CPU/PID. Check actual values inside container and host sentinel; cleanup required. Four new offline tests. Original unshare retained as diagnostic tool, no automatic fallback. Docker daemon is a trusted root-equivalent host boundary, unavailable inside container; do not transfer to user machines without a separate threat model. Resource exhaustion, timeout descendants and actual scanner execution NOT_VERIFIED. CI required, T12 PARTIAL.

## T12.03.21 — containerized Gitleaks (candidate)

T12.03.20: [CI 45428224320](https://github.com/Sashido01/TESSERA/actions/runs/45428224320) PASS, 566+38=604 tests, Docker synthetic preflight PASS. v0.0.52 merged into main, tag separate. New mandatory control compares host and container for tracked UTF-8 stdin scope: identical snapshot fingerprint, TSG1 digest, exact file/byte counts, findings by rule, clean/negative/redaction controls. One nonroot container with pinned image and SHA256 binary, minimal helper modules and binary in separate read-only bind, no repo/.git/socket mounts, network disabled, 2 CPU/512 MiB/64 PID, log-driver none, 300s timeout and rm --force. Nine offline regressions; actual new code and Docker workload require CI. Host scan retained, history/path checks not isolated, image not certified, retained report limit not hard disk quota, cleanup timeout/daemon failures unproven. T12 PARTIAL.

## T12.03.21 — PR result

[CI 45432568241](https://github.com/Sashido01/TESSERA/actions/runs/45432568241) PASS: 575+38=613 tests; Docker Gitleaks 177 files, 1,404,601 bytes, 0 findings, host parity/frame digest/redaction/source preservation PASS. Host history: 864 blobs, 10,663,788 bytes, 0 findings. Integrated Tier 1 policy PASS; v0.0.52 main CI 45432307038 and annotated tag verified. v0.0.53 merged into main, its acceptance separate.

## T12.03.22 — containerized history scanning (candidate)

Reusable Gitleaks transport, separate required reachable UTF-8 blob check: host inventory, Git blob OID SHA-1/SHA-256 validation, inventory fingerprint, TSG1 batches <=256 objects and <=16 MiB each, unchanged aggregate cap 128 MiB/2048 blobs. Overall deadline 540s, each scan up to 300s; exact coverage/findings parity with host, synthetic previous-content and existing live Git fixture on host. No .git/OID/path passed to container; only bytes and other category. Seven new offline regressions. CI required; performance and complete Docker workload NOT_VERIFIED, path-specific/integrated scans remain on host. Git SHA-1 is not proof of cryptographic collision resistance. T12 PARTIAL.

## T12.03.22 — PR result

[CI 45434506035](https://github.com/Sashido01/TESSERA/actions/runs/45434506035) PASS: 582+38=620 tests; Docker history 878 blobs, 10,952,864 bytes, 4 batches, 316.56s, 0 findings; identity, digest, host parity, previous-content PASS. CI 795s against 1200s limit. v0.0.53 main CI and tag verified; v0.0.54 merged into main, tag separate.

## T12.03.23 — containerized path check (candidate)

Separate TSP1 transport mode: 10 fixed categories (2 scopes x 5 existing rules), up to 256 targets/16 MiB per batch, aggregate cap 4096 targets/192 MiB, 180s deadline. Empty batch permitted only for TSP1 to execute five control fixtures. No real paths/OIDs/.git passed; fixed canonical names, existing scan_rule, strict ten report rows and snapshot parity with host, repeated source check. Nine new offline regressions (8 + workflow guard). Existing checks retained; integrated Gitleaks remains host. Real execution and limits require CI. T12 PARTIAL.

## T12.03.23 — PR result

[CI 45439256012](https://github.com/Sashido01/TESSERA/actions/runs/45439256012) PASS: 591+38=629 tests, Docker current 181 files/1,437,066 bytes, history 893 blobs/11,251,084 bytes/416.82s, path 4 current+37 history targets/5 fixtures/21.52s; zero findings in all scopes, host parity PASS, Tier 1 policy PASS. v0.0.54 main CI and tag verified; v0.0.55 merged into main, its acceptance separate. History runtime increase from 316.56 to 416.82s requires measurement and CI optimization without reducing coverage.

## T12.03.24 — Semgrep licenses (candidate)

Three exact upstream LICENSE texts fully read; Git blob SHA-1 recalculated and matched; SHA-256 pinned for comparison with installed wheel RECORD. face 26.0.1 BSD-3-Clause: commit 86ec4072580809cc3978f5d6bb40261eb60c3045, blob 50c51841a2efd87b46c053beeceff5617ad8cfa1, 1497 bytes (CRLF preserved); peewee 3.19.0 MIT: commit 45c166bce4630a55729f513a4b11fb95af23df5b, blob c752ab3ead2e7be324e5cafb5e1d53135c16af13, 1058 bytes; protobuf 6.33.6 BSD-3-Clause with generated-code clarification: commit 6e1998413a5bca7c058b85999667893f167434bc, blob 19b305b00060a774a9180fb916c14b49edb2008f, 1732 bytes. Existing evidence mechanism, no metadata override or text normalization; two new offline tests. Local PyPI DNS blocked; actual wheel/RECORD comparison awaits CI, mismatches remain open, legal compliance NOT_VERIFIED. Eight OSV IDs unresolved. T12 PARTIAL.

## T12.03.24 — PR result

[CI 45442813029](https://github.com/Sashido01/TESSERA/actions/runs/45442813029) PASS: 593+38=631 tests. face 26.0.1, peewee 3.19.0, protobuf 6.33.6 — UPSTREAM_TEXT_MATCH and RECORD MATCH for all three. UNKNOWN metadata retained, legal compliance NOT_VERIFIED, eight OSV IDs open. History Docker: 902 blobs/11,504,044 bytes/425.15s/4 batches/0 findings. v0.0.55 main CI 45442651348 and tag verified; v0.0.56 merged into main, tag separate.

## T12.03.25 — bounded Gitleaks concurrency (candidate)

TSG1 worker uses two concurrent stdin processes, GOMAXPROCS=1 per process, windows of at most two records; no new work submitted after a failed window. Retains 2 CPU/512 MiB/64 PID, all limits/deadlines, controls, host parity, separate scan of every nonempty object. TSP1 unchanged. Three offline regressions (actual synchronization of two mocked scanner calls, stop after failure, expired deadline). Actual speedup/peak memory and Docker workload require CI; unchanged 20-minute job cap. Compare against 425.15s on 902 blobs, no promised speedup. T12 PARTIAL.

## T12.03.25 — PR result

[CI 45448926511](https://github.com/Sashido01/TESSERA/actions/runs/45448926511) PASS: 596+38=634 tests; Docker history 911 blobs / 11,754,891 bytes / 243.73s / 0 findings. Previous PR 425.15s / 902 blobs, observed elapsed reduction 42.7%, not controlled benchmark. v0.0.56 main CI 45448734293 and tag verified; v0.0.57 merged into main, own acceptance separate.

## T12.03.26 — integrated Gitleaks Docker (candidate)

Pinned NVIDIA SecretsValidator: exact 12-argument and version contract; copy only allowed skill/fixture root, byte-identical TOML with restricted schema, preserve relative paths/empty dirs, binary SHA256 before and inside container, one read-only stage mount, no network/nonroot/caps drop, existing cgroups, stdout/stderr per-file RLIMIT_FSIZE, 100s deadline and cleanup. Only NVIDIA-consumed JSON fields plus REDACTED, no raw Match/Line; exit 0/10 preserved. Actual clean/positive controls and integrated policy require CI. Eight new offline regressions. Not proof against host TOCTOU/malicious scanner, daemon failures or hard aggregate disk quota. Standalone host parity retained; no host fallback for integrated mode. T12 PARTIAL.

## T12.03.26 — PR result

[CI 45453412802](https://github.com/Sashido01/TESSERA/actions/runs/45453412802) PASS: 604+38=642 tests, integrated Gitleaks DOCKER_RESTRICTED_SNAPSHOT, clean/detection/redaction/source controls PASS, Secrets Detection and Tier 1 policy PASS. History Docker 921 blobs/12,027,318 bytes/249.95s/0 findings. v0.0.57 main CI 45453163183 and tag verified; v0.0.58 merged into main, tag separate.

## T12.03.27 — standalone Bandit Docker (candidate)

Exact subset of seven hash-pinned wheels from existing NVIDIA lock, no extras, host install into separate target, exact distribution inventory and fingerprint on host/container. Container CPython 3.13, offline, only two read-only mounts (Python source snapshot/tools and packages), no network/nonroot/cgroups, separate tmpfs, direct Bandit with existing arguments, complete report coverage and host parity, clean and B307 nosec fixtures, recheck sources. Four offline regressions (3+workflow guard). Actual execution, native PyYAML ABI and performance require CI. Integrated Bandit remains host. T12 PARTIAL.

**v0.0.59 candidate correction:** CI 45456322847: 608+38=646 tests PASS, seven wheels and host Bandit PASS, Docker Bandit FAIL with generic code. Missing transitive module `check_gitleaks_review.py` found in stage allowlist; added, new import test from exact stage copy using Python -I -B, fixed diagnostic code allowlist. Two additional regressions. This is a confirmed stage preparation defect; final live failure cause and correction require repeated CI; version unchanged until candidate acceptance.

**Second v0.0.59 candidate correction:** CI 45459010630: 610+38=648 tests PASS, container reached `BANDIT_CONTAINER_VERSION`. Upstream Bandit 1.9.4 commit `92ae8b82fb422a639f0ed8d99e96cea769594e08`, `bandit/cli/main.py` 154–157 and 374–380: argparse formats version with `%(prog)s`, while Python -c does not reproduce the console-script name. Fixed entry sets `sys.argv[0]='bandit'`; nonzero version exit and format mismatch are distinguished. One new offline regression reproduces argparse contract; final live root cause/correction requires CI. Candidate version unchanged.

## T12.03.27 — PR result

[CI 45460535618](https://github.com/Sashido01/TESSERA/actions/runs/45460535618) PASS: 611+38=649 tests, Bandit Docker 92 Python files/167 advisory findings, host parity, clean/B307 nosec controls PASS; seven exact wheels. History 943 blobs/12,477,834 bytes/244.15s/0 findings. Tier 1 policy PASS. v0.0.58 main CI 45455978368 and tag verified; v0.0.59 merged into main, tag separate.

## T12.03.28 — integrated Bandit Docker (candidate)

Pinned NVIDIA contract: recursive root with exact exclusions or named batch, `-f json -q -ll --exclude ... --ini ... --ignore-nosec`; INI Git blob 3d1f1b039c78013871f85efee6dd92d35c89aebd, restricted snapshot, two read-only mounts, seven wheels, no network, nonroot, existing resource limits, bounded output/cleanup. Coverage and report type verification, remap only known paths, discard raw code, receipt of actual scan. NVIDIA requires issue_text, which may contain input-derived data; raw report not published. Six offline regressions; live clean/B307, excluded test, ignored skill .bandit/nosec and policy require CI. No host fallback; standalone parity retained. T12 PARTIAL.

## T12.03.28 — PR result

[CI 45465436002](https://github.com/Sashido01/TESSERA/actions/runs/45465436002) PASS: 617+38=655 tests; integrated Bandit Docker clean/B307/ignored skill INI and nosec/excluded test/source controls PASS, Tier 1 policy PASS. Standalone Bandit 94 Python files/175 advisory findings (2 HIGH B324, 20 MEDIUM B108, 153 LOW), exact host parity. History Docker 947 blobs/12,654,872 bytes/197.37s/0 findings. v0.0.59 main CI 45465154352 and annotated tag verified; v0.0.60 merged into main, tag separate.

## T12.03.29 — Scanner configuration SHA-256 (candidate)

Two B324 findings: SHA-1 was used to compare Git blobs of Semgrep and Bandit configurations. Both now pin exact SHA-256 and size (semgrep_rules.yaml 3376 bytes, `fff4537f6679a52c48e024e001b73e163b24587635a028e5c012583f19876abf`; bandit.ini 355 bytes, `f96ccbcabbdb99f6f6835bac26ee33f92f35fa1c53ee53694668bfac04517387`) from pinned NVIDIA commit 5625c2534bf266f810aea489ffbe69da0bb2645e; independently recomputed Git blob OIDs match upstream. Git blob remains provenance, not configuration security digest. Actual installed wheel checks retained in live controls. Four local exact upstream byte tests PASS; two new repository offline regressions; actual Bandit result and full CI require verification. No suppression or scanner rule change. Native historical Git SHA-1 object identity unchanged. T12 PARTIAL.

## T12.03.29 — PR result

[CI 45468107315](https://github.com/Sashido01/TESSERA/actions/runs/45468107315) PASS: 619+38=657 tests. Bandit 94 files/173 findings, HIGH B324 2→0, MEDIUM20 LOW153, exact host parity. Live SHA256 configuration controls and Tier 1 policy PASS. History Docker 958 blobs/12,955,181 bytes/215.04s/0 findings. v0.0.60 main CI 45467866557 and annotated tag verified; v0.0.61 merged into main, tag separate.

## T12.03.30 — safe Bandit coordinates (candidate)

Standalone Bandit host and Docker reports include only snapshot-confirmed public relative filenames, bounded source line numbers, rule/severity/confidence/scope; no raw code, issue_text or other scanner metadata. Deterministic order, maximum 1000 primary locations, separate unresolved/omitted counts without changing total findings, exact parity including coordinates. Six offline regressions (5+1); actual coverage and finding inventory require CI. Preparation for per-site triage, not remediation of 20 MEDIUM/153 LOW. T12 PARTIAL.

## T12.03.30 — PR result

[CI 45470763020](https://github.com/Sashido01/TESSERA/actions/runs/45470763020) PASS: 625+38=663 tests, 94 Python files/173 findings, all 173 primary locations, unresolved/omitted 0, exact host parity, HIGH0 MEDIUM20 LOW153. History Docker 969 blobs/13,244,932 bytes/160.31s/0 findings. v0.0.61 main CI 45470561925 and tag verified; v0.0.62 merged into main, tag separate.

## T12.03.31 — standalone SkillSpector Docker (candidate)

Exact 74 distribution inventory (CI 45468107315, including bootstrap pip), existing hash-pinned wheel installation and pip check retained; streaming SHA256 of package/source trees, bounded file counts/sizes, no-follow and identity checks; stage only skills/fixtures/minimal trusted tools, two read-only mounts, Python -I -S -B, no network/nonroot/cgroups 1 GiB/2 CPU/64 pids/64 MiB tmpfs, no LLM, bounded output and cleanup. Actual SkillSpector 2.13.7 version, clean/P1 fixtures, exact normalized host parity and snapshot/package preservation require CI. Eight offline regressions (7+workflow guard). Bootstrap pip inventoried, not a separate hash-pinned wheel; ABI/native advisories, daemon races and resource exhaustion not proven. Integrated SkillSpector remains host. T12 PARTIAL.

## T12.03.31 — PR result

[CI 45475253034](https://github.com/Sashido01/TESSERA/actions/runs/45475253034) PASS: 633+38=671 tests; SkillSpector Docker 74 distributions/14109 files/2128 dirs/252237592 bytes, clean/P1, exact host parity, source/package preservation PASS. Risk22, coverage100%, seven MEDIUM, zero suppressed. Bandit 96 files/177 findings (HIGH0 MEDIUM20 LOW157), all coordinates. History 981 blobs/13566473 bytes/267.05s/0 findings. v0.0.62 main CI 45474929540 and tag verified; v0.0.63 merged into main, tag separate.

## T12.03.32 — integrated SkillSpector Docker (candidate)

NVIDIA static-only exact CLI contract; current skill or two control fixtures only, no baseline/LLM/remote inputs. Existing verified 74-package runtime, streaming fingerprint, two read-only mounts, no network, nonroot and cgroups 1 GiB/2 CPU/64 pids. Validate complete coverage/zero suppression/static provenance of original JSON before forwarding to NVIDIA; raw JSON remains private process-to-process, not published or claimed secret-free. Normalized report receipt per skill, clean/P1/reject-scope controls, bounded cleanup. Five offline regressions; live integration requires CI. Upstream staged artifact roots not yet supported (fail closed), current skill has no artifact dirs. Semgrep remains host. T12 PARTIAL.

## Semgrep exposure reduction — candidate 0.0.121

PR CI 47772235134 reported eight OSV IDs in Semgrep 1.182.0: mcp (5), opentelemetry-api (2), wcmatch (1). Official advisories describe cross-origin redirects, HTTP session exhaustion, OAuth credential destinations, schema reference fetch and bearer audience (MCP); traceparent/tracestate resource exhaustion (OpenTelemetry); multi-star glob ReDoS (wcmatch). Sources: https://github.com/advisories/GHSA-5h93-6whr-6q8j, https://github.com/advisories/GHSA-84m7-p3x7-pcfv, https://github.com/advisories/GHSA-qx49-fqc8-xw99, https://github.com/advisories/GHSA-rwrf-2pqf-9j8j, https://github.com/advisories/GHSA-w4fh-qvv9-3v23, https://github.com/advisories/GHSA-mf5v-w3w3-f6cg, https://github.com/open-telemetry/opentelemetry-python/security/advisories/GHSA-xcq7-p3pf-p88h, https://github.com/advisories/GHSA-53pm-wgxf-c6qf. These are CI tool dependencies, not runtime skill dependencies; neither CVE remediation nor call unreachability is claimed.

The adapter uses the existing pinned Docker image: exact NVIDIA Code Risk arguments (upstream 5625c2534bf266f810aea489ffbe69da0bb2645e), two read-only mounts (verified snapshot and hashed environment), nonroot/no network/no caps, 1 GiB RAM/2 CPU/64 PIDs, bounded output and deadline, container cleanup, no host fallback. Native entrypoint and normal pysemgrep fallback remain inside isolation; rules hash, exclusions and findings are preserved, unknown paths/arguments refused. Packages are compared before and after. Positive/negative scanner controls and live integrated CI are required. TOCTOU, native binary vulnerabilities, dependency call reachability, other OSes and hard aggregate disk quota are not proven. Do not blindly change the upstream lock. G09 PARTIAL.

## 8 December 2026 — Semgrep advisory applicability in verified CI

Exact main 92f8bb2412172e6f4c904259da6a34f604b36a48, [CI 48064800977](https://github.com/Sashido01/TESSERA/actions/runs/48064800977), catalog job 147471890273: DEPENDENCY_REVIEW_EXECUTION_PASS, 8 advisory IDs in three packages (not 8 demonstrated exploitable paths). Semgrep 1.182.0; mcp 1.29.0, opentelemetry-api 1.37.0, wcmatch 8.5.2. FULL_TIER1_EXECUTION_PASS: semgrep_isolation=DOCKER_RESTRICTED_SNAPSHOT; clean, detection, coverage, fixture_preserved PASS; raw policy FAIL all four skills.

| Advisory (GHSA) | Exposure condition | Reviewed boundary and residual limits |
| --- | --- | --- |
| [5h93-6whr-6q8j](https://github.com/advisories/GHSA-5h93-6whr-6q8j), [qx49-fqc8-xw99](https://github.com/advisories/GHSA-qx49-fqc8-xw99) | MCP HTTP redirects / OAuth credentials | Adapter permits no HTTP/MCP client invocation, passes no credentials; network=none. |
| [84m7-p3x7-pcfv](https://github.com/advisories/GHSA-84m7-p3x7-pcfv), [w4fh-qvv9-3v23](https://github.com/advisories/GHSA-w4fh-qvv9-3v23) | Stateful HTTP server / bearer audience | MCP server command excluded by adapter. Upstream commands/mcp.py blob 100d34921f2ad69244a64674add92e572ca0811d. |
| [rwrf-2pqf-9j8j](https://github.com/advisories/GHSA-rwrf-2pqf-9j8j) | MCP client tool result schema references | No normal MCP client session in the permitted scan contract; network=none does not prevent reads inside permitted mounts. |
| [mf5v-w3w3-f6cg](https://github.com/advisories/GHSA-mf5v-w3w3-f6cg), [xcq7-p3pf-p88h](https://github.com/advisories/GHSA-xcq7-p3pf-p88h) | Traceparent/tracestate resource exhaustion | Upstream telemetry.py blob defc43e21fb8341e4ca99c27907b563f9db767b4, lines 397–405: extracts env trace/span IDs; adapter does not forward these or expose a network service. |
| [53pm-wgxf-c6qf](https://github.com/advisories/GHSA-53pm-wgxf-c6qf) | Glob ReDoS with multi-star patterns and untrusted names | Upstream target_manager.py blob 4d9be703650dbe5c878e347a0d9581936acb734f: rule path globmatch lines 1037–1051; empty rule includes/excludes leave candidates unchanged. Six pinned rules have no paths include/exclude (blob 3ef2067b69ef50f09b39c933771f751bc227b3db). Exact tree has 115 skill blobs, longest path 62 characters and component 26, no .semgrepignore/.gitignore inside skills. CLI exclusions fixed; other internal glob paths not excluded. |

Adapter blob 5b697071f9024bb103aefb03d7ad1073c993e622: --version or scan with exact local rules and fixed flags/excludes only; no network, read-only, nonroot, no caps, 1 GiB RAM/2 CPU/64 PID, 95 s deadline plus cleanup. Reduced exposure, not proof of all call paths unreachable or CVE remediation. Patched versions per advisories: mcp 1.30.0 (bearer audience also needs server settings), opentelemetry-api 1.45.2 for both, wcmatch 11.2. NVIDIA SkillEvaluator v1.2.0 and v1.4.0 official Semgrep locks identical (blob 11859086088d6720e5f4f303de0740a4830b065b). Do not arbitrarily replace the hashed lock. G09 PARTIAL: reachability, other native risks and reviewed upstream lock update remain.
