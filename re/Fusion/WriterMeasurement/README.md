# Fusion writer measurement evidence

The archives in this directory are Kit-generated candidates from the
[integrated encoder run](https://github.com/TryUniCAD/Kit/blob/93e87aa51fa0bd470c97eb587f1565cf44ce45e0/re/Fusion/EncoderRoundTrip/NativeEvidence.md#integrated-cli-reconstruction-and-edit).
The original Fusion 2706.1.17 process measurements used independently
authored controls at the requested candidate dimensions. Each case
contains one constrained origin-based cuboid with a 16.4 by 27.1 mm
rectangle. Each candidate opened and rebuilt, then was edited to 28.3 mm,
restored, saved and reopened in a separate process.

| Candidate | Initial height (mm) | Initial volume (mm³) | Candidate SHA-256 | Receipt SHA-256 |
| --- | ---: | ---: | --- | --- |
| [Reconstruction](reconstruction.f3d) | 13.8 | 6133.272 | `bb662739916ed12c21680f9e4b53f553625ea799f066ba4e7d2f88417ea55112` | `cb18027a053d6219aa1150bd403c014837234da399c4c610888b40f0de7f0665` |
| [Edited](edited.f3d) | 22.6 | 10044.344 | `8865a3153326e52034c9110ccfe5c14ec857d2bde524a723c8144bd8907abc8a` | `ac1b2ec1d881bd6eae120557f4e288cfb80bd35b38d79c613a157776486ad014` |

The [reconstruction](reconstruction-receipt.json) and [edited](edited-receipt.json)
receipts retain measurements and full raw stage SHA-256 references. The
four [reconstruction stages](Reconstruction/) and four [edited stages](Edited/)
match those references. The normalized receipts include native physical
material, density and mass from the retained stage files. The controls had
Steel at 0.00785 kg/cm³. The candidates had Kit Generic Material at
0.001 kg/cm³. Both exact archive receipts fail strict publication on the
independent material comparison. This batch retains measured geometry and
edit evidence. Native qualification still needs fresh material-matched
controls and complete measured acceptance. Fusion-saved auxiliary-bearing
variants need separate reader and writer qualification.

## Current receipt limitation

The historical normalized receipts omit raw solid-body observations and cannot satisfy the strengthened publication gate. The edited ControlBefore retained bytes also do not reproduce the normalized receipt's recorded stage digest; do not rewrite that pin or infer a valid regenerated receipt. Both normalized and raw records remain unchanged for investigation. Fresh correctly bound measurements and material-matched controls remain required.
