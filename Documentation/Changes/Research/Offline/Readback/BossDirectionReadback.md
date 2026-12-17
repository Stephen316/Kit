# Blind boss direction readback

The [catalogue verifier](../../../../Tasks/ResearchCommandLine.md#compare-retained-solidworks-reopens) now binds its P03 measurements to the decoded extrusion. Each matching report records the feature ID and its JSON pointer alongside the source and decoded document hashes. This gives follow-up work an exact feature and revision to track.

The selected profile must resolve to the single sketch reopened in SOLIDWORKS. The driving depth parameter must belong to the extrusion and agree with the reopened dimension. For a straight blind boss on a principal plane through the origin, the signed distance from the plane to the native centre of mass is half the native depth. This verifies the interpretation of the native reversal flag against measured geometry.

A failed or unavailable frame comparison retains the direction and frame finding. A matching report records the measured fields and keeps unmeasured operation options open. Other findings, including native-only timeline records, retained bytes, and source inventory, still require evidence. The verifier leaves the pipeline and board statuses unchanged.

See [feature measurement limits](../../../../Gotchas/Research/Offline/Readback/BlindBossCentroidDirection.md) for the scope of the centroid check.

## Process evidence

Using verifier `5474574bc87d745f1b63aaf52220e8051d96fa10` and reader
`35dc76bb91caaf677630124d832c22e40dac0fc0`, all 152 reopened archives in
19 Run31 P03 checkpoints matched, including 19 reversed bosses and 19
bosses on the YZ plane. Each archive bound one feature. The local report
SHA-256 is `432055cbdf6d9d989a4a81d3a321b61278112b4c6611d1be739e26b868cd62a9`.

In a separate checkout with saved reversal disabled, replay of checkpoint
`2ae3fa285d280f295e0d75e9ff3ee5a91c901ca39df5160e34119640d26de166`
returned exit 3. The negative-direction archive failed reversal and
direction, and the report omitted its measured feature binding. The
original native checkpoints and controller objects were read only.
