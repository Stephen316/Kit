# Retained extrusion direction and operation comparison

`re/automation/InferenceGrid/Authoring/Independent/RetainedExtrusion.py` compares
previously disclosed SOLIDWORKS P03 and P04 captures with the reader's neutral
JSON, without a CAD process. It analytically sweeps the decoded rectangular
profile in its decoded frame and computes volume and first moment for an
axis-aligned box and, when present, a single rectangular cut. It compares native
world curves, support name when supplied, feature type, signed direction,
termination, depth, volume and centre of mass. It reuses the existing native
semantic comparator's relative `1e-9` and absolute `1e-6` tolerances. Native
cut direction is interpreted relative to the native face normal; the native
reverse flag and the neutral reversed flag do not have the same meaning for a
cut. The decoded face support is checked by the measured world curves even
when the native support name is absent.

The comparator pins the entire capture through a caller-supplied trusted receipt
hash, checks the measurement and source hashes, every reopened save and both
stock controls, and binds each neutral document to its reader receipt and source.
It refuses missing, extra, changed or duplicate controls. A caller must obtain
the receipt pin independently of the folder being checked. It requires complete
reader output and reader revision from one unchanged reader. It does not qualify
an arbitrary rectangle, an unsupported end mode, a non-cardinal frame, a draft,
or more than two features. It does not establish general reader correctness.

## Reproduce

These commands use the retained `1a79a30326a9d241f4a913b9d3ac23ccf77114a8`
reader outputs under `/tmp/full/Output`. Use new output paths.

```sh
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/RetainedExtrusion.py \
  re/automation/PairedCaptures/P03/solidworks-db1390476325 \
  --receipt-sha256 f2308ae749f3d739746301873a49e997e2cf494f9d459e954403b66b17e22a94 \
  --reads /tmp/full/Output --reader-revision 1a79a30326a9d241f4a913b9d3ac23ccf77114a8 \
  --output /tmp/p03-extrusion.json
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/RetainedExtrusion.py \
  re/automation/PairedCaptures/P04/solidworks-c1986308375a \
  --receipt-sha256 7fd2fffa3c690998753a80cab81da2f1c2446c9fcec39574e3983a7f4345cae5 \
  --reads /tmp/full/Output --reader-revision 1a79a30326a9d241f4a913b9d3ac23ccf77114a8 \
  --output /tmp/p04-extrusion.json
```

[Recorded P03](../../../../re/automation/Acceptance/RetainedExtrusion/P03.json)
contains 8 controls and 64 matching checks; [P04](../../../../re/automation/Acceptance/RetainedExtrusion/P04.json)
contains 11 controls and 142 matching checks. The measured baseline volumes
are 8000 and 7680 mm³ respectively. For P03, reversed direction, a different
support plane, and swapping create for cut are rejected by 8/8 controls; using
the baseline depth instead of the decoded edited depth is rejected by 1/8.
For P04, reversed direction, a different support plane, and replacing cut with
join are rejected by 11/11; baseline depth substitution is rejected by 1/11.
The alternatives affect the final extrusion only; the plane competitor is the
first other principal frame, not every possible wrong frame. These are bounded
physical counterexamples, not exhaustive exclusion of all competing models.
Through-all uses the actual decoded end mode, not a substituted blind depth.
The disclosed controls contributed to this rule; these results are not blind
validation. Correlation alone does not promote the decoder rule to confirmed.

[Refusal evidence](../../../../re/automation/Acceptance/RetainedExtrusion/Refusals.json)
records separate process runs: changing the measurements without changing the
receipt and deleting a native control each exited 1 and created no output.

## Independent measured material

The `ExtrusionPrimary` and `CatalogueEndModes` fixture manifests describe
separate captured sources and native depth/end-mode observations, but their
listed modes are outside this comparator's single-sided rectangular scope and
the fixture manifests do not contain the full native geometry measurements.
`SavedEdit20261207` contains separately captured, source- and measurement-pinned
saved-reopen observations. Its Case01 was not used while writing this rule.
After freezing the comparator, one evaluation on that independent saved edit
was **held** because its seven-line profile is not a rectangle; no measured
geometry prediction was made. [The separate result](../../../../re/automation/Acceptance/RetainedExtrusion/Independent.json)
records the source, measurement, neutral and frozen-rule hashes. Its neutral
hash is over sorted, compact JSON. This is not a successful held-out
qualification. The measurements have previously been exposed for other research,
so no broader blind-validation claim is made.

All reports retain `publication: false` and `native_acceptance: not_established`.
No SOLIDWORKS, provider, vendor binary, writer, native acceptance, or application
rebuild ran in this work. Live project synchronization and broader CAD success
criteria remain outside this local, bounded evidence.
