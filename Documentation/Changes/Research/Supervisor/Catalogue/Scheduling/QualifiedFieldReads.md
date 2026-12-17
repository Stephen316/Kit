# Read a field with independent evidence

Use the same frozen registry, exposure directory and validation report from
[disjoint validation](DisjointRuleValidation.md). Supply the exact native
build and a registered slot. Use a new output file.

```sh
python -B re/automation/InferenceGrid/Authoring/Independent/QualifiedRead.py --store EVIDENCE --validation VALIDATION.json --baseline BASELINE --slot hole-simple --build 34.4.1 --source INPUT.SLDPRT --output FIELD.json
```

The reader loads the frozen rule and checks the exposure ledger read-only.
It rebuilds case evidence from accepted controller objects, checks independent
ownership of each case, checkpoint, archive and resolved stream, and repeats
the native comparisons with the pinned worker before projecting the source.
It checks the source, rule, ownership and registry again before publication.
The result covers only the named fields and carries no portable conversion
or whole-document acceptance.

The original held move-body report produced no output. Four process checks
passed, including a contradictory report listing the same slot as held and
qualified. A successful independent read needs two accepted disjoint cases.

At `a3872e01c8`, two fresh simple-hole cases with five saves each
qualified the diameter field on build 34.4.1. The [separate part read](../../../../../../re/automation/Acceptance/IndependentRules/QualifiedHole.json)
returned 7.8 mm, exactly equal to its retained native reopen observation.
The separate part was selected from the existing corpus and is only a
readback check. It is not counted as a third independent qualification case.
