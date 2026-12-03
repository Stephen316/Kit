# Unequal revolve solid trim correspondence

[ProveTrims.py](ProveTrims.py) compares the native solid in all 46 pinned rectangular revolve archives with the previously [projected neutral geometry](NeutralReport.json).
It checks the two sealed parameter holdout groups, including edited and restored saves.
The [compact result](TrimReport.json) binds each original archive and each complete native-to-neutral ordinal map by SHA-256.

## Native journal positions

The journal records before `Begin-of-ASM-History-Data` describe the saved active head.
The width-aware typed journal enumerates the real rollback states independently.
In this cohort the preceding feature state contains only the ASM header and no preexisting body or face.
The comparison covers the leading table, the materialized active state, and the saved snapshot copy of the result solid.
These are three views of the resulting solid.
They do not supply a prior materialized solid for cross-revision face matching.

## Confirmed rules for this archive family

Each native edge retains a directed parameter pair, a supporting carrier, and two resolved endpoint vertices.
Reparameterize a straight carrier by its signed direction, origin offset, and centimetre-to-millimetre scale.
Reparameterize a circular carrier by its phase and oriented axis sign.
Native and neutral carrier origins or bases can differ while describing the same trim.
Compare the whole signed interval before reducing the angular phase modulo one turn.
Equal endpoints alone would admit a complementary or extra turn.

The native face's effective plane normal is its signed carrier normal composed with its face reversal.
For the observed unreversed, zero-sine cylinder chart, the cosine sign composes with the face reversal to give inward or outward radial sense.
The comparison also proves the same plane or coaxial cylinder geometry before comparing sense.
Each of the four adjacent line or circular trims must lie entirely on that face's carrier.

Resolve each coedge through its edge endpoints and native coedge reversal flag.
Each directed ring must agree with the neutral outward cycle up to its starting use.
Both uses of a shared edge must belong to distinct face loops, link reciprocally and have opposite direction.
The compact report records the full correspondence hash without repeating the same names at every loop.

## Verification and limits

The report covers 138 solid views, 1,656 edge trims, 828 oriented face loops and 3,312 directed coedge uses.
Independent source API measurements agree with the volume and area of the analytic body for all 46 archives.
Six encoded changes exercise plane sense, cylindrical sense, a coherent reversal of all loops, displaced vertex, shifted straight interval, and extra angular turn.
Each fails at the relevant new comparison while using a structurally readable archive.
The proof uses a length tolerance of `1e-7 mm` and an angular and unit-direction tolerance of `1e-9`.

The solid carriers have no finite UV bounds or stored per-coedge pcurves across this cohort.
An explicit pcurve or bounded surface chart, a reversed chart, the two passive sheets, and persistent face identity between different saves remain open.
The rules do not establish native writer acceptance or public strict projection.

Run the exact proof with Python 3.14 from a trusted checkout holding the source campaign and earlier proof:

```sh
python re/Fusion/UnequalAxisReaderProof20261201/ProveTrims.py /path/to/TrimReport.json
```
