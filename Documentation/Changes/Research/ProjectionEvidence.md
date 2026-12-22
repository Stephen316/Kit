# Auditing projection field coverage

After disclosure, run the following command from the research checkout with its Python environment. Supply the original [reserved score](ProjectionScoring.md) and owner file, their independently retained SHA-256 values and an unused output path.

```powershell
python -IB re/automation/InferenceGrid/Authoring/Independent/ProjectionEvidence.py Result.json Owner.json Fields.json --score-sha256 $scorePin --owner-sha256 $ownerPin
```

The audit checks the version 7 reservation digest, completed owner record, four programs, two disjoint pairs, repeated archive identities and recorded regression counts. It recomputes pair and case decisions from the recorded graphs and typed traces. Each field lists its switches and baseline misses separately from its rule status. See [absent switches](../../Gotchas/Research/AbsentParent.md).

Two process replays per score produced identical output on Windows. The first score (`d173a1ac`) held both support cases. Its curve source switch improved while the rule stayed held. The second (`ab17c9fd`) improved support and curve source with 24 matching nested links across eight saves. Both left direct plane parent switches untested. Four unresolved graph differences per case remained in the second comparison. Both reports preserved 48 input lists and recovered 22 across 18 exposed training saves. Each run refused overwriting its output and rejected twelve invalid inputs covering pins, scope, completion, training overlap, save identity, program, traces, pair decisions, field credit and regression totals.

This is a historical consistency check. It trusts the supplied pins and does not reopen CAD files, authenticate the original collection, recompute exposure history or replace the original scorer. Keep the results in the private evidence directory. No model input, new capture, independent qualification, publication or conversion acceptance follows from this report.
