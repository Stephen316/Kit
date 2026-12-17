# Retained evidence for the disjoint rule gate

Independent rule qualification remains held for all 12 rules. Native conversion
acceptance is not established.

Implementation `0c82684583ad94d314fac02e926a44120f4116fa` was exercised on
2026-12-16 with the pinned reader
`4a5b2156bb94a93b696080f55a1436f877cd62a3`. The registry has 12 rules from
six clean worker checkouts. The source snapshot digest is
`4a0bdd64abbba8659c31f9ebca841cb93c6e5f2c7ee7912316c593f4e1d96f8a`.

The completed freeze bound 38,811 identities for each worker: 3,681 normalized
planned or previously inspected cases, 2,381 controller sources, 2,381 native
checkpoints, 15,184 archive hashes and 15,184 resolved-stream hashes. The shared
conservative supplemental roster includes all retained autonomous challenges.
The database contains 232,866 worker/identity bindings. The compact frozen
record is 171,932 bytes with ordinary JSON spacing, below the metadata limit.
Its identity is
`45bb1e41f156d262972dc761d37b8bd7bea0671f01c5b7372670aadec123fc93`.

Two fresh command processes ran `verify` against that baseline and the owner
snapshot. Both exited with code 3 and produced byte-identical reports, with
zero qualified rules and 12 held rules. Every matching retained case was
already exposed. Each held rule still requires two disjoint native cases with
complete independent field edits. The gate does not own native capture.

A separate smoke run selected one already exposed native baseline for each
registered rule. It executed the pinned registry projection twice per input
and compared its complete field roster, units and values with the independently
reopened native owner. All 12 passed. These checks cover the real projection
subprocess and measurement boundary; they do not establish disjoint validation
or promotion readiness.

The [machine-readable summary](RetainedEvidence.json) binds the registry,
implementation source hashes, reader pin, exposure inventories, source and
checkpoint hashes, projection fields, held counts and raw report hashes.
The original reports and exposure database remain in the task worktree's
`.rescratch/IndependentValidation` directory. They are local evidence, not
hosted fixtures. No vendor application or live supervisor was changed.

Planning freshness, formatter and diff checks passed. The added command-process
refusal cases enter the existing complete-suite merge-queue path; their execution
and native queue acceptance remain pending. A broader SDK or native conversion
qualification is not claimed.
