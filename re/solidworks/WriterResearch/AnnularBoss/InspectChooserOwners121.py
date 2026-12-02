"""Independently disclose the reached body chooser identities with pinned #121."""

from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from InspectRegionOwners121 import pinned_reader


def selection(node):
    if node is None:
        return None
    fields = node.FieldsValue
    reference = fields["f10"]["f10"]
    ref = reference.FieldsValue
    return {
        "class": node.ClassValue.NameValue, "object": node.IndexValue, "occurrence": fields["f38"],
        "span": [node.StartOffset, node.EndOffset], "reference_span": [reference.StartOffset, reference.EndOffset],
        "reference_object": reference.IndexValue,
        "file_object": ref["f08"].IndexValue, "producer": ref["f10"]["f00"],
        "reference_time": ref["f10"]["f08"],
    }


def faces(body):
    return [row["o"] for row in body.FieldsValue["f08"]["items"]]


def centre(body):
    (row,) = body.FieldsValue["f48"]["items"]
    return row["o"]


def selections(face):
    fields = face.FieldsValue
    rows = fields["f10"]
    if fields["f08"] != len(rows):
        raise ValueError("the typed face's cardinality differs from its ordered selection")
    return tuple(row["f08"] for row in rows)


def inspect(path):
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink

    data = path.read_bytes()
    link = ReadNativeLink(SldprtArchive.from_bytes(data), 0)
    for graph in (link.ConfigValue, link.ResolvedValue):
        evidence = graph.ReportValue
        if not evidence["completed"] or evidence["missing_schemas"] or evidence["provisional_schemas"]:
            raise ValueError("pinned typed model graph is incomplete")
    boss, = (node for node in link.ResolvedValue.RootsValue
             if node is not None and node.ClassValue.NameValue == "moExtrusion_c")
    fields = boss.FieldsValue
    primary = fields["f4a8"]
    secondary = fields["f4b0"]
    repeated = fields.get("f4c0")
    for chooser in (primary, secondary, repeated):
        if chooser is not None and chooser["f68"] is not boss:
            raise ValueError("chooser does not refer back to its actual Boss")
    originals = [row["o"] for row in primary["f48"]["items"]]
    original_faces = [faces(body) for body in originals]
    if repeated is None:
        copies = []
    else:
        copies = [row["o"] for row in repeated["f48"]["items"]]
        for originals_for_body, copy in zip(original_faces, copies, strict=True):
            for original, face in zip(originals_for_body, faces(copy), strict=True):
                if any(left is not right for left, right in zip(selections(original), selections(face), strict=True)):
                    raise ValueError("repeated face does not alias the actual ordered primary identities")
    selected = []
    for body, rows in zip(originals, original_faces, strict=True):
        item = {"span": [body.StartOffset, body.EndOffset], "object": body.IndexValue, "faces": [],
                "face_spans": [[face.StartOffset, face.EndOffset] for face in rows]}
        item["box"] = centre(body).FieldsValue
        item["box_object"] = centre(body).IndexValue
        for face in rows:
            parts = [selection(node) for node in selections(face)]
            actual = [node for node in parts if node is not None]
            if any(row["producer"] != fields["f08"] for row in actual):
                raise ValueError("primary surface selector belongs to a different producer")
            item["faces"].append(parts)
        selected.append(item)
    first = next(node for node in selections(original_faces[0][0]) if node is not None)
    historical = first.FieldsValue["f10"]["f10"].FieldsValue["f08"]
    document = historical.FieldsValue
    shared = document["shared"]
    if (shared["h18"].FieldsValue["f08"] or any(shared[field] for field in ("f08", "f38", "f40", "f50", "f35"))
            or any(value for name, value in document.items() if name not in ("shared", "refcfg"))
            or document["refcfg"]["f10"] != 0):
        raise ValueError("unsupported standalone historical document state")
    return {
        "sha256": sha256(data).hexdigest(),
        "boss": {"id": fields["f08"], "object": boss.IndexValue},
        "output_count": fields["f528"]["n"],
        "chooser_flags": [fields[key] for key in ("f4a0", "f4b8", "has_f4c0", "has_f4c8")],
        "output_objects": [row["o"].IndexValue for row in fields["f528"]["items"]],
        "historical": {"title": shared["h10"].FieldsValue["f08"], "saved_time": shared["f28"],
                       "configuration": document["refcfg"]["f08"], "object": historical.IndexValue,
                       "span": [historical.StartOffset, historical.EndOffset]},
        "secondary_items": secondary["f48"]["n"],
        "originals": selected,
        "repeated": [
            {"row_start": first.StartOffset, "row_end": last.EndOffset,
             "object": item.IndexValue, "face_objects": [first.IndexValue, last.IndexValue],
             "body_span": [item.StartOffset, item.EndOffset], "box": centre(item).FieldsValue,
             "box_object": centre(item).IndexValue}
            for item in copies for first, last in [faces(item)]
        ],
    }


if __name__ == "__main__":
    revision = pinned_reader(sys.argv[1])
    print(json.dumps({"revision": revision, "cases": [inspect(Path(path)) for path in sys.argv[2:]]},
                     sort_keys=True, allow_nan=False, separators=(",", ":")))
