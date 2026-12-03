# Prepare symmetric Fusion circular spans

`convert.adapters.Fusion.PrepareNeutral(document)` and `kit prepare-fusion` can prepare an authored identity-XY circular solid with an explicit symmetric extent. Use `symmetric_full` for total length or `symmetric_half` for the distance on each side. Both modes require one positive plain millimeter distance literal and one zero taper parameter owned by the extrusion and shared by both sides. The neutral model also supplies the sketch and body geometry, history and material. Both the shared and `direct-modern-v1` finish strategies are available.

```sh
kit prepare-fusion symmetric-model.json candidate.f3d
```

The constructor generates the circular feature and its wire, history, solid and snapshot from the neutral request. Strict reread verifies the complete admitted graph, reciprocal driver values, mode, body relation and material. The wire checker independently checks the exact stored literal and cap bits. The total mode places each cap at half the evaluated distance. The per-side mode uses the evaluated distance for each cap.

Offline SDK and CLI process tests exercise both modes and reject inconsistent taper ownership and unsupported offsets before creating a destination. The existing two-sided preparation tests also pass. Symmetric candidates remain unqualified and require separate Fusion open, rebuild, distance edit and restore, and fresh reopen measurements. The two-sided measured-publication contract and ordinary `kit convert` retain their existing admission. [Source-free symmetric research evidence](../../../Research/Encoder/Promotion/CircularSpan/FusionSourceFreeSpanModes.md)
