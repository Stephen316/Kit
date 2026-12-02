from collections import Counter

from interchange.geometry.Models.GeometryCurves import LineGeometry
from interchange.geometry.Models.Sketch import Sketch


# derived solids need the admitted editable rectangle rather than the legacy marker geometry
def RectPrismLoop(SketchValue: Sketch, StreamName: str) -> tuple[LineGeometry, ...]:
    if SketchValue.suppressed or len(SketchValue.closed_profile_entity_ids) != 1:
        return ()
    Relations: Counter[str] = Counter()
    for RuleValue in SketchValue.constraints:
        if RuleValue.suppressed:
            return ()
        Proof = RuleValue.provenance
        if Proof is None and RuleValue.attributes.get("inferred") is True:
            continue
        if Proof is None or not Proof.spans or Proof.spans[0].stream != StreamName:
            return ()
        Relations[Proof.spans[0].record_kind] += 1
    if Relations != {
        "sketch-axis-relation": 4,
        "sketch-distance": 2,
        "sketch-origin-coincidence": 1,
    }:
        return ()
    (LoopValue,) = SketchValue.closed_profile_entity_ids
    if len(LoopValue) != 4:
        return ()
    Entities = {Entity.id: Entity for Entity in SketchValue.entities}
    Lines: list[LineGeometry] = []
    for EntityId in LoopValue:
        Entity = Entities.get(EntityId)
        if (
            Entity is None
            or Entity.construction
            or not isinstance(Entity.geometry, LineGeometry)
        ):
            return ()
        Proof = Entity.provenance
        if Proof is None or not any(
            SpanValue.stream == StreamName
            and SpanValue.record_kind == "sketch-profile-line"
            for SpanValue in Proof.spans
        ):
            return ()
        Lines.append(Entity.geometry)
    return tuple(Lines)
