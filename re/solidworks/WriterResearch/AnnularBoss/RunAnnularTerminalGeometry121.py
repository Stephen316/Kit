"""Allocate and read analytic kernel geometry in the pinned #121 reader process."""

import base64
from collections import Counter
from dataclasses import replace
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from InspectRegionOwners121 import pinned_reader


def digest(blob):
    return sha256(blob).hexdigest()


def read_wire(graph):
    from convert.adapters.solidworks.Archive.Partition.WalkXmtChain import WalkXmtChain
    from convert.adapters.solidworks.Core.TypedResolved.BodyNames.ReadBodyFaces import ReadBodyFaces
    from convert.adapters.solidworks.Core.TypedResolved.BodyNames.Revolves.ReadRevLoops import ReadRevLoops

    (body,) = (node for node in graph.values() if node.KindValue == 12)
    faces = {}
    fin_owners = {}
    for key in ReadBodyFaces(graph, body, 4):
        face = graph[key]
        surface = graph[face.Integer("surface")]
        loops, fins = ReadRevLoops(graph, face, True)
        if (len(loops) != 2 or len(fins) != 2 or surface.Integer("owner") != key
                or surface.KindValue not in (50, 51) or any(fin in fin_owners for fin in fins)):
            raise ValueError("the annular solid needs two distinct loops on each actual face")
        for fin in fins:
            fin_owners[fin] = key
        sign = 1 if face.String("sense") == surface.String("sense") else -1
        fields = surface.FieldsValue
        if surface.KindValue == 50:
            faces[key] = ("cap", fields["pvec"], tuple(sign * value for value in fields["normal"]), None)
        else:
            faces[key] = ("wall", fields["pvec"], sign, fields["radius"])
    rims = {}
    used_fins = set()
    for key in WalkXmtChain(graph, body.Integer("edge"), 16, OwnerField="owner", OwnerValue=body.IndexValue):
        edge = graph[key]
        first = graph[edge.Integer("halfedge")]
        second = graph[first.Integer("other")]
        circle = graph[edge.Integer("curve")]
        fins = (first.IndexValue, second.IndexValue)
        cap, wall = sorted((fin_owners[fin] for fin in fins), key=lambda face: faces[face][0])
        center = circle.FieldsValue["centre"]
        radius = circle.FieldsValue["radius"]
        if (circle.KindValue != 31 or circle.Integer("owner") != key
                or first.String("sense") == second.String("sense") or used_fins.intersection(fins)
                or first.Integer("edge") != key or second.Integer("edge") != key
                or second.Integer("other") != first.IndexValue
                or faces[cap][:2] != ("cap", center) or faces[wall][0] != "wall" or faces[wall][3] != radius
                or (cap, wall) in rims):
            raise ValueError("an annular rim must join a distinct cap/wall pair with opposite owned fins")
        used_fins.update(fins)
        rims[cap, wall] = (center, faces[cap][2], radius, faces[wall][2])
    if (Counter(row[0] for row in faces.values()) != {"cap": 2, "wall": 2} or len(rims) != 4
            or used_fins != fin_owners.keys() or any(node.KindValue in (18, 29) for node in graph.values())):
        raise ValueError("the analytic annulus requires four complete vertex-free opposed rim pairs")
    return {
        "body_index": body.IndexValue,
        "kinds": dict(sorted(Counter(node.KindValue for node in graph.values()).items())),
        "rims": sorted(rims.values()),
    }


def generate(request):
    from convert.Geometry.Revolve.FullPolySweep import BuildFullSweep
    from convert.adapters.solidworks.Archive.Partition.LocalCylinder.MakeAnnularBody import MakeAnnularBody
    from convert.adapters.solidworks.Archive.Partition.LocalWrite.EncodeLocalXmt import EncodeLocalXmt
    from convert.adapters.solidworks.Core.TypedResolved.Geometry.LocalBody.ReadLocalBodyNodes import ReadLocalNodes
    from interchange.geometry.Models.VectorSpace import SpaceVector

    if type(request) is not dict or set(request) != {"center_m", "outer_radius_m", "inner_radius_m", "depth_mm"}:
        raise ValueError("expected only authored annular section and blind distance")
    center, outer, inner, depth = (request[key] for key in ("center_m", "outer_radius_m", "inner_radius_m", "depth_mm"))
    if (type(center) is not list or len(center) != 2
            or any(type(value) not in (int, float) or not isfinite(value) for value in (*center, outer, inner, depth))
            or not 0 < inner < outer or depth <= 0):
        raise ValueError("expected finite concentric positive radii and forward blind distance")
    inner, outer = inner * 1000, outer * 1000
    section = ((inner, 0.0), (outer, 0.0), (outer, depth), (inner, depth))
    shape = BuildFullSweep("AnnularTerminal", section, SpaceVector(center[0] * 1000, center[1] * 1000, 0.0),
                           SpaceVector(0, 0, 1), SpaceVector(1, 0, 0))
    # This local transmit carries only topology. The caller retains the actual Boss and configured atom.
    shape = replace(shape, bodies=(replace(shape.bodies[0], design_body_id=""),))
    nodes = MakeAnnularBody(shape)
    local = EncodeLocalXmt(nodes)
    decoded, _ = ReadLocalNodes(local, AllowPeriodic=True)
    if tuple(decoded.values()) != nodes:
        raise ValueError("the generated local transmit does not preserve its allocated analytic nodes")
    return {"local": base64.b64encode(local).decode(), "wire": read_wire(decoded)}


def observe(path):
    from convert.Geometry.Parasolid import DecodePartData
    from convert.adapters.solidworks.Archive.Partition.ReadActiveNodes import ReadActiveNodes
    from convert.adapters.solidworks.Archive.Partition.ReadHistMarks import ReadHistMarks
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from convert.adapters.solidworks.Container.Format import KPartitionStream
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink

    original = path.read_bytes()
    if digest(original) != "2a9846fa9ddc882ef3b848dfc311a7859d102ab9fa7687769cdba88a7b510439":
        raise ValueError("expected the disclosed D19 concentric discovery part")
    archive = SldprtArchive.from_bytes(original)
    link = ReadNativeLink(archive, 0)
    for graph in (link.ConfigValue, link.ResolvedValue):
        state = graph.ReportValue
        if not state["completed"] or state["missing_schemas"] or state["provisional_schemas"]:
            raise ValueError("pinned typed model graph is incomplete")
    boss, = (node for node in link.ResolvedValue.RootsValue
             if node is not None and node.ClassValue.NameValue == "moExtrusion_c")
    partition = archive.require(KPartitionStream)
    active, delta = DecodePartData(partition, KPartitionStream)
    if (active.kind, delta.kind) != ("partition", "deltas"):
        raise ValueError("unexpected physical D19 partition members")
    nodes = ReadActiveNodes(active.data)
    marks = ReadHistMarks(delta.data, nodes)
    boss_mark = boss.FieldsValue["f3d0"]
    config_mark = link.ConfigValue.RootValue.FieldsValue["fe38"]
    if marks != (boss_mark.FieldsValue["f18"], config_mark.FieldsValue["f18"]):
        raise ValueError("the geometry and rollback marks do not belong to the same Boss and Config")
    attributes = Counter((nodes[node.Integer("owner")].KindValue, nodes[node.Integer("definition")].IndexValue)
                         for node in nodes.values() if node.KindValue == 81)
    return {
        "source_sha256": digest(original), "partition_sha256": digest(partition),
        "active_sha256": digest(active.data), "delta_sha256": digest(delta.data),
        "wire": read_wire(nodes), "selected_activation": marks,
        "boss_config_mark_objects": [boss_mark.IndexValue, config_mark.IndexValue],
        "attribute_owner_kind_and_definition": [[owner, definition, count]
                                                for (owner, definition), count in sorted(attributes.items())],
    }


if __name__ == "__main__":
    revision = pinned_reader(sys.argv[1])
    if sys.argv[2:] == ["generate"]:
        print(json.dumps(generate(json.load(sys.stdin)), sort_keys=True, allow_nan=False))
    elif len(sys.argv) == 4 and sys.argv[2] == "observe":
        print(json.dumps({"revision": revision, **observe(Path(sys.argv[3]))}, sort_keys=True, allow_nan=False))
    else:
        raise SystemExit("expected <pinned-checkout> generate | observe <D19>")
