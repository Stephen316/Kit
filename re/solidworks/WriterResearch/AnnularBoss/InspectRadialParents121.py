"""Read U1 display ownership and fields via an independently pinned typed reader."""

from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from InspectRegionOwners121 import pinned_reader


def inspect(path):
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink

    data = path.read_bytes()
    link = ReadNativeLink(SldprtArchive.from_bytes(data), 0)
    for graph in (link.ConfigValue, link.ResolvedValue):
        evidence = graph.ReportValue
        if not evidence["completed"] or evidence["missing_schemas"] or evidence["provisional_schemas"]:
            raise ValueError("radial owner graph requires complete independent decoding")
    profile, = (node for node in link.ResolvedValue.RootsValue if node and node.ClassValue.NameValue == "moProfileFeature_c")
    origin, = (node for node in link.ResolvedValue.RootsValue if node and node.ClassValue.NameValue == "moOriginProfileFeature_c")
    sketch = profile.FieldsValue["pd_f80"]
    coords = sketch.FieldsValue["points"]
    arcs = sketch.FieldsValue["arcs"]
    dims = sketch.FieldsValue["dims"]
    display_list = dims["f118"]
    pf = profile.FieldsValue
    support = pf["pd_f78"]
    component = support.FieldsValue["f58"]
    part = component.FieldsValue["owner"]
    ref = support.FieldsValue["ff0"]
    (datum,) = (node for node in link.ResolvedValue.RootsValue if node and node.ClassValue.NameValue == "moRefPlane_c"
                and node.FieldsValue["f08"] == ref["f00"])
    if part is not link.ConfigValue.RootValue:
        raise ValueError("profile support does not reach the actual configured part")
    result = []
    for row in display_list.FieldsValue["items"]:
        display = row["o"]
        fields = display.FieldsValue
        (handle_row,) = fields["f850"]
        handle = handle_row["o"]
        hd = handle.FieldsValue
        slot = hd["ff8"]
        owner = dims["val_g1"][slot]["d"]
        param = owner.FieldsValue["f28"]
        center = fields["f958"]
        arc = arcs[owner.FieldsValue["h1"].FieldsValue["idx"]]["arc"]
        actual_center = coords[arc["fdc_s"]]["point"]["pos"]
        if hd["ff0"] is not sketch or {k: center[k] for k in "xy"} != actual_center:
            raise ValueError("radial display does not own actual sketch centre and driver")
        display_fields = ("f58", "f2b0", "f870", "f874", "f878", "f7f8", "f880", "f8a8", "f8b0", "f950",
                          "f958", "f988", "f8c0", "fa38", "fad0", "fb60", "fb64", "fe40", "ff80", "ffd8")
        values = {key: fields[key] for key in display_fields}
        values["text"] = fields["f6a0"]["f38"]
        values["cached"] = fields["f5b0"]["data"].hex()
        result.append({"span": [display.StartOffset, display.EndOffset], "object": display.IndexValue,
                       "handle": [handle.StartOffset, handle.EndOffset, handle.IndexValue],
                       "favorite": [fields["f688"].StartOffset, fields["f688"].EndOffset, fields["f688"].IndexValue],
                       "slot": slot, "driver": param.FieldsValue["f58"], "fields": values})
    return {"sha256": sha256(data).hexdigest(), "sketch": sketch.IndexValue,
            "sketch_span": [sketch.StartOffset, sketch.EndOffset], "profile_span": [profile.StartOffset, profile.EndOffset],
            "profile_id": pf["f08"], "profile_name": pf["f18"].FieldsValue["f08"], "profile_object": profile.IndexValue,
            "origin_sketch": origin.FieldsValue["pd_f80"].IndexValue,
            "profile_history": {key: pf[key] for key in ("f29c", "f2b8", "f2bc", "f2b0", "f1e0", "f2b4",
                                                           "f300", "f301", "hidden", "f2a4", "f2a0", "f2ac")},
            "profile_support": {"datum_id": ref["f00"], "reference_time": ref["f08"], "access": pf["pd_f2a0"],
                                "datum_object": datum.IndexValue, "part_object": part.IndexValue,
                                "span": [support.StartOffset, support.EndOffset], "object": support.IndexValue,
                                "component_at": component.StartOffset},
            "counts": [len(coords), len(arcs)],
            "region_list_at": sketch.FieldsValue["f5d8"].StartOffset, "list_object": display_list.IndexValue,
            "span": [display_list.StartOffset, display_list.EndOffset], "displays": result}


if __name__ == "__main__":
    rev = pinned_reader(sys.argv[1])
    print(json.dumps({"reader": rev, "cases": [inspect(Path(path)) for path in sys.argv[2:]]},
                     sort_keys=True, separators=(",", ":"), allow_nan=False))
