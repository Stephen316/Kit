# Research rule knowledge store

`re/automation/InferenceGrid/Authoring/Independent/GapKnowledge.py` is a
read-only research registry for the round-2 knowledge and RuleGate verdict
contracts. `add` imports the exact bytes of a candidate JSON record by SHA-256;
`apply` imports an exact-shape verdict naming that hash and its evidence level.
The shared [gate contract](RulePromotionGate.md#contract) defines both shapes. SQLite stores the
immutable objects and the separate candidate and verdict indexes in one fully
synchronous transaction. Idempotent concurrent additions and interrupted
transactions cannot publish an indexed half-object. The store is trusted local
research state: it authenticates content, **not** the author or scientific
validity of a verdict. Do not apply a synthetic or untrusted verdict to a real
store.

## Existing stores

- `ResearchRules.py` projects specific authoring workers' learned rules and
  rechecks their individual proof formats. Its worker-specific registry is not
  an immutable generic knowledge and gate-verdict store.
- `FieldRoster.py` runs the field supervisor and reconciles a particular frozen
  qualification against captures; it does not publish contract knowledge.
- `IndependentRules.py` operates the exposure/validation workflow and its
  SQLite store. `FreezeRules.py` snapshots that workflow's worker exposures,
  pins and held status; these depend on supervisor-specific registries and are
  not a general content-addressed candidate/verdict store.
- `RuleRoster.py` extracts required field names from enabled worker rules; it
  is an omission check, not a knowledge registry.
- `PromoteSketchCounts.py` proposes a specific reader code patch after a
  pattern replay. It stores neither immutable verdicts nor transitive rule
  dependencies, and its patch is not evidence of general qualification.
- `re/data/` contains machine-readable observations and maps, not a
  transactional, invalidating registry. `re/solidworks/records/` contains
  valuable proofs, notes and targeted verifiers, but has no shared transactional
  knowledge index or machine-enforced gate lifecycle. These remain evidence,
  not automatically validated rules.

The registry deliberately does not replace those tools or interpret their
individual proof formats. A separate RuleGate must evaluate the evidence.

## Usage and boundaries

```sh
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/GapKnowledge.py --store /tmp/knowledge add /tmp/Candidate.json
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/GapKnowledge.py --store /tmp/knowledge apply /tmp/Verdict.json
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/GapKnowledge.py --store /tmp/knowledge lookup extrusion /tmp/Conditions.json
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/GapKnowledge.py --store /tmp/knowledge show KNOWLEDGE_SHA256
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/GapKnowledge.py --store /tmp/knowledge check
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/GapKnowledge.py --store /tmp/knowledge use extrusion /tmp/full2/Output/READ_DIRECTORY --feature-id FEATURE_ID
```

Knowledge uses the contract fields, with required local extensions
`reader_root` (absolute checkout), `reader_files` (nonempty relative
`{path,sha256}` pins), optional `dependencies` (`{rule_id,knowledge_sha256}`),
and optional `entry_point` (`{path,function,arguments}`). Exactly one argument
must be `"$document"`; it is replaced by the verified neutral document. The
entry point and all imported repository implementation modules must be pinned
in `implementation`. Inputs and store must be trusted: a validated entry point
is Python code and can execute with the caller's privileges. Use a clean reader
checkout at the pinned revision. Evaluation paths are repository-relative or
absolute, and are hashed on each lookup. The candidate record's exact file
bytes, not a reserialized JSON form, define its SHA-256.

Validated disclosed-disjoint evidence is refused by default; pass
`--evidence-level disclosed_disjoint` to `lookup` or `use` to opt in to that
research evidence. Writing is always refused.

Lookup compares every declared condition exactly and rejects missing or
unsupported versions, duplicate conflicting rule IDs, unresolved, changed,
held or contradicted dependencies, recorded counterexamples, and read rules
requested for writing. A dependent rule must declare every dependency condition
with the same value and type.
All validated-verdict and candidate evidence, implementation pins, reader pins and the
clean reader revision are rechecked; dependency invalidation is transitive.
A held or contradicted verdict prevents use even if an earlier verdict was
validated; such a negative verdict can be recorded with no evaluations or
with unavailable evidence because it only restricts use. `check` returns
exit 2 when any candidate is refused. A refused lookup or use exits 1 with a reason. The store never itself promotes a rule
or evaluates the science behind a verdict. Conflicting records cannot replace
one another in place; give a revised rule a new ID or use a new store.

`use` checks a strict finished read's source, document and reader receipt,
resolves the selected feature's native class and schema with the pinned
`ClassIdentity.py`, and derives container version and generation from the
read. It refuses unresolved identities or conditions it cannot derive; it
never guesses a class or schema. It calls the pinned entry point only after
lookup, and rechecks the read and knowledge before returning. Implementations
and evidence must remain controlled against concurrent external modification.
The result is research-only, never authorization for writing, publication,
or native acceptance.

## Process verification

Run the companion process check with a new output directory and the disclosed
P03 finished reads and pinned reader checkout:

```sh
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/CheckGapKnowledge.py --output /tmp/gap-knowledge-check --reads /tmp/full2/Output --reader-root /tmp/reader753
```

The check converts the P03/P04 retained reports into training evaluations and
creates `Candidate.json` for the extrusion comparator with unresolved native
identity and no validating verdict. Its `use` must refuse.
A separately labelled **synthetic** candidate and verdict exercise the accepted
path using an independently resolved comments-folder anchor solely to test
plumbing; this is not evidence that the extrusion rule applies to that class.
The Linux process check exited 0 against `/tmp/full2/Output` and reader revision
`1a79a30326a9d241f4a913b9d3ac23ccf77114a8`. It exercised unsupported and
missing conditions, a writing request, mismatched implementation and reader
hashes, changed synthetic evidence, transitive dependency invalidation, held
and contradictory verdicts, recorded counterexamples, four concurrent additions,
and SIGKILL after an object insert but before index insertion. The killed
transaction rolled back, integrity remained `ok`, and retry succeeded. It
requires no SOLIDWORKS or model provider. This is not independent extrusion
validation or native acceptance.
