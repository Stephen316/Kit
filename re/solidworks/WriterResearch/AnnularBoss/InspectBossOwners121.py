"""Independently read the configured extrusion owners with pinned #121."""

from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from InspectRegionOwners121 import pinned_reader


def record(node):
    return {"span": [node.StartOffset, node.EndOffset], "object": node.IndexValue}


def inspect(path, partition=False):
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
    from convert.adapters.solidworks.Core.TypedResolved.ReadExtrude import ReadExtrude
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink

    data = path.read_bytes()
    archive = SldprtArchive.from_bytes(data)
    link = ReadNativeLink(archive, 0)
    for graph in (link.ConfigValue, link.ResolvedValue):
        evidence = graph.ReportValue
        if not evidence["completed"] or evidence["missing_schemas"] or evidence["provisional_schemas"]:
            raise ValueError("pinned typed model graph is incomplete")
    roots = tuple(node for node in link.ResolvedValue.RootsValue if node is not None)
    by_id = {NativeNodeId(node): node for node in roots
             if type(node.FieldsValue.get("f08")) is int and node.FieldsValue["f08"] >= 0}
    profile, = (node for node in roots if node.ClassValue.NameValue == "moProfileFeature_c")
    boss, = (node for node in roots if node.ClassValue.NameValue == "moExtrusion_c")
    extrusion = ReadExtrude(link, boss, by_id)
    if roots[-1] is not boss or extrusion.ProfileValue is not profile or extrusion.ParentsValue != (profile,):
        raise ValueError("terminal blind extrusion does not own its actual local profile")
    fields = boss.FieldsValue
    end = fields["f818"]
    display = end.FieldsValue["f18"]
    df = display.FieldsValue
    (handle_row,) = df["f850"]
    handle = handle_row["o"]
    dimension = handle.FieldsValue["ff0"]
    dim = dimension.FieldsValue
    driver = extrusion.RequireDepth()
    outputs = []
    for row in fields["f528"]["items"]:
        atom = row["o"]
        af = atom.FieldsValue
        if (atom.ClassValue.NameValue != "moAtom_c" or af["body_kind"] != 0
                or af["f12c"] != af["f130"] or af["f130"] != NativeNodeId(boss)):
            raise ValueError("output atom is not the attained solid producer")
        outputs.append({"object": atom.IndexValue, "body_id": af["f140"], "producer": af["f130"]})
    if [row["body_id"] for row in outputs] != [row["v"] for row in fields["f498"]]:
        raise ValueError("configured and resolved output orders differ")
    chain_nodes = [row["chain"] for row in profile.FieldsValue["d5c0"]["f2a8"]]
    result = {
        "sha256": sha256(data).hexdigest(),
        "profile": {**record(profile), "id": NativeNodeId(profile)},
        "chains": [record(node) for node in chain_nodes],
        "boss": {**record(boss), "id": NativeNodeId(boss), "name": fields["f18"].FieldsValue["f08"]},
        "boss_base": {key: fields[key] for key in ("f29c", "f2b8", "f2bc", "f2b0", "f1e0", "f2b4",
                                                    "f300", "f301", "hidden", "f2a4", "f2a0", "f2ac")},
        "outputs": outputs,
        "has_body_chooser": [fields[key] for key in ("has_f4a8", "has_f4b0", "has_f4c0")],
        "save_subtypes": [fields["f540"], fields["f544"]],
        "end": {**record(end), "is_reversed": extrusion.IsReversed, "mode": str(extrusion.ModeValue)},
        "display": record(display),
        "distance": {"handle": record(handle), "dimension": record(dimension), "favorite": record(df["f688"]),
                     "dimension_id": dim["f50"], "retained": dim["refcount"], "anchor": tuple(dim["f80"][axis] for axis in "xyz"),
                     "witness": df["f8b0"], "arrows": [df["f870"], df["f874"]], "pose": dim["ff0"],
                     "depth_copies": [df["fad0"], df["f5b0"]["data"].hex()],
                     "start": record(end.FieldsValue["f140"]),
                     "merge_requested": end.FieldsValue["f128"],
                     "end_properties": [end.FieldsValue[key] for key in ("f148", "f14c", "f150", "f154", "f158")]},
        "driver": {**record(driver.Parameter), "name": driver.DepthValue.name, "depth_mm": driver.DepthValue.value_mm,
                   "owner": dict(driver.DepthValue.TypedOwner)},
    }
    if partition:
        result["partition"] = inspect_partition(archive, link, boss)
    return result


def inspect_partition(archive, link, boss):
    from convert.Geometry.Parasolid import DecodePartData
    from convert.adapters.solidworks.Archive.Partition.ReadActiveNodes import ReadActiveNodes
    from convert.adapters.solidworks.Archive.Partition.ReadHistMarks import ReadHistMarks
    from convert.adapters.solidworks.Container.Format import KPartitionStream
    mark = boss.FieldsValue["f3d0"]
    configuration_mark = link.ConfigValue.RootValue.FieldsValue["fe38"]
    source = archive.require(KPartitionStream)
    sections = DecodePartData(source, KPartitionStream)
    if len(sections) != 2:
        raise ValueError("the saved partition must contain one active and one rollback payload")
    active = sections[0]
    delta = sections[1]
    if (active.kind, delta.kind) != ("partition", "deltas"):
        raise ValueError("unexpected physical partition sections")
    selected, activation = ReadHistMarks(delta.data, ReadActiveNodes(active.data))
    if (selected, activation) != (mark.FieldsValue["f18"], configuration_mark.FieldsValue["f18"]):
        raise ValueError("partition historical marks do not own the linked feature and activation")
    return {**record(mark), "history": [selected, activation], "sha256": sha256(source).hexdigest(),
            "payloads": [active.sha256, delta.sha256]}


if __name__ == "__main__":
    args = sys.argv[1:]
    partition = args[0] == "--partition"
    if partition:
        args = args[1:]
    revision = pinned_reader(args[0])
    result = [inspect(Path(path), partition) for path in args[1:]]
    print(json.dumps({"revision": revision, "cases": result},
                     sort_keys=True, allow_nan=False, separators=(",", ":")))
