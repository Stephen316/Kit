# Saved SOLIDWORKS point-distance records

The saved-source generation-19000 reader admits the measured `sgPntPntDist` schema-1 body in the sketch `val_g2` array. The decoder reads its inherited value-dimension prefix, two entity handles, four unsigned 16-bit words, null plane reference and vector. It preserves the wire words rather than replacing them with the loader's runtime fixups.

This is a bounded native-record decoder addition. It does not qualify a feature family or complete a document. The independently owned scale grammar and other unknown feature/reference records remain separate obligations.

## Admission and use

The existing typed saved-source reader selects this grammar only for ordinary generation-19000 part data with saved-source reading enabled. The measured `moSkDimHandleValG2_c` schema-1 reference uses the same common serializer as existing radial handles and is admitted behind the identical gate. No command, vendor runtime or external configuration is added. Cold reading, other generations, other concrete value-dimension classes and non-null distance planes retain explicit refusal.

The raw fields remain native record evidence. This change does not invent portable dimension semantics, remove retained bytes, drop unresolved findings, or generate native CAD output.

## Actual evidence

The exact-host `sldmodu.dll` build 34.4.1.1011 has SHA-256 `2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99`. Its checked RTTI maps the concrete `sgPntPntDist` and its `sgValG2Dim` base to the same serializer, `0x4c59d120`. The counted-array helper `0x4c59efa0` reads an unsigned 16-bit count followed by non-null objects of that base family. The inherited `sgValDim` serializer is `0x4c59cb20`. Both read and modern store paths establish the body order. Private vendor listings and binaries are outside the checkout and are not publication artifacts.

A research prototype decoded two complete distance records in each training and held-out fillet archive. A fresh process using the actual production files, without grammar overrides, reproduced every field and exact span in 2.6641973 seconds. Two circle controls continued to parse unchanged. The fillet graphs correctly stopped at the next unknown `moSkDimHandleValG2_c` schema-1 reference. No native process was started, and no captured archive or store was changed.

These are intermediate source-bound process results. The final source-pinned production check also completed all four reference-handle records. Its next refusal is the unrelated `Fillet_c` schema-1 feature. Two fresh SDK processes then read 64 authenticated archives: all 62 new cohort archives plus two authentic unknown-code controls. Every public document was byte-identical across the pinned baseline and candidate, canonical semantic digests matched, and all unresolved findings, native comparisons and cold-reader outcomes were unchanged. Typed traversal advanced in 46 archives, reading 92 point-distance records and 92 reference handles. Six altered linked-stream controls refused unmeasured schema, unadmitted base class, null array element, non-null plane, truncated vector and wrong generation. Original databases and results retained their recorded hashes. The initial combined command exited 1 after successful SDK comparison because a fixture expected a later null diagnostic. A follow-up fixture expected a later version diagnostic. Both inputs had already been strictly rejected by existing guards; the expectations were corrected and only the remaining checks were rerun. The read-only final seal verified the retained outputs and exact current SDK fingerprints, without redecoding. All fourteen original cases remain decode-unresolved and nonportable. See the [task register](../../../../../../re/automation/Acceptance/SketchG2Decode/Task.json) and [findings](../../../../../../re/automation/Acceptance/SketchG2Decode/Findings.md).

The real process coverage is enrolled in the existing shared merge-queue suite as `PointDistanceTests.py`. Its existing Git-blob baseline fixture accepts an explicit revision and preserves its prior default. No workflow, runner or gate is added or bypassed. See [process evidence](../../../../../../re/automation/Acceptance/SketchG2Decode/ProcessProof.json) and the [headless-script exit gotcha](../../../../../Gotchas/Research/Tools/GhidraHeadlessScriptErrorsKeepExitZero.md).


## CI metadata repair

The CI naming repair renames only the helper and its module from `PointDistanceRules` to `DistanceRules`; a syntax-tree comparison verifies that declared substitution against runtime `5886b8f384b2c4e1d92af6c5b0d4a3c904bec51a`. A fresh real reader process then repeated all four training and held-out controls: both circles parsed, four point-distance records and four reference handles completed, and both fillets retained the next `Fillet_c` refusal. The 64-archive preservation proof remains bound to the earlier runtime and was not rerun or relabelled.

The unchanged planning generator rebuilt all nineteen views from exact committed LF input blobs with process-local UTF-8 enabled. Its check passed. Only four generated files differed; three inherited/current source hashes were stale. The fixture-formatted Links input is 156951 bytes, below the unchanged 160000-byte limit. The remote generated-budget check remains required and was not executed locally.


## Accepted CI rollout compatibility

This older stacked branch lacked the CodeQL workflow required by the current trusted CI aggregator. The compatibility repair adopts `.github/workflows/CodeqlPullRequest.yml` byte-for-byte from accepted main revision `32d8c3821b75b0e9fafede72fca0f4ab6b4b735e`, blob `b93a1bb8f213cb967b52ce32153b53d3971c82e5` (PR467). It adds only that workflow's canonical job-registration block to the existing CI allowlist. Existing PR and queue jobs, trusted classification, analysis outcomes and security gates remain required. The workflow loads the selector and enforcement tools from accepted default-branch policy. This is rollout compatibility, not a decoder capability or security exemption. Actual workflow validation remains remote.
