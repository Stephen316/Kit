"""Generate the bounded saved Front straight-line Boss resolved feature stream."""

from math import isfinite
from struct import pack

from convert.adapters.solidworks.Archive.Config.ConfigGraph import ConfigGraph
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
from convert.adapters.solidworks.Archive.Resolved.WriteResolMut import WriteResolMut
from convert.adapters.solidworks.Core.TypedResolved.Geometry.ReadPrismFrame import ReadPrismFrame
from convert.adapters.solidworks.Core.TypedResolved.IndexFeatures import IndexFeatures
from convert.adapters.solidworks.Core.TypedResolved.Lines.ReadLineLoop import ReadLineLoop
from convert.adapters.solidworks.Core.TypedResolved.NativeLink import NativeLink
from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
from convert.adapters.solidworks.Core.TypedResolved.ReadExtrude import ReadExtrude

ROOT_CLASSES = (
    "moCommentsFolder_c", "moFavoriteFolder_c", "moHistoryFolder_c", "moSelectionSetFolder_c",
    "moSensorFolder_c", "moDocsFolder_c", "moDetailCabinet_c", "moSurfaceBodyFolder_c",
    "moSolidBodyFolder_c", "moEnvFolder_c", "moInkMarkupFolder_c", "moEqnFolder_c", "moMaterialFolder_c",
    "moRefPlane_c", "moRefPlane_c", "moRefPlane_c", "moOriginProfileFeature_c", "moProfileFeature_c", "moExtrusion_c",
)
DISPLAY = RuntimeClass("moDisplayDistanceDim_c", 1)
ATOM = RuntimeClass("moAtom_c", 1)
EXPECTED_CONTEXT = {"model_compressed_stream": 1, "model_is_part": 1, "cmgr_f658": 1}


def proven_depth(link):
    features = IndexFeatures(link)
    roots = link.ResolvedValue.RootsValue
    profile, boss = roots[-2:]
    owner = ReadExtrude(link, boss, features)
    if owner.ProfileValue is not profile:
        raise ValueError("the saved blind Boss does not own its actual profile")
    ReadPrismFrame(profile, link.ConfigValue.RootValue, features, FrontOnly=True)
    ReadLineLoop(profile.FieldsValue["pd_f80"], link)
    configured = {id(entry.EntryValue) for entry in link.ConfigValue.MapValue.EntriesValue}
    output = boss.FieldsValue["f528"]
    atoms = output["items"]
    if output["n"] != 1 or len(atoms) != 1:
        raise ValueError("the saved blind Boss requires one configured output atom")
    atom = atoms[0]["o"]
    if type(atom) is not ArchiveNode or atom.ClassValue != ATOM or id(atom) not in configured:
        raise ValueError("the saved blind Boss requires its actual configured output atom")
    fields = atom.FieldsValue
    feature_id = NativeNodeId(boss)
    if ((fields["f12c"], fields["f130"], fields["body_kind"]) != (feature_id, feature_id, 0)
            or boss.FieldsValue["f498"] != [{"v": fields["f140"]}]):
        raise ValueError("the configured atom does not belong to this saved blind Boss")
    value = owner.DepthValue.Parameter.FieldsValue["f58"]
    if type(value) is not float or not isfinite(value) or value <= 0.0:
        raise ValueError("the saved blind Boss requires a finite driving depth")
    return value


def config_aliases(source, destination):
    if (type(destination) is not ConfigGraph or source.VersionValue != destination.VersionValue
            or not destination.ReportValue["completed"]
            or destination.ReportValue["missing_schemas"] or destination.ReportValue["provisional_schemas"]
            or source.MapValue.CounterValue != destination.MapValue.CounterValue):
        raise ValueError("saved resolved generation requires the exact linked configuration prefix")
    before = {entry.IndexValue: entry.EntryValue for entry in source.MapValue.EntriesValue}
    after = {entry.IndexValue: entry.EntryValue for entry in destination.MapValue.EntriesValue}
    if before.keys() != after.keys():
        raise ValueError("generated configuration slot roster differs from the saved model")
    nodes = {}
    for slot, old in before.items():
        new = after[slot]
        if type(old) is ArchiveNode:
            keys = ("f140", "f12c", "f130", "body_kind") if old.ClassValue == ATOM else ()
            if type(old.FieldsValue.get("f08")) is int:
                keys = (*keys, "f08")
            if (type(new) is not ArchiveNode or old.ClassValue != new.ClassValue
                    or any(old.FieldsValue.get(key) != new.FieldsValue.get(key)
                           for key in keys)):
                raise ValueError("generated configuration node identity differs from the saved model")
            nodes[id(old)] = new
        elif old != new:
            raise ValueError("generated configuration descriptor differs from the saved model")
    if nodes.get(id(source.RootValue)) is not destination.RootValue:
        raise ValueError("generated resolved stream would alias a foreign configuration root")
    return nodes


def generate_saved_resolved(source_link, generated_config, *, writer=None):
    """Rebuild typed saved features onto newly allocated Config aliases for an unchanged save."""
    if type(source_link) is not NativeLink:
        raise ValueError("expected a linked ordinary saved source")
    graph = source_link.ResolvedValue
    report = graph.ReportValue
    if (graph.VersionValue != 19000 or graph.ContextValue != EXPECTED_CONTEXT
            or not report["completed"] or report["missing_schemas"] or report["provisional_schemas"]
            or tuple(root.ClassValue.NameValue if type(root) is ArchiveNode else None
                     for root in graph.RootsValue) != ROOT_CLASSES
            or graph.MapBase != source_link.ConfigValue.MapValue.CounterValue):
        raise ValueError("saved contents exceed one ordinary Front straight-line Boss")
    depth = proven_depth(source_link)
    display = pack("<d", depth)
    expected = ({"schema": "dm.FUN_4bd03960", "field": "data", "object_class": DISPLAY.NameValue,
                 "length_rule": "count_times_native_binary64_width", "element_type": "f64",
                 "element_count": 1, "typed_values": (depth,), "declared_length": 8, "observed_length": 8,
                 "completed": True},)
    if report["native_byte_fields"] != expected:
        raise ValueError("saved resolved data has an unclassified or mismatched packed field")
    memo = config_aliases(source_link.ConfigValue, generated_config)
    known = {id(entry.EntryValue) for entry in graph.MapValue.EntriesValue}

    def clone(value):
        if type(value) is ArchiveNode:
            key = id(value)
            if key in memo:
                return memo[key]
            if key not in known or type(value.ClassValue) is not RuntimeClass:
                raise ValueError("resolved feature references a node outside its typed map")
            new = ArchiveNode(value.ClassValue, {})
            memo[key] = new
            for name, child in value.FieldsValue.items():
                if value.ClassValue == DISPLAY and name == "f5b0":
                    if (type(child) is not dict or child.keys() != {"elem", "alloc_a", "alloc_b", "n", "data"}
                            or child["data"] != display):
                        raise ValueError("saved displayed distance differs from its driving depth")
                    new.FieldsValue[name] = {**clone({key: child[key] for key in ("elem", "alloc_a", "alloc_b", "n")}),
                                             "data": pack("<d", depth)}
                else:
                    new.FieldsValue[name] = clone(child)
            return new
        if type(value) is dict:
            return {key: clone(child) for key, child in value.items()}
        if type(value) in (tuple, list):
            return type(value)(clone(child) for child in value)
        if type(value) in (int, float, str, bool, type(None)):
            return value
        raise ValueError("saved resolved data has an opaque or unclassified typed value")

    inputs = (clone(graph.RootsValue), clone(graph.ExtraFields), 19000, generated_config.MapValue, dict(graph.ContextValue))
    if writer is not None:
        return writer(*inputs)
    return WriteResolMut(*inputs, WriteSource=True)
