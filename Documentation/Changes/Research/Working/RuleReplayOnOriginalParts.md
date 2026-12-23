# Rule replay on original parts

`RunRuleReplay.py` applies one stored read rule to the exact original part and
reports which ranked gaps closed. It is the common path from a validated rule to
decoded values: the rule's pinned entry point runs unchanged, and a small reviewed
file under `Independent/Bindings` states which document field each rule field
fills, with its unit, enum names and source record. Adding a rule needs a binding,
not new decoder code.

The replay looks the rule up in the knowledge store and runs its entry in a
separate process, where every repository module it loads must be pinned. All of the
rule's fields must come from the source record of one feature. That feature's
container version, archive generation, class and schema are read from the original
part and must satisfy the rule's conditions. The replay then writes a separate
overlay. Only the records that give the reported fields are bound this way. The
midplane rule also reads the feature's sketch profile, which belongs to another
feature; the rule's own code checks that link and the overlay does not list it. The original
document, the pinned reader and `src` are not changed. Each field is reported as:

- `added`, when the reader had no value;
- `agrees`, when both match under the shared neutral comparison;
- `conflict`, which makes the replay `contradicted` and never overwrites.

It then ranks the part before and after. Generic evidence gaps never close because
a value exists. A rerun removes the earlier answer first, so a failed or
interrupted replay leaves none. Publication holds a read lock on the knowledge store
and on the rule's gate history from the last check on, so a withdrawal or a new verdict
either stops it or waits for it. Write
purposes are refused. A queue result that relied on a replay is withdrawn when its
rule is evaluated again.

A text condition such as `restrictions` cannot be read from a part. Only the rule's
own code enforces it, and the overlay lists it under `conditions_enforced_by_rule_only`.

```sh
python -B re/automation/InferenceGrid/Authoring/Independent/RunRuleReplay.py --source PART --read RUN/Output \
  --store STORE/Knowledge --knowledge SHA256 --result RESULT.json --evidence-level disclosed_disjoint
python -B re/automation/InferenceGrid/Authoring/Independent/CheckRuleReplay.py --reader-root READER --reader-revision COMMIT --output NEW_DIRECTORY
```

Exit `0` is applied, `2` contradicted, `1` refused.

## Evidence

On `Baseline`, `HeldDepth` and `Inclined` the midplane rule agreed with the reader
on end condition and depth and closed **no** gap: the reader already had both
values. The check also covers an identical repeat, a value removed from a copied
document, a changed value, a moved owner record, another part, the default blind
level, writing, a changed source, fields split over two features, a read that states
another container version, SIGKILL, a withdrawn rule and a withdrawal during publication.

This is disclosed evidence, not blind. It proves neither a repaired gap nor a
decoder promoted into `src`, and no native acceptance.
