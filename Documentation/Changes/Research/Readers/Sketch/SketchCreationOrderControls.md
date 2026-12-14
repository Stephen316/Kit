# Independent sketch creation-order controls

Task `A08c-SketchCreationOrder` registers a bounded API authoring probe under SketchIdentity.
It depends on PR #547 at `fe1ac390845b1b192a026cd4dcf6b73e62f410e2`.
Parent remains the sole native owner.

The recipe creates two independent parts with equivalent intended geometry, dimensions and explicit relations.
Their four line creation calls use different orders.
An optional reversal changes the second member's directed endpoints as a separately declared factor.
Planned calls, API-returned identities and reopened inventories have separate report fields.
Coordinate equality and creation position do not establish native or archive identity.

Use the [operator guide](../../../../../re/automation/Acceptance/SketchIdentity/CreationOrder/README.md)
and [registration](../../../../../re/automation/Acceptance/SketchIdentity/CreationOrder/Registration.json).
Preparation uses the existing authoring controller and supervisor path.
The owned native phase retains one startup, one attempt, healthy controls and a zero exit-code requirement.
Newly authored CAD and raw inventories remain local.

The full native source compiled against installed interop 34.4.1.1011 without starting CAD.
Process coverage uses the shared suite, planner and completeness report.
[Process proof](../../../../../re/automation/Acceptance/SketchIdentity/CreationOrder/ProcessProof.json)
records four passing cases in 70.76 seconds at `05b4a045131bde28af87a192e0c05da4bbe94944`.
The shared completeness report passed with no reused results.
Local per-part sidecar publication was added afterward and inspected at source only.
Protocol fixtures do not establish native solver behavior.
No native authoring execution, CAD acceptance or archive bijection is claimed.
Shared-versus-distinct coincident controls, origin identity and extended handles remain deferred.
Production support and the conversion roadmap do not change.

See the [inference and reversal gotcha](../../../../Gotchas/Research/Readers/Sketch/CreationOrderInference.md).
Hosted CI, current-head configured approval and native queue acceptance remain required.

Independent parent review found that native inventories include the built-in origin sketch. The pair verifier now selects RectangleSketch through its unique owner and ProfileFeature identity, verifies the separate OriginProfileFeature roster, and retains both entries without list-position selection. The protocol fixture includes the measured origin shape in opposite list positions and rejects malformed origins or incorrect authored owners.

## First native attempt

Parent dispatched source `bc9eec2be1b45c5c8e16e6fc442034bb62e1c7e6` once. Both parts measured the intended one-body geometry (11316 mm3; center of mass 33.5, 28.5, 6 mm), with healthy controls and a normal zero exit. Qualification failed: the origin had a fixed relation and each profile had seven relations rather than the intended eleven. Shared adjacent endpoint IDs were observed. The original strict verifier remains unchanged, and there is no unchanged retry. See [the recorded gotcha](../../../../Gotchas/Research/Readers/Sketch/CreationCallsDoNotDetermineRelationInventory.md). This native attempt establishes neither archive identity nor CAD conversion acceptance.
