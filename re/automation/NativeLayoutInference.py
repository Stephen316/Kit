# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import json
import re
import sys
from pathlib import Path
from collections import Counter

from InferenceInputs import read_input, read_json_input, sha256

KIND = "inference.native-layout"
SCOPE = "solidworks-saved-carrier-dispatch"
AUTHORITIES = {
    "trim": (133, "8fb352968f34ccf229e5b97b762c772f55743c8958ab77f8215a834070c763a5"),
    "owner": (141, "e20e859e81c8f71f34629e6ed6aa97affca47bae1a77afaffcf81c71edf847f3"),
}


def evaluate(session, inputs, scope):
    sdk = Path(__file__).resolve().parents[2] / "src"
    sys.path.insert(0, str(sdk))
    import convert
    if not Path(convert.__file__).resolve().is_relative_to(sdk.resolve()):
        raise ValueError("native layout inference requires this pinned checkout SDK")
    from convert.Geometry.Parasolid import ParaHeaderData
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from convert.adapters.solidworks.Container.Parasolid import DecodePartition
    from convert.adapters.solidworks.Archive.Partition.Current.Attributed.AttributedShapes import KAttributedShapes, KAttributedTargets
    from convert.adapters.solidworks.Archive.Partition.KernelShapes import KKernelShapes
    from convert.adapters.solidworks.Archive.Partition.ReadXmtShapeMut import ReadXmtShapeMut
    from convert.adapters.solidworks.Archive.Partition.SchemaHeader import SchemaHeader
    from convert.adapters.solidworks.Archive.Partition.XmtCursor import XmtCursor

    if scope != SCOPE or set(inputs) != {"plan", "source", *AUTHORITIES}:
        raise ValueError("native layout inference requires its reviewed discovery inputs")
    plan = read_json_input(session, inputs["plan"])
    source = read_input(session, inputs["source"], 64 * 1024 * 1024)
    source_pin = sha256(source)
    if set(plan) != {"scope", "source_sha256", "capture_revision"} or plan["scope"] != scope or plan["source_sha256"] != source_pin:
        raise ValueError("native layout source differs from its capture plan")
    if not isinstance(plan["capture_revision"], str) or re.fullmatch("[0-9a-f]{40}", plan["capture_revision"]) is None:
        raise ValueError("native layout capture revision is not pinned")
    authorities = {}
    for role, (kind, pin) in AUTHORITIES.items():
        raw = read_input(session, inputs[role], 128 * 1024)
        if sha256(raw) != pin:
            raise ValueError("native layout authority differs from its traced loader receipt")
        record = json.loads(raw)
        shape = KAttributedShapes[kind]
        fields = [(f.NameValue, f.EncodingValue, f.PointerClass, f.CountValue) for f in shape.FieldsValue]
        if record["kind"] != kind or record["embedding_base"] != 13006 or record["active_schema"] != 37102 or record["kernel"]["sha256"] != "2a0b45e9778c42acaa9a955d4dd4826c8892ac3be08532b819778c7989c66969" or SchemaHeader(shape) != b"\xff":
            raise ValueError("native layout authority selects a different kernel schema")
        for name in ("base_layout", "current_layout"):
            layout = record[name]
            if layout["name"] != shape.NameValue or layout["class_transmittable"] is not True or not all(f["transferred"] is True for f in layout["fields"]) or [(f["name"], f["encoding"], f["pointer_class"], f["count"]) for f in layout["fields"]] != fields:
                raise ValueError("existing attributed declaration differs from the loader transfer fields")
        authorities[role] = pin
    archive = SldprtArchive.from_bytes(source)
    stream = "Contents/Config-0-Partition"
    (active,) = (p for p in DecodePartition(archive.Require(stream), stream) if p.kind == "partition")
    header = ParaHeaderData(active.data)
    if header is None or header.schema != "SCH_3701250_37102_13006" or header.description != ": TRANSMIT FILE (partition) created by modeller version 3701250":
        raise ValueError("native layout source uses an unqualified transmit schema")
    grammar = {**KKernelShapes, **{kind: KAttributedShapes[kind] for kind, _ in AUTHORITIES.values()}}
    cursor = XmtCursor(active.data[header.body_offset:])
    nodes = {}
    while (kind := cursor.ReadKind()) != 1:
        if kind not in grammar or kind in (3, 4) or len(nodes) >= 4096:
            raise ValueError("native layout walk reached an unknown record or unsupported ownership")
        node = ReadXmtShapeMut(cursor, kind, grammar[kind])
        if node.IndexValue in nodes:
            raise ValueError("native layout walk repeated an object identity")
        nodes[node.IndexValue] = node
    cursor.FinishRead()
    worlds = [n for n in nodes.values() if n.KindValue == 101]
    if len(worlds) != 1 or worlds[0].IndexValue != 1 or worlds[0].Integer("alive") != 1:
        raise ValueError("native layout walk has no unique live world")
    pointers = 0
    for node in nodes.values():
        for field in grammar[node.KindValue].FieldsValue:
            if field.EncodingValue != "p":
                continue
            refs = node.Indexes(field.NameValue) if field.CountValue else (node.Integer(field.NameValue),)
            for ref in filter(None, refs):
                if ref not in nodes:
                    raise ValueError("native layout walk left an unresolved pointer")
                admitted = KAttributedTargets.get(field.PointerClass, frozenset((field.PointerClass,)))
                if nodes[ref].KindValue not in admitted:
                    raise ValueError("native layout pointer target is outside the traced attributed roster")
                pointers += 1
    kinds = Counter(n.KindValue for n in nodes.values())
    selected = sorted(kind for kind, _ in AUTHORITIES.values())
    if any(not kinds[kind] for kind in selected):
        raise ValueError("native layout source does not exercise both traced carriers")
    missing = [kind for kind in selected if kind not in KKernelShapes]
    return {"inference_version": 1, "kind": KIND, "scope": scope, "source_sha256": [source_pin],
            "assessment": {"status": "supported_layout" if missing == selected else "already_mapped" if not missing else "partial_dispatch",
                           "missing_classes": missing, "authorities": authorities, "node_count": len(nodes), "resolved_pointers": pointers,
                           "capture_revision": plan["capture_revision"], "class_counts": {str(k): kinds[k] for k in selected},
                           "hypothesis": "Share the existing loader-traced attributed carrier declarations with ordinary current partition dispatch; preserve all typed ownership guards"}}
