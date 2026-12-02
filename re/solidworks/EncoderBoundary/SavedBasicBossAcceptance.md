# Native-saved basic Boss acceptance custody

The comparison covers one ordinary, unadorned Front Plane sketch with one
closed line loop and one forward blind extrusion. It uses existing native
sources and source observations in the A12b [ReplayInputs index](../measurements/2026/VendorBossCorpus/ReplayInputs.json)
and [source contrasts](../measurements/2026/VendorBossCorpus/SourceContrasts.json).
The native build is `34.4.1.1011`. The unmodified replay manifest
SHA-256 is `d0070bb0cdc36d0887946714a628c8f6c57c977ead99b1120c2c7ba53cd7c7e3`.
The 1,178,660-byte private ZIP SHA-256 is
`11afe4d18ee2dbc901e3619b69faa0e5dfd47ca2281c367cb25bc33c592aa13c`.

| Role | Archive member | Source SHA-256 | Native observation |
| --- | --- | --- | --- |
| Disclosed first save | `Discovery01/Author/NoOpBefore/Prism.SLDPRT` | `c979ed48249f02a254578bc31ab04365fca5bc61264325af7673406f0b12f246` | `Discovery01/NoOpBefore/Record.json` |
| Disclosed warmed control | `Discovery02/Author/NoOpBefore/Prism.SLDPRT` | `aed6df2efb84e04cf9104742742c8845f054f890376f52ecd8ede26890a56445` | `Discovery02/NoOpBefore/Record.json` |

The first save is 47,174 bytes. The warmed save is 47,858 bytes. The first
save's self locator is blank. The warmed contrast should distinguish locator
handling from a loss of model semantics. The first save was authored with
five directed segments and a driving depth of 13.371 mm. Independent
clean reopen and rebuild record one body with seven faces, fifteen edges
and ten vertices, with no sketch relations or custom document properties.
The first save's reopen record SHA-256 is
`4c2ca4164f87a3f59c8daeb796aa42da25967d3f0aa6000d969bbd2ab881158a`.
The replay catalog holds the separate warmed record hash.

The separately archived `BodyHeldout` case is reserved for acceptance.
The source and authoring receipt pins are in the immutable replay manifest.
This checkout consumes only the manifest entries. The held-out geometry,
native receipt values and archive bytes were not used for writer
investigation. The verifier refuses to read held-out members without first
checking the output SHA-256 and full Git emitter revision. All disclosed
and sealed archives stay outside the code checkout.

At SDK `dca4b7bcc685580859027b838e635a5252c9ff9e`, the complete saved typed
link reaches configuration and resolved map counters 109 and 256. Profile
feature 26 owns the Front datum and its five directed closed edges. Boss
feature 32 owns that profile and the exact binary64 0.013371 m driving
depth at length-parameter allocation 250. Output atom 101 points back
to Boss feature 32. The public compatibility snapshots retain the
source but expose no closed profile and an unresolved 13.37 mm display
value. The offline source read does not qualify every stream grammar.
The verifier checked all 36 streams in both disclosed archives. Their
complete canonical state digests are
`2dd225f206c59fc44eecdcceff5362ac889e8db5be8c99920ec12f47f8042429` and
`ca8080a4aedb1be1f827966e42d2e402046a2798ba6590aa55755b772e2df739`,
respectively. Both public unmeasured writes refused at the same native
part-property ownership guard and preserved the occupied target and cursor.

```powershell
python -B re/solidworks/EncoderBoundary/VerifySavedBasicBoss.py --manifest $ReplayInputs --bundle $ReplayBundle --case disclosed
```

Set `PYTHONPATH` to the exact SDK checkout's `src` directory. Add
`--candidate $Output --candidate-sha $Sha256 --emitter $FullGitRevision`
only after freezing the requested writer and artifact. The verifier compares
visible typed fields and exact object references, both serialized public
read modes and every decoded stream digest. A difference returns code 4.
The public comparison only normalizes outer source path, archive hash and
the whole-file custody bytes. Those are reported separately. Unknown saved
stream bytes are compared without inferring their meaning. Strict offline
equality alone cannot qualify vendor loadability or live editing. Any
proposed exception for a changed saved field needs separate ownership and
native evidence.
