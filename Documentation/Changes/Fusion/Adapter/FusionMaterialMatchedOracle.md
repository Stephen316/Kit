# Match Fusion oracle control material

The cuboid oracle accepts an expected physical material name and density in
kg/m³. Pass `--material-name` and `--material-density-kg-m3` together to
the [oracle preparation command](../../../../re/Fusion/LocalOracle/EncoderRoundTrip/README.md).

The oracle authors an independent control in Fusion. It copies a stock material
into that document and sets the specified density on the local copy. It checks
the measured name, density, and mass after each rebuild, edit, restore, and reopen.
Without the options, the control uses Fusion's default material.

## Verification

Fusion 2706.1.17 passed four fresh process stages for the baseline edited
archive. Every stage started and ended with zero open documents. The historical
control used Steel at 0.00785 kg/cm³. The independent replacement control and
candidate measured Kit Generic Material at 0.001 kg/cm³.

The driving height changed from 22.6 mm to 28.3 mm. Volume changed from
10,044.344 mm³ to 12,577.652 mm³. Centroid height changed from 11.30 mm to
14.15 mm. Fusion saved both states and reproduced each in a fresh process.

The strict CLI at revision `3c56f031986e5189fb43570f0ec8026f7e492974` published
the exact 100,168-byte archive. It reported both native acceptance flags as true
and an empty dropped list. This evidence covers one same-format publication.
Cross-vendor conversion, held-out cases, and other material properties remain
outside the evidence.

[Run record and hashes](../../../../re/Fusion/LocalOracle/EncoderRoundTrip/MaterialMatchedBaseline/RunRecord.json) ·
[Material default gotcha](../../../Gotchas/Conversion/Fusion/Measurement/FusionControlDefaultMaterial.md)
