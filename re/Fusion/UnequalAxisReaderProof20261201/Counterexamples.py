"""Encode contradictory archives in memory and require the specific proof boundary."""

from dataclasses import replace
from hashlib import sha256

from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
from convert.adapters.Fusion.Native.Graph.GraphChecks import LinkedNodes, ResolveField
from convert.adapters.Fusion.Native.Graph.GraphValues import MappingItems
from convert.Formats.Fusion.DocumentCodec.EmitParsed import EmitParsed
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument
from ReadProof import only, prove_archive, require


def change_field(model, node, key, value):
    changed = 0

    def replace_field(field):
        nonlocal changed
        if field.FieldName != key:
            return field
        changed += 1
        return replace(field, Value=value)

    segments = tuple(
        replace(segment, Records=tuple(
            replace(record, Groups=tuple(
                replace(group, Fields=tuple(map(replace_field, group.Fields)))
                for group in record.Groups
            )) if record.ObjectId == node.ObjectId else record
            for record in segment.Records
        )) if segment.Metadata.Header.SegmentId == node.SegmentId else segment
        for segment in model.Segments
    )
    require(changed == 1, "Counterexample does not change one typed field")
    return replace(model, Segments=segments)


def counterexamples(root):
    baseline = (root / "Native/baseline.f3d").read_bytes()
    model = ReadDocument(baseline)
    graph = BuildGraph(model)
    feature = graph.OneClass("DcWorkAxis")
    vector = ResolveField(graph, feature, "rWorkAxisRef", "DRVector")
    first, second = LinkedNodes(graph, vector, "dataRefs")
    first_ref = only(LinkedNodes(graph, first, "dataRefs"), "first point reference")
    first_recipe = ResolveField(graph, first_ref, "rRecipe", "SketchEntityRecipe")
    second_ref = only(LinkedNodes(graph, second, "dataRefs"), "second point reference")
    second_recipe = ResolveField(graph, second_ref, "rRecipe", "SketchEntityRecipe")
    serializer = graph.OneClass("BRepHistorySerializer")
    mapping = serializer.Fields["mapBodyId"]
    entry = only(MappingItems(mapping), "history map entry")
    revolve = graph.OneClass("DcRevolveFeature")
    passive = ResolveField(graph, graph.OneClass("BRepSerializer"), "topEntityPIDGenerator", "PassiveIdGenerator")
    scan = passive.Fields["scanOrderIndex"]
    param = first.Fields["param"]
    altered_param = replace(param, Fields=tuple(replace(field, Value=0.125)
                                               if field.FieldName == "x" else field
                                               for field in param.Fields))
    foreign = ReadDocument((root / "Native/first.f3d").read_bytes())
    original = only(model.Snapshots, "baseline snapshot")
    unrelated = only(foreign.Snapshots, "foreign snapshot").Snapshot
    swapped_geometry = replace(original.Snapshot, Entities=(original.Snapshot.Entities[0], *unrelated.Entities[1:]))
    wrong_snap = replace(model, Snapshots=(replace(original, Snapshot=swapped_geometry),))
    scope = first_ref.Fields["rScope"]
    wrong_scope = replace(scope, Value=replace(scope.Value, Groups=tuple(
        replace(group, Fields=tuple(
            replace(field, Value=model.Asset.AssetId)
            if field.FieldName == "scopeEntityIdentifier" else field
            for field in group.Fields
        )) for group in scope.Value.Groups
    )))
    cases = (
        ("wrong_selection_recipe", change_field(model, first_recipe, "tag", second_recipe.Fields["tag"]),
         "Point cache provenance selects another operand"),
        ("different_axis_scope", change_field(model, first_ref, "rScope", wrong_scope),
         "Selected reference has another asset or component scope"),
        ("extra_prefix_field", change_field(model, first, "param", altered_param),
         "DRPoint lies outside the observed prefix layout"),
        ("wrong_history_handle", change_field(model, serializer, "mapBodyId",
                                            replace(mapping, Entries=(replace(entry, First=entry.First + 1),))),
         "Fusion ASM stored body handles disagree with native mapping"),
        ("stale_history_state", change_field(model, revolve, "endModelHS", revolve.Fields["startModelHS"]),
         "Revolve history state is stale or differently owned"),
        ("unrelated_saved_solid", wrong_snap, "Saved solid does not match the active journal BODY"),
        ("swapped_passive_roles", change_field(model, passive, "scanOrderIndex", replace(scan, Items=tuple(reversed(scan.Items)))),
         "Passive BODY coverage or scan identities disagree"),
    )
    result = []
    for name, changed, expected in cases:
        archive = EmitParsed(changed)
        try:
            prove_archive(archive)
        except ValueError as error:
            require(str(error) == expected, f"{name} refused at an unrelated boundary: {error}")
            result.append({"case": name, "outcome": "refused", "reason": str(error),
                           "archive_sha256": sha256(archive).hexdigest()})
        else:
            raise ValueError(f"{name} crossed its expected refusal boundary")
    return result
