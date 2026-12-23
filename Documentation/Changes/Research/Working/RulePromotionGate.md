# Research rule promotion gate

`RuleGate.py` evaluates pinned read-rule evidence and the existing
`GapRanking.Compare` result. It publishes only `validated`, `contradicted`, or
`held`. A field verdict does not establish feature, recipe, document, product,
writing or native acceptance. Input reports are assertions by their producers;
the gate checks their custody and completeness, not whether the producer's
comparison algorithm or measurements are scientifically correct.

## Contract

`RuleContract.py` is shared by the gate and the knowledge store for knowledge
records and exchange verdicts. It requires the round-2 record keys
`schema_version`, `rule_id`, `family`, `statement`, `status`, `fields`,
`conditions`, `implementation`, `reader_revision`, `reader_root`,
`reader_files`, `evaluations`, `counterexamples`, `uncertainty` and
`write_rule`. The version is 1, status is `candidate`, and `write_rule` is
false. Reader root is an absolute clean checkout; reader files and
implementation are nonempty arrays of `{path, sha256}` relative to their
respective roots. Evaluation references are `{path, sha256, role}`, with
repository-relative or absolute paths. Conditions include `container_version`,
`generation`, `native_class` and `schema`; additional conditions are exact
matches. A schema can be a nonempty list of scalar values. The gate reads the four
named conditions from every training and validation original and holds the rule when
one does not show them. `schema` matches either the typed class schema or the
operation schema code of the same record. This shows that the part holds such a
record, not that the rule's value came from it. `RunRuleReplay.py` and
`GapKnowledge.py use` check the owning record on each part. Any other condition is
only a statement by the producer. Different file hashes also do not prove that two
captures are independent; the stated lineage has to be reviewed. Optional keys are
`dependencies`, `entry_point` and `claimed_repairs`.

The gate emits an `exchange` verdict with exactly `schema_version`, `rule_id`,
`knowledge_sha256`, `verdict`, `reasons`, `evaluations`, `evidence_level` and
`write_rule`. The knowledge hash is over the exact input record bytes. The
verdict is `validated`, `contradicted` or `held`; evidence is `blind`,
`disclosed_disjoint` or `none`. A validated verdict requires one of the first
two levels; the others use `none`. A validation evaluation must explicitly
state its level as `validation_evidence`; this is a producer assertion, not
proof that a cohort was actually blind. The store defaults to requiring blind
evidence. A caller may explicitly pass `--evidence-level disclosed_disjoint`
for research reads. Neither level allows writing or establishes native
acceptance.

Evaluation files still use version 1 with rule identity and implementation
pins, reader revision, role (`training`, `validation`, `regression` or
`negative`), lineage, rows, roster, evidence pins, `publication: false` and
`native_acceptance: not_established`. Each row identifies its source and
measurement hashes, field, predicted and measured values, match and reason.
Each row has `source_sha256`, `source_path`, `measurement_sha256`,
`measurement_path`, `field`, `predicted`, `measured`, `matched` and `reason`.
Paths are repository-relative or absolute. An archived member is identified by
`tar:ARCHIVE!MEMBER`; it is read directly without extracting files. A null
match is held with a reason; unavailable measurement paths and hashes may be
null only for held rows. Negative true means the wrong hypothesis was rejected.
Rosters must be complete, and training and validation must be source and
lineage disjoint. Validation must also be able to fail a constant answer: the rule is
held when one value that training already showed fits every validation part of a
field that varies elsewhere in its evidence, or when that is so for every field. Multiple evaluations of the same role are allowed. The shared
validator checks record, evaluation and verdict structure; the gate makes the
scientific custody and comparison decisions. The store rechecks validated
rows' source and measurement bytes as well as the evaluation bytes. A blind
verdict cannot name a disclosed validation evaluation.

## Use and additional custody requirements

Convert each retained P03 or P04 report separately. The converter checks the
report against the current commit, the capture receipt, measurements, source
roster and frozen comparison implementation; it makes **training only**:

```sh
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/RuleGate.py convert-retained --report re/automation/Acceptance/RetainedExtrusion/P03.json --output /tmp/p03-contract --reader-root /tmp/reader753
```

To evaluate, supply a knowledge record and a private durable store. Rankings
are optional unless repair is claimed; when supplied, give both. The candidate
ranking must use the record's reader revision; the baseline may use an earlier
revision. Both must describe identical nonempty original source rosters. Keep
the store across all versions of a rule; deleting or replacing it discards the
retired-cohort safeguard.

```sh
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/RuleGate.py evaluate --record /tmp/p03-contract/Knowledge.json --baseline /path/before/Ranking.json --candidate /path/after/Ranking.json --store /path/private-rule-store
```

Row paths and hashes bind every source and measurement; any additional
`evidence` pins are also checked. Implementation paths are repository-relative.
Missing files, changed hashes and missing rows are held, not passes. At least training,
validation and negative evaluations are required, with every declared field
covered for each training and validation source. Regression and negative
controls may name other fields; their rows and rosters are checked too. The record pins evaluation bytes; all files are rechecked before
publication. With multiple implementation files, `rule_sha256` is SHA-256 of
compact sorted-key JSON for the ordered implementation array; for a single
file it is the file's own hash. Producers must use the same convention.

Gap closure alone is not repair attribution. The optional knowledge record
`claimed_repairs` array contains `{ "source_sha256": "...", "gap": "...",
"field": "..." }`. A claim is accepted only if the baseline ranked gap
explicitly names that `field`, the same source's gap closed without a lost
control, and a passing validation row covers that source and field. The
existing rankings do not normally carry a field identifier, so they cannot by
themselves establish this attribution. `ranking_comparison.closed` is an
unattributed observation, not rule repair; only `credited_repairs` is credited.
No claim is required to evaluate the independent field evidence.

`GateHistory.sqlite3` is the authoritative history; its last version is the
current verdict. A separate SQLite write transaction serializes processes while
FULL-synchronous history transactions durably publish a held version before
reading inputs, then record validation lineage before evaluation. Failed or
interrupted validation lineages cannot be reused by that rule. Historical
versions remain in the database. An inaccessible or corrupt store must be
repaired by its owner. Existing `RuleGate.json` stores are refused rather than
discarding their retired lineages; a crash-safe offline migration has not yet
been implemented. The SQLite implementation has not been exercised on Windows
or on filesystems without SQLite's documented locking and durability guarantees.
Evaluations and rankings are snapshots; changes after publication require
another invocation.
Exit codes are 0 validated, 2 contradicted, 3 held and 1 for failure to publish
or convert. A held or failed attempt must not be read as the prior success.

## Run the chain

`RunRuleChain.py` gates a candidate, adds its exact bytes, applies the exact
exchange verdict and performs lookup. With `--prepare`, it makes a separate
candidate from a producer record: it checks the supplied evaluation-directory
files against their existing hashes, makes their paths absolute, adds the
specified reader checkout and a reader-file pin, and marks missing required
conditions `unresolved`. It never changes the producer record or treats an
unresolved condition as proven. The output reports both the input file hash and
the hash of the exact prepared candidate used by both gate and store. Without
`--prepare`, the given record must already satisfy the shared schema and its
evaluation references must point into the supplied directory. Both rankings are
optional; use `--before` and `--after` together. Exit 0 requires both a
validated verdict and an accepted lookup; a refused lookup exits 3.

```sh
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/RunRuleChain.py --record re/automation/Acceptance/SecondFamilyMidplane/Knowledge.json --evaluations re/automation/Acceptance/SecondFamilyMidplane --store /tmp/rule-chain-midplane --prepare --reader-root /tmp/reader753 --evidence-level disclosed_disjoint
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/RunRuleChain.py --record re/automation/Acceptance/IndependentExtrusion/Knowledge.json --evaluations re/automation/Acceptance/IndependentExtrusion --store /tmp/rule-chain-extrusion --prepare --reader-root /tmp/reader753 --evidence-level disclosed_disjoint
```

The Linux runs of these retained inputs returned `validated` at the explicitly
`disclosed_disjoint` level and an accepted opt-in lookup for midplane; default
blind lookup refused it. The extrusion run returned `held`, including 213 held
qualified sources and four excluded sources, and lookup refused it. Its input
also lacks training, explicit validation-level metadata and required identity
conditions; none was invented. The committed extrusion evaluations also pin an
older harness and `GapRanking.py` than the current checkout. A fresh replay
reproduced the same 213 held and four excluded observations with current harness
pins; no stale pin was silently upgraded. The midplane lookup does not provide an executable entry point or establish writing,
blind qualification, native acceptance, or product support.

A resumed invocation uses the stored gate attempt and idempotent store writes.
Gate history is shared across candidate versions of the same rule so a failed
validation lineage remains retired. An interrupted gate attempt without a published exchange becomes held rather
than reusing the exposed validation lineage. After a completed validation,
changing an evaluation or its source or measurement makes lookup refuse it.
Keep the original inputs and store under trusted control.

## Verification

```sh
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/CheckRuleGate.py --output /tmp/rule-gate-check
```

The gate process check converts both committed reports and holds the
training-only records. It also exercises synthetic passing and disclosed
fixtures, contradictions, refusals, a killed process immediately before
publication and an input mutation. Separate Linux process runs killed the chain
after gate, apply and lookup; each resumed to the disclosed midplane result. A
changed copied validation file caused lookup to refuse. The copied/mutated
fixtures are not real independent validation. Windows process locking, forced
termination and recovery still require execution on Windows; no vendor process
or native acceptance was run.

## What the gate recomputes

- Each row's `matched` value must agree with its own `predicted` and `measured`
  values, using the shared neutral comparison. Curve inventories are unordered.
  Metre values are compared in millimetres, so the tolerance keeps its meaning.
  Empty or null values, at any depth, never support an outcome.
  A `negative` row must disagree. A row that contradicts itself is held.
- Validation sources must not appear in training or regression evidence, or in
  negative evidence from another campaign. Wrong hypotheses may be scored on the
  validation cohort itself when they name the same lineage.
- Sources of a failed validation stay retired for that rule even if the campaign
  is renamed. Training and regression sources stay disclosed.
- The knowledge store repeats these checks when it stores a `validated` verdict
  and on every lookup. A verdict file alone never validates a rule.
- `RunRuleChain.py` withdraws a rule before evaluating it again. An interrupted
  attempt stays refused until the same command finishes.

- A stored `validated` verdict names the gate history that published it. Every
  lookup requires it to be that history's latest result, so an old verdict file,
  a later failed attempt, or a store from before this rule refuses. Rerun the
  chain to record the history again, also after moving a store.
- Each attempt records the sources it read before it concludes. The chain also
  passes the other rules' gate folders: a cohort that failed for one rule of a
  family cannot validate another, and cohorts disclosed to one cannot be `blind`
  for another. A different family name or store folder is outside this check.

Retired cohorts are enforced by the gate, not by a lookup. Stores and workers are trusted local
processes; none of this authenticates a hostile writer. Repair credit is decided
by the gate from both rankings and is not repeated at lookup, which says so for
any rule that claims repairs.
