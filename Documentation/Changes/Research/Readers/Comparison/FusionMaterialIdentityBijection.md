# Verify a Fusion restored material identity mapping

Run `re/automation/MaterialBijection.py` for one Fusion part body with one typed material record.
Supply the two strict neutral snapshots, the candidate and fresh restored-reopen measurement stages, and independent SHA-256 pins for all four files.
Declare the exact material identity from each input.
The saved stages must bind the candidate archive to the restored archive and identify separate application processes on the same build.

```sh
python -B re/automation/MaterialBijection.py \
  --first OriginalNeutral.json --first-sha256 ORIGINAL_JSON_SHA256 \
  --second RestoredNeutral.json --second-sha256 RESTORED_JSON_SHA256 \
  --candidate-stage CandidateNativeStage.json --candidate-stage-sha256 CANDIDATE_STAGE_SHA256 \
  --reopen-stage RestoredNativeStage.json --reopen-stage-sha256 REOPEN_STAGE_SHA256 \
  --first-material-id ORIGINAL_MATERIAL_ID --second-material-id RESTORED_MATERIAL_ID
```

The proof verifies that the unique typed body links to the unique typed material in each input.
The original and restored documents must have identical material layout, body identity, authored geometry and other wire fields.
Floating-point comparison preserves binary64 identity, including signed zero.
The archives' SHA-256 values differ as a separate provenance observation.
The two identity slots must be the only locations that contain either declared material identity.
Duplicate, dangling and misdirected links, ambiguous graph matches, and unproved changes refuse the proof.

The native observations must agree on the effective material, appearance identity, density and RGBA.
The measured body name, material name, density and RGBA must also match the typed neutral payload.
The process retains the original material identities, typed differences, raw semantic comparison and all unresolved issues.
Exit `0` records `observed_local_bijection` and preserves `exact_graph_equal: false`.
Exit `2` prints a refused proof with the available observation report.
Exit `1` reports unreadable, invalid or oversized input or output.

## Verification

The [verification record](../../../../../re/automation/Acceptance/ReaderWriterSwarm20261201/FusionMaterialBijection.json) seals both restored saves, both neutral reads, the measured stages and both reports.
Each exact case retains 24 unresolved issues from the original comparator.
The native observations agree on `0.001 kg/cm³` and RGBA `[204, 204, 204, 255]`.
The CLI used retained SDK exports and native measurements from the pinned lifecycle.
All 16 focused process cases passed with Windows Python 3.14.6 and pytest 9.1.1.
The controls include contradictory source attributes, source version, source format, native stage build and driver signed zero.
This observation leaves whole-source preservation, semantic qualification, fresh native acceptance and public writer admission unverified.

[Restored material identity gotcha](../../../../Gotchas/Research/Comparison/FusionRestoredMaterialIdentity.md)
