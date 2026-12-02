# SOLIDWORKS owner lifecycle capture requests

These frozen research requests cover two source ownership questions in [PR #440](https://github.com/TryUniCAD/Kit/pull/440) at [1d2064e2f86c](https://github.com/TryUniCAD/Kit/commit/1d2064e2f86c4467c6452b008db24101ed118bf3). The native owner can use the existing SOLIDWORKS process, stock control and save/reopen infrastructure. The packet format describes the requested observations. It has no direct launcher. The [Origin collector](OriginCollector.md) provides the save-only, rebuild and visibility hooks. The property restoration sequence requires its separate collector hook. No additional application processes or capture outputs are recorded here.

## Origin ProfileState

[OriginProfileStateRequest.json](OriginProfileStateRequest.json) freezes the stock archive, historical receipt, exact native build and capture actions. The existing [principal plane verifier](../VerifyResolvedPlanes.py) independently walks the resolved map, Origin and the following authored sketch. The saved four-byte state is carried in the Origin owner after the marker -7 and its auxiliary word. The authored sketch has its own opening and trailer.

On the eight P03 native saves at or before the pinned capture revision, the typed stream places the Origin record at [4619, 5554) and its state at [5538, 5542). Origin ID 5, Front Plane support ID 2 and support time 1792426604 remain constant. This range applies to those stock observations. For new outputs, walk the typed owner before recording its range.

| Native save | Origin ProfileState |
| --- | ---: |
| Baseline A | 102 |
| Baseline B after fresh reopen and unchanged rebuild | 103 |
| Width 41 mm | 104 |
| Height 23 mm | 106 |
| Depth 12 mm | 108 |
| Inch display units | 110 |
| Independently authored YZ | 102 |
| Independently authored negative direction | 102 |

The historical paired capture saved baseline B after an unchanged rebuild in its second process. That save establishes that the word can change while the authored geometry and dimensions are fixed. The native edit loop restores each dimension in the same process before continuing. These observations leave save and rebuild effects confounded and provide no Origin visibility readback. The new request introduces two independent save-only phases from the same immutable stock and keeps forced rebuild, Origin visibility, authored sketch visibility and the fully qualified width edit in distinct phases. A failed or nonpersistent visibility change remains unresolved evidence. [P03 receipt](../../../automation/PairedCaptures/P03/solidworks-db1390476325/receipt.json) · [Native Origin display preference](https://help.solidworks.com/2019/English/api/swconst/ViewHideShow.htm) · [Native sketch visibility operation](https://help.solidworks.com/2025/english/api/sldworksapi/SOLIDWORKS.Interop.sldworks~SOLIDWORKS.Interop.sldworks.IModelDoc2~BlankSketch.html)

## Part property ownership

[PartPropertyOwnershipRequest.json](PartPropertyOwnershipRequest.json) freezes the three source controls and their existing native evidence. It pairs an actual modern advanced-empty stock manager with a summary-only and then a three-scope native author action. One property name is used in both custom scopes with distinct values; separate text and scope observations must survive fresh reopen. The retained native property archive serves as a populated control even if the vendor-owner workspace lacks the original archived file for the optional delete-and-resave branch.

| Source control | Native manager | Existing evidence |
| --- | --- | --- |
| L1 boss, version 19000 | 138 bytes, advanced schema-one owner with zero property rows | File and configuration directory hash verified again offline. Typed empty manager already observed. |
| CircularProperties, version 19000 | 33 bytes, minimal manager with no keyed container | 3 summary, 3 document and 2 configuration text entries author-measured and reopened. |
| AdvancedRectangle, version 19000 | 697 bytes, one keyed container, 2 document rows and 1 configuration row, terminal map 23 | Native receipt and historical typed audit demonstrate the populated binary ownership. The original advanced archive is referenced by digest. |

The merged configuration-directory codec covers the `Contents/CMgrHdr2` structure and active directory roles. Its L1 control provides the pinned directory and configuration anchor. The independent literal-text evidence covers the reported summary and custom XML scopes and the documented minimal manager. The new lane only qualifies as the intended missing observation when literal values survive in all three scopes and the fully consumed key-zero advanced manager still has zero property rows. The collector records the actual persisted architecture even when native authoring instead populates or replaces the advanced manager. This request establishes no reader or writer acceptance. [PR #178](https://github.com/TryUniCAD/Kit/pull/178) · [Literal text reader evidence](../../records/LiteralPartTextReaderSlice2026.md) · [Historical native property receipt](https://github.com/TryUniCAD/Kit/blob/8302c824a15830b837c72db75f79cabe5693d200/re/solidworks/measurements/2026/PartPropertySources01.json) · [Historical typed audit](https://github.com/TryUniCAD/Kit/blob/8302c824a15830b837c72db75f79cabe5693d200/re/tooling/sw2026/serial/AuditPartPropertySources.py)

## Handoff

Use only the designated native owner. The two build pins identify different measured source lanes. If the owner has one of the specified builds, that build can service its corresponding request independently. Before dispatch, bind the hook implementation to a source revision and SHA-256, hash-check the requested source archives, and preserve distinct process identities and exact input/output hashes in the receipt. No measured native result exists for the new actions.

The repository stores the request files with canonical line endings. Pin these
exact bytes when dispatching from a fresh checkout. The separately retained
original handoff copies have a different terminal line ending and preserve the
same request contents.

| Request | Repository SHA-256 | Original handoff SHA-256 |
| --- | --- | --- |
| Origin profile state | `210bb1add59d0c3058aaeeea3a900bd65274fe481b78e8a07bff5fc9444578b1` | `ec02eaa4c7c40d136232fbaa294c01c804e472d509d6ea852f067f1ea527d40d` |
| Part property ownership | `9ed35c170fa55116ab59e93e2000cb89ccbce99f1335f8848a7de2e52b6d9bae` | `cefceb9d954fc58565c7b5823537fb234f68d385919138eca7062d4d8d18a821` |
