# A restored Fusion save can change a local material identity

## Expectation

An edited and restored Fusion body retains its effective material and appearance.

## Observed behavior

The exact two restored archives retain the measured material, density and visible color.
Their strict neutral reads change the material record ID and the owning body's corresponding reference.
The measured application IDs remain equal across the paired lifecycle stages.

## Workaround

Keep both archive material IDs and the original graph report.
Use the [bounded identity proof](../../../Changes/Research/Readers/Comparison/FusionMaterialIdentityBijection.md) with sealed measurements and the exact local body link.
The similarity of two ID strings supplies no ownership evidence.
