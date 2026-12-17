# Resolve the build and compare retained field values

Omit the build and slot for a retained part in the frozen training set.
Use the same exposure ledger and report as [automatic rule selection](SelectQualifiedRule.md).

```sh
python -B re/automation/InferenceGrid/Authoring/Independent/QualifiedRead.py --store EVIDENCE --validation VALIDATION.json --baseline BASELINE --source INPUT.SLDPRT --output FIELD.json
```

The reader matches the full archive hash to a unique native checkpoint
in the frozen catalogue. It rebuilds the accepted capture, checks the
exact build in the measurements and selects a rule independently of the
capture recipe. After projection it reopens the evidence, checks the
recipe and worker exposure and compares every registered value with
the recorded native observation. The input remains training evidence.
The separate disjoint checks still run before publication.

A file outside that roster needs an explicit known build. A measured
field does not qualify a complete model or a new build.

The [process results](../../../../../../re/automation/Acceptance/MeasuredSource/Evidence.json)
at 8462b91fa8 cover four renamed inputs. The inferred build was
34.4.1. All five fields matched both the explicit reads and native
observations. A one-byte change, unregistered archive, empty file and
unknown registry produced no output.
