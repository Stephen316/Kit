# Typed sketch external-reference candidate

`SketchExternalRef.py` is a research candidate for identifying an origin-point
peer in a native sketch. It uses the configuration-seeded typed archive graph,
class definitions or their mapped references, the point and wrapper records,
the actual local-part owner, the typed feature and point handle, and the bound
reference text. Unsupported or ambiguous records hold. The input is source
bytes, an integer native sketch ID, and a `sketch-native-marker` provenance
span. The result reports the target and exact typed point and nested object
boundaries; it does not treat the marker span as a typed record boundary.

With reader revision `1a79a30326a9d241f4a913b9d3ac23ccf77114a8`, the
following commands run the disclosed recovery sample and scan the two supplied
finished runs. The scan skips the reserved V8, P05, revolve and hidden-canary
paths, deduplicates source hashes, and checks strict receipts and source hashes.

```sh
PYTHONPATH=/tmp/reader753/src:re/automation/InferenceGrid/Authoring/Independent \
  /tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/CheckSketchExternalRef.py \
  --receipt /tmp/ladder/Output/84ae16103442db3e7561929847171c6378ea2ef3c881f2911080e15eea8c23e1/receipt.json
PYTHONPATH=/tmp/reader753/src:re/automation/InferenceGrid/Authoring/Independent \
  /tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/CheckSketchExternalRef.py \
  --runs /tmp/full2 /tmp/ladder
```

The first check identified the origin point; four actual rectangle lines held.
Damaged copies with a corrupted class reference, a wrong target name, or a
missing target also held. Two real circles in the supplied P02 strict read held.
No arc control has been established. The scan covered 289 distinct strict
receipts, including 231 sources with 244 native sketch entities: 222 `line`
entities identified; 2 `line`, 10 `native`, 2 `reference`, and 8 `spline`
entities held. The 22 holds include unsupported generations or classes and
ambiguous point associations. These counts describe only these supplied runs.

This candidate has **not** been frozen or accepted as an extrusion profile
rule. P03/P04 have not been re-evaluated with it, no v2 predictor exists, and
the 213-file regression and hidden-window validation have not been run. The
candidate depends on the pinned research reader and is not a writer or a native
acceptance claim.
