# Native sketch owner scope

Task: `A08c-NativeSketchOwnerScope`. Owner: Codex implementation worker.
Dependency: PR #549, `bc9eec2be1b45c5c8e16e6fc442034bb62e1c7e6`.
This child changes collection and protocol validation only. Parent owns all native
admission, dispatch, controls, campaign ledgers and project synchronization.

## Contract

New collectors emit `kit-sketch-identity/2`. The containing observation remains
`kit-sketch-identity-observation/1`. `document_scope` is exactly
`containing_result.source_sha256`: owner names/types and entity ID pairs are local
to that authenticated result, document hash and process receipt. Never join IDs
across documents or owners. Names are read values, not assumed default names.

Every point and segment uses its own `GetSketch()` result, including relation
operands, line endpoints, roster points/segments, contour segments and authoring
return identities. The returned sketch is queried for `IFeature`. No list,
coordinate, token, ID or traversed parent supplies this owner. The feature's
`Name` and `GetTypeName2()` are independently read. Sketch, contour and region
records use the same direct feature read from their actual sketch object.
Authoring return metadata belongs to the initial API-return phase, before owner
renaming, constraints and save. Its names and IDs are never joined to the reopened
inventory. The verifier checks its typed scope contract separately and does not
require those earlier names in the reopened feature roster.

`owner_scope` has `status` and `source`. Sources identify the exact interface chain:

- `ISketchPoint.GetSketch/QueryInterface:IFeature`
- `ISketchSegment.GetSketch/QueryInterface:IFeature`
- `ISketch/QueryInterface:IFeature`
- `ISketchContour.Sketch/QueryInterface:IFeature`
- `ISketchRegion.Sketch/QueryInterface:IFeature`
- `unsupported` for unsupported relation entities

`observed` additionally requires `feature_name` and `feature_type`. Explicit gap
states are `missing_sketch`, `feature_interface_unavailable` and
`feature_metadata_unavailable`. `unsupported_entity` requires source `unsupported`.
`api_error` additionally records `stage`, `error_class` and integer `hresult`.
Exception messages and private paths are never put in owner metadata.
The existing opaque `sketch_reference` remains separately recorded, including gaps.

The installed exact registered build 34.4.1.1011 has no `ISketch.GetFeature()`.
Do not invent that call. Direct feature interface availability is unmeasured
until a parent-owned native probe runs. A failed interface query remains a gap.
The current official [selection type table](https://help.solidworks.com/2026/english/api/swconst/SolidWorks.Interop.swconst~SolidWorks.Interop.swconst.swSelectType_e.html?id=2.10.1.729)
documents sketch/feature QueryInterface. The official
[COM hierarchy guide](https://help.solidworks.com/2026/english/api/sldworksapiprogguide/GettingStarted/Understanding_the_SolidWorks_API_Class_Hierarchy.htm?id=1.3.1)
explains interface queries. Current GetSketch help routes returned an empty shell
or error; the official [point method](https://help.solidworks.com/2024/english/api/sldworksapi/SOLIDWORKS.Interop.sldworks~SOLIDWORKS.Interop.sldworks.ISketchPoint~GetSketch.html)
documents the owning sketch return. Installed signatures and compilation supply
exact-build type evidence, not native runtime evidence.

## Verification and limits

The verifier preserves version 1 input and refuses new scope fields in that legacy
contract. Version 2 requires declared document scope, typed status fields, exact API
sources and unique feature names/types consistent with the feature inventory.
Roster entities, endpoints and contours must independently name their roster owner
before existing ID membership checks run. Unavailable roster scope refuses
publication; raw diagnostic output remains local. Relation operands can name a
different inventoried owner or retain an explicit gap. No local membership or
archive binding is invented for an outside operand. Unavailable states cannot
carry fabricated observed names/types. Protocol checks cannot authenticate a
maliciously fabricated complete native report; parent-owned source admission and
receipt custody remain necessary.

All creation-order authoring and strict measurement checks are inherited unchanged.
The parent reported an origin fixed relation and seven authored relations where
the strict planned inventory expects eleven. Those refusals remain. This child
does not retry the experiment or accept its rejected result.

`OwnerProcessSmoke.py` crosses the independent verifier process using sanitized
non-CAD fixture bytes. `tests/Research/SketchPromotion/OwnerScopeTests.py` joins
the existing complete suite planner, shards and completeness report. Legacy
creation-order and lifecycle process coverage remains in that same suite.
No protocol fixture is native observation or acceptance evidence.
The [sanitized proof](OwnerProcessProof.json) records five passing process cases
at `561c56de85d5513b55aa15429af89c7d63eb8adf` in 74.13 seconds. The owner phase
repair passed its selected process case at
`56a8194e34e928d9372cb012a611f10e378d7a71` in 3.26 seconds with 22 protocol outcomes.
Both shared completeness reports passed without reuse. The complete collector
compiled against installed registered 34.4.1.1011 without launching CAD.

## Parent dispatch handoff

Review and admit the final committed source revision independently. Use that exact
revision with the existing [retained preparation procedure](README.md) or
[creation-order preparation procedure](CreationOrder/README.md). Regenerate the
runner registry from admitted source. Preparation must verify every `ReadSolidPins`
member against committed bytes, including new owner code, verifier and fixtures.
Do not reuse old requests, stores, registries or in-flight investigator profiles.
No packet in this child authorizes native execution.

The next registered probe belongs to the parent. Retain the origin/profile roster
split and outside-operand question. Inspect direct owner scopes and gaps before
any later identity inference. Raw tokens, CAD and private paths remain local.
Archive bijection, decoder repairs, portable semantics, CAD acceptance, hosted CI,
configured approval and merge-group acceptance are not established here.
