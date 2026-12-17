# SPDX-License-Identifier: MIT
from hashlib import sha256
import math

from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from InferenceGrid.Authoring.OperationFields import Require
from InferenceGrid.Authoring.Mirror.ReadGraph import ReadGraph


def Node(value, name):
    Require(
        isinstance(value, ArchiveNode)
        and value.ClassValue.NameValue == name
        and value.ClassValue.SchemaValue == 1
        and value.EndOffset is not None,
        "unproven mirror node: " + name,
    )
    return value.FieldsValue


def Items(value):
    Require(
        type(value) is dict
        and type(value.get("n")) is int
        and value["n"] == len(value["items"]),
        "incomplete mirror array",
    )
    return [entry["o"] for entry in value["items"]]


def Vector(value):
    result = [value[k] for k in ("x", "y", "z")]
    Require(
        all(type(v) in (float, int) and math.isfinite(v) for v in result),
        "invalid mirror plane vector",
    )
    return result


def Stamp(node, base):
    return dict(
        index=node.IndexValue,
        native_id=(
            node.FieldsValue.get("f08")
            if node.ClassValue.NameValue
            in ("moMirrorSolid_c", "moExtrusion_c", "moRefPlane_c")
            else None
        ),
        class_name=node.ClassValue.NameValue,
        offset=node.StartOffset,
        end=node.EndOffset,
        stream=(
            "Contents/Config-0"
            if node.IndexValue < base
            else "Contents/Config-0-ResolvedFeatures"
        ),
        atom_id=node.FieldsValue.get("f140"),
    )


def Decode(raw):
    roots, nodes, base = ReadGraph(raw)
    (mirror,) = [
        n
        for n in roots
        if n is not None and n.ClassValue.NameValue == "moMirrorSolid_c"
    ]
    fields = Node(mirror, "moMirrorSolid_c")
    Require(
        not Items(fields["f828"])
        and fields["f808"] is None
        and fields["f810"] == 1
        and fields["has_f818"] == 1
        and fields["has_f820"] == 0
        and fields["f9b0"] is None
        and not Items(fields["f888"])
        and not fields["f8d0"],
        "mirror requires single-plane body scope",
    )
    Require(
        fields["f9c0"] == fields["f9bc"] == 0, "merged or knitted mirror is unsupported"
    )
    Require(
        all(fields[k] == 0 for k in ("f9c4", "f9f8", "f9b8"))
        and all(fields[k] == 1 for k in ("f9c8", "f9cc")),
        "unqualified mirror options",
    )
    (source_ref,) = Items(fields["f848"])
    body = Node(source_ref, "moCompSolidBody_c")
    (source_atom,) = [
        n
        for n in nodes
        if n.ClassValue.NameValue == "moAtom_c"
        and n.FieldsValue["f140"] == body["f104"]
    ]
    atom = Node(source_atom, "moAtom_c")
    Require(
        atom["body_kind"] == 0
        and body["f18"] == body["f1c"] == atom["f140"]
        and body["f110"] == [{"v": atom["f140"]}],
        "mirror source body identity differs",
    )
    (seed,) = [
        n
        for n in roots
        if n is not None
        and n.ClassValue.NameValue == "moExtrusion_c"
        and n.FieldsValue["f08"] == atom["f12c"] == atom["f130"]
    ]
    Require(
        Items(seed.FieldsValue["f528"]) == [source_atom],
        "mirror seed does not own selected atom",
    )
    (result_atom,) = Items(fields["f528"])
    result_fields = Node(result_atom, "moAtom_c")
    Require(
        result_atom is not source_atom
        and result_fields["body_kind"] == 0
        and result_fields["f12c"] == result_fields["f130"] == fields["f08"]
        and fields["f400"] == [{"key": result_fields["f140"], "value": atom["f140"]}],
        "mirror output and source atom map differs",
    )
    plane_ref = fields["f9a8"]
    plane_fields = Node(plane_ref, "moPlaneRef_w")
    component_ref = plane_fields["f58"]
    component = Node(component_ref, "moCompRefPlane_c")
    Require(
        component["ff8"] is None
        and component["f58"].ClassValue.NameValue == "moUnitComponent_c"
        and plane_fields["f60"] is None
        and plane_fields["has_f10"] == plane_fields["has_f18"] == 0,
        "external or transformed mirror datum unsupported",
    )
    (plane,) = [
        n
        for n in roots
        if n is not None
        and n.ClassValue.NameValue == "moRefPlane_c"
        and n.FieldsValue["f08"] == component["ff0"]["f00"]
    ]
    datum = Node(plane.FieldsValue["f6f8"], "moDefaultRefPlnData_c")
    point, normal = Vector(datum["root"]), Vector(datum["normal"])
    Require(
        point == Vector(plane_fields["fd0"]) == Vector(fields["f818_point"])
        and normal == Vector(plane_fields["fe8"]) == Vector(fields["f818_normal"])
        and math.isclose(sum(v * v for v in normal), 1.0, rel_tol=1e-12),
        "mirror plane owners disagree",
    )
    helper = Node(fields["f9d0"], "moMatrixIndexHelper_c")
    (indices,) = Items(helper["f10"])
    (helper_body,) = Items(helper["f30"])
    helper_fields = Node(helper_body, "moCompSolidBody_c")
    index_fields = Node(indices, "suUIntArray")
    Require(
        index_fields["n"] == 1
        and index_fields["grow"] >= 0
        and index_fields["items"] == [{"v": 1}]
        and helper["f08"] == 2
        and helper_fields["ff0"] is body["ff0"]
        and helper_fields["f18"] == body["f18"],
        "mirror matrix helper changed source identity",
    )
    matrix = [
        float(i == j) - 2 * normal[i] * normal[j] for i in range(3) for j in range(3)
    ]
    shift = [2 * sum(a * b for a, b in zip(point, normal)) * v for v in normal]
    transform = matrix + shift + [1.0, 0.0, 0.0, 0.0]
    return dict(
        source=sha256(raw).hexdigest(),
        kind="mirror_body",
        merge=False,
        knit=False,
        pattern_body_count=1,
        pattern_body_names=[ReadNativeName(source_atom)],
        source_owner_name=ReadNativeName(seed),
        output_body_name=ReadNativeName(result_atom),
        plane_owner_name=ReadNativeName(plane),
        plane_owner_id=plane.FieldsValue["f08"],
        plane_point_m=point,
        plane_normal=normal,
        transform_array=transform,
        ownership={
            k: Stamp(v, base)
            for k, v in dict(
                mirror=mirror,
                source=source_atom,
                result=result_atom,
                source_reference=source_ref,
                seed=seed,
                datum=plane,
                plane_reference=plane_ref,
                plane_component=component_ref,
                helper=fields["f9d0"],
            ).items()
        },
        native_acceptance="not_established",
    )
