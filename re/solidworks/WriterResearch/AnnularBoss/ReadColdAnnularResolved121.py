"""Read the generated stream in a fresh pinned typed SDK process."""

import base64
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from InspectRegionOwners121 import pinned_reader


def read(incoming):
    from convert.adapters.solidworks.Archive.Config.ReadConfigMut import ReadConfigMut
    from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
    from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
    from convert.adapters.solidworks.Archive.Resolved.ReadResolvedMut import ReadResolvedMut
    from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
    from convert.adapters.solidworks.Core.TypedResolved.NativeLink import NativeLink
    from convert.adapters.solidworks.Core.TypedResolved.ReadExtrude import ReadExtrude

    self_value = ArchiveNode(RuntimeClass("moExtObject_c", 1), {})
    header = ArchiveNode(RuntimeClass("moHeader_c", 1), {"f38": self_value, "f30": None})
    config = ReadConfigMut(base64.b64decode(incoming["config"], validate=True), 19000, header)
    resolved = base64.b64decode(incoming["resolved"], validate=True)
    graph = ReadResolvedMut(resolved, 19000, config.MapValue,
                            {"model_compressed_stream": 1, "model_is_part": 1, "cmgr_f658": 1})
    if not graph.ReportValue["completed"] or graph.ReportValue["missing_schemas"] or graph.ReportValue["provisional_schemas"]:
        raise ValueError("generated stream did not reach strict typed EOF")
    link = NativeLink(config, graph, "Contents/Config-0", "Contents/Config-0-ResolvedFeatures", None)
    nodes = tuple(node for node in graph.RootsValue if node is not None)
    by_id = {NativeNodeId(node): node for node in nodes
             if type(node.FieldsValue.get("f08")) is int and node.FieldsValue["f08"] >= 0}
    profile, boss = nodes[-2:]
    extrusion = ReadExtrude(link, boss, by_id)
    depth = extrusion.RequireDepth().DepthValue
    sketch = profile.FieldsValue["pd_f80"]
    dimensions = sketch.FieldsValue["dims"]
    drivers = [row["d"].FieldsValue["f28"].FieldsValue for row in dimensions["val_g1"]]
    end = boss.FieldsValue["f818"].FieldsValue
    properties = [end[key] for key in ("f148", "f14c", "f150", "f154", "f158")]
    if (extrusion.ProfileValue is not profile or properties != [0] * 5 or boss.EndOffset != len(resolved) - 4
            or sum(node.ClassValue.NameValue == "moExtrusion_c" for node in nodes) != 1):
        raise ValueError("actual cold Boss ownership or constructor property route differs")
    return {"sha256": sha256(resolved).hexdigest(), "roots": len(nodes), "eof": len(resolved),
            "profile_id": NativeNodeId(profile), "boss_id": NativeNodeId(boss), "depth_mm": depth.value_mm,
            "depth_name": depth.name, "radii": [[row["f18"].FieldsValue["f08"], row["f58"]] for row in drivers],
            "merge": end["f128"], "output_ids": [row["v"] for row in boss.FieldsValue["f498"]],
            "allocated": [profile.IndexValue, sketch.IndexValue, boss.IndexValue]}


if __name__ == "__main__":
    revision = pinned_reader(sys.argv[1])
    result = read(json.load(sys.stdin))
    print(json.dumps({"reader": revision, "result": result}, sort_keys=True, separators=(",", ":"), allow_nan=False))
