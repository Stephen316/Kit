# Independently generated Fusion cuboid snapshot

The research generator creates a new fixed-corner cuboid and its three-root snapshot from a persisted semantic request. It generates the reciprocal Design ownership links, snapshot member identity and physical geometry through Kit's existing authoring and snapshot codecs. The generator does not read a source archive.

## Use

Use the [source-free cuboid request schema](../FusionSourceFreeCuboid.md#usage). Run the generator with Python 3.14 and the checkout SDK available from `src`. Choose a new `.f3d` output path.

```powershell
$env:PYTHONPATH = (Resolve-Path src).Path
python -B re/Fusion/GeneratedSnapshot/GenerateSnapshot.py Request.json Candidate.f3d --written-at 1795564800
```

The receipt identifies the exact request, archive and snapshot member. It records the tool solid, profile region and sketch sheet IDs. Three zero address entries are emitted within this generator's experimental scope. The previous [saved archive measurements](../../../../../re/Fusion/SavedCuboidSnapshot/SnapshotAddressContrast.md) observed native regeneration from zero values on two existing owner graphs.

## Verification

The new path uses the existing strict version-2 reader and its [snapshot ownership rules](../FusionCuboidSnapshotOwnership.md). It writes the requested asset title to `documentName` and requires the strict neutral configuration title to match before publication.

Separate generated archives for the 15.9 mm baseline and 24.7 mm height edit passed strict SDK readback and persisted JSON equality. The public configuration retained the requested title. The sketch and extrusion names and complete feature timeline survived JSON reload. Both snapshot payloads were byte-identical to their pre-repair versions, and the earlier archive digests were verified separately.

| Case | Archive SHA-256 | Persisted JSON SHA-256 |
| --- | --- | --- |
| Baseline | `177c4fb5fb1a7e0e6b764b78108e04d2dab7c80cb5df126d4aadcd4722ae03df` | `6b1ec40113b29700144f3ba6b03646477fca241f98f8775dc7af11a4ecaa958a` |
| JSON height edit | `92061b2451a4eddafe212fc07afc67556e0dfc3d58e7604d3aae8eadf0f001c0` | `2ac1657103c3a843f9a862bcac37cfcb447bca20c5d83b29f262f744c7752c88` |
| Independent holdout | `aa85873d4e83388c15d8e62451f17459edaec85f51d46048496489d0304435ad` | `254467f5899cc93c8d7b57f283b116d55bd4220bc48a5637e0d97a54b107675c` |

The holdout request was set aside before the generator rules froze. A separate SDK run checked the exact embedded snapshot, ordered owner roles, feature and driver bindings, physical material and requested title. The generated snapshot member was 11,912 bytes with SHA-256 `d39cffac09e9bf783eaa63cc99dfce42af8dfbe14f4464903897f6c573bbb259`.

Two fresh-process integration cases passed in 24.94 seconds on Python 3.14.6. Each case started with only its written JSON request and verified the resulting title, feature timeline, height, volume and complete version-2 state. Both ordinary snapshot-free cuboid outputs also reproduced their existing exact digests after the packaging change.

A separate check ran three fresh CLI processes in 27.134 seconds. Each process started in a new directory containing only its request. Two independent processes produced byte-identical baseline archives. The baseline SHA-256 was `eace1303fba9de750d1b5f013bce28dcad5dbcce4f0638ea53cd1e3a552582a7`. Changing height from 18.875 to 26.5 mm produced `4f08598a5faa3f5d3a1bfa7acee7c5dda67de07b36dbca2ba10749d349200e65`. Strict SDK and JSON checks passed on all three. The existing snapshot-free version-1 constructor and four vendor-saved version-2 fixtures also passed their readback checks.

The full saved-cuboid compatibility roster passed all 52 cases in 72.34 seconds on the frozen code revision `382af3ea57c5fdbe74b8271c9cb6711aa96ec18a`. This included the passive root order check and both new snapshot generation integration cases.

The title repair follows the [asset-title rule](../../../../Gotchas/Conversion/Fusion/Geometry/Snapshots/FusionSnapshotAssetTitle.md). The [member path](../../../../Gotchas/Conversion/Fusion/Geometry/Snapshots/FusionSnapshotMemberPrefix.md) and [parameter observer order](../../../../Gotchas/Conversion/Fusion/Geometry/Snapshots/FusionSnapshotParameterObservers.md) describe two further boundaries exercised by this generator.

## Native snapshot lifecycle

The historical record at `e5386f7ad018c361312b2107f088af199e1195f5`
reports a later Fusion `2706.1.17` run after an initialization failure.
It summarizes twelve stages across the baseline, JSON height edit and
independent holdout, plus nine saved-file readbacks. These are historical
reports, not currently verified native acceptance.

The [lifecycle index](../../../../../re/Fusion/GeneratedSnapshot/NativeLifecycleEvidence.json)
retains the reported hashes, process IDs, statuses and volumes. It contains
no original receipt paths or retrieval URLs. The twelve original stage
receipts and the local evidence index identified by its hash were not
recovered from Git history or the searched local evidence and session
locations. The linked remote environment was unreachable during recovery.
Their original storage location remains unknown. The index now explicitly
marks the historical records `unverified_missing_originals`.

The reported producer was `382af3ea57c5fdbe74b8271c9cb6711aa96ec18a`;
the reported strict readback checkout was
`9566030dad95fc7c30a377c0a0f5ee18428f95d9`. These identities and the
recorded hashes do not establish that the claimed raw measurements passed.
In particular, effective color, independent edits, control health and
save/reopen outcomes cannot be audited from summary fields alone.

Native qualification remains blocked until all original receipts and
bound manifests, requests and saved artifacts are recovered and audited,
or a new controlled campaign records complete raw evidence with new
identities. No native application was run for this evidence correction.
The offline checks above retain their separate scope. Graphics, viewport,
archived previews, face selection and public native publication remain open.
See the [receipt retention gotcha](../../../../Gotchas/Conversion/Fusion/Geometry/Snapshots/NativeReceiptHashesNeedOriginals.md).

## Limits

The authored request has one supported cuboid and one generic physical material. The generator does not ingest a vendor-saved design. Full preservation of a saved source's graphics, previews, visibility, configuration, face selection and procedural material state remains open. Version-2 readback retains `fusion.read_only`.

## Planning and merge follow-up

Task `A11b-GeneratedSnapshot20261126` records this bounded delivery under A11b,
with A05 and the saved snapshot ownership work as prerequisites. Links.json
links the existing Fusion BRepBody catalogue scope and explicitly retains
unverified native qualification. Stephen316 retains original delivery ownership;
jdharcourt owns the bounded merge and evidence repair. Native project
synchronization is pending because the token lacks read:project.
The current #313 parent was integrated without conflicts. Planning views are
rebuilt with the unchanged trusted generator; freshness is checked separately.

The integrated parent and snapshot code passed all 65 saved-cuboid process
integration cases in 53.14 seconds. The full tracked-tree path policy passed
for 19,762 paths, and planning generation and --check passed. These checks
do not establish native Fusion acceptance; no native application was invoked.
