# A fillet unit variant can re-enable tangent propagation

The retained SOLIDWORKS 34.4.1 `tangent-chain-off` control reopened both
baselines and its radius edit with propagation off. Its inch display save
reopened with propagation on and the original 2 mm radius. The pinned
native report SHA-256 is
`1e624993451709488c4ce12b9fae0675b241647409a46bef8bc18e51d0580f99`.

The recipe compiler selects a single variant per save. Selecting `units-inch`
replaces the off variant on this recipe. Use the compiled switch state for
the inch save and the requested switch state for the baselines. Compare every
saved flag with its own native readback before scoring candidate offsets.
See the [working tangent comparison](../../../../../Changes/Research/Inference/Offsets/WorkingTangentComparison.md).
