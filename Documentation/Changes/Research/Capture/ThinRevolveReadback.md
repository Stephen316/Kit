# Check the outward thin-revolution direction on readback

The SOLIDWORKS research catalogue now expects wall direction 1 when it reads
back its outward thin-revolution recipe. This matches the opposite-direction
value passed by the authoring repair in [PR #603](https://github.com/TryUniCAD/Kit/pull/603).
The independent radius, body volume, centroid, bounds and feature checks still
apply. Existing thin-extrusion frame and midplane checks are preserved.

Run the existing SOLIDWORKS catalogue capture workflow. The verifier applies the
corrected direction check to initial measurement, rebuild, edits and saved
reopens. No new configuration is needed.

An offline replay of the retained source-revision `1e595671c23568966621e1e2fcc4f63b46c5d9fc`
report passed all stages in the measurement verifier after the change. The old
verifier rejected the baseline, rebuild and saved reopen. The
[retained process regression](../../../../re/solidworks/authoring/ThinRevolveDirection.json)
uses the measured baseline and unchanged rebuild. The retained controls were
read-only and did not record fresh control opens. Fresh controlled capture and
held-out acceptance on the combined revision remain pending.

See [the readback gotcha](../../../Gotchas/Research/Capture/ThinRevolveNativeReadback.md)
and [the research findings](../../../../re/solidworks/authoring/RevolveThinTransport.md).
