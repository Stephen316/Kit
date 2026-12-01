# Dependency quality classifications

The owner authorized nine dependency-only CodeQL quality rules as advisory on
1 December 2026. All security, first-party and unclassified findings still block.
The query suites and original SARIF remain unchanged.

The queue rebuilds pinned board assets and checks exact committed bytes. The
bundle manifest binds the build source, package lock, assets and source map.
Only lines exclusively mapped to one locked dependency qualify. Mixed, unmapped,
unknown, stale or missing provenance fails closed. Findings with security tags
or severity metadata never qualify. CodeqlEvidence artifacts retain original
SARIF and CodeqlClassification.json with rule, location, message and dependency.

Run `python3 -m tools.Security.Codeql.CheckFindings` against CodeqlResults after
verifying the exact build. Existing process coverage checks dependency advisory,
first-party/security blocking and missing/stale-map rejection. Static checks and
locked asset generation pass locally; hosted classification and native queue
acceptance remain pending. No local process cases have run.

Candidate 45fd4d52cdbf9626d2602bb8f8e82ba33d58ecd8 retained all findings as
blocking because CodeQL stores query metadata in SARIF tool extensions. Exact
component-aware rule resolution now handles that format; unresolved or duplicate
metadata still cannot qualify. Extension-format process coverage is included.

The classifier writes its summary to fixed CodeqlSummary.md. The workflow appends
that file to the native summary channel while preserving the classifier exit
status. No environment-selected path reaches a Python write operation.

Candidate 5f404aa896ffcbc74eb74faf4dc59b4aad946c0d passed the security gates
and exposed process-fixture mismatches. Shared-ledger cases now exercise the
$100 boundary, last $1.20 reservation and idempotent settlement. The publisher
fixture supplies actual changed-line context for blocking findings. Scoped
packet coverage distinguishes compact no-model packets from full prompts.
Static checks pass; fresh full-suite acceptance remains pending.

Candidate 71368acf2620c881a4930e9d195a4bfe88184e3d exposed accidental pytest
helper collection and remaining review-process fixture gaps. Helpers no longer
use the collected Check prefix, comments pagination has a recorded response, and
Python subprocesses use safe-path mode to avoid importing sample source files.
Current-head native process acceptance remains pending.

Candidate 76e1f07e4b3caa0e868efa64bc4c190260b35c90 exposed two remaining
fixture mismatches. Budget publication now checks the active $100 daily notice.
Scoped packet cases compare reference completeness for descriptions containing
links; missing source coverage remains checked separately through input_complete
and its tamper rejection. Current candidate acceptance remains pending.

Candidate cb8d988d61aa6125f0d7c937afe256e31f4324e7 reached the scoped
collector process and exposed joined command arguments. The fixture now resolves
only the script path and passes each remaining argument separately. Existing
collector, prompt and tamper assertions remain unchanged. Fresh queue acceptance
is pending.

The runtime gotchas exceeded the 32-file directory limit at e14c03b951.
Fixture-specific notes now live under
[Runtime/Fixtures](../../Gotchas/Review/Runtime/Fixtures/FixtureCommandArguments.md),
leaving the path policy unchanged. No execution behavior changed in this move.

Candidate fa663c9e444d3d164a764a85bf9507295329f5d9 exposed the Linux
single-argument limit in runtime process coverage. The complete fixture prompt
now travels through stdin; no excerpts, scenarios or assertions were removed.
See [prompt argument limits](../../Gotchas/Review/Runtime/Fixtures/PromptArgumentLimit.md).
Current-head native queue acceptance remains pending.
