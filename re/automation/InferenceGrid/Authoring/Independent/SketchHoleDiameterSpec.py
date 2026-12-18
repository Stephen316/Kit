# SPDX-License-Identifier: MIT
"""Read an ordinary sketch hole's diameter from its owned radial parameter."""

from hashlib import sha256
from math import hypot, isclose, isfinite
from pathlib import Path
from struct import error as StructError, unpack_from

from OperationFields import ReadBytes, Require


STREAM = "Contents/Config-0-ResolvedFeatures"


def ReadDiameter(sketch, reader, info):
    from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
    from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
    from convert.adapters.solidworks.Archive.Views.RequireScalar import RequireScalar
    from convert.adapters.solidworks.Core.TypedResolved.Lines.LineIndex import LineIndex
    from convert.adapters.solidworks.Core.TypedResolved.NativeRecord import NativeRecord
    from convert.adapters.solidworks.Core.TypedResolved.NativeRows import NativeRows
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName
    from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative

    sketch = RequireNative(sketch, "sgSketch")
    fields = sketch.FieldsValue
    points = NativeRows(fields.get("points"))
    arcs = NativeRows(fields.get("arcs"))
    Require(fields.get("npoints") == len(points) and fields.get("narcs") == len(arcs) == 1
            and all(not fields.get(key) for key in ("lines", "texts", "hatches", "ellipses", "parabolas",
                    "splines", "planes", "cylinders", "spheres", "cones", "parametric", "blocks")),
            "sketch-hole profile does not own one ordinary circle")
    arc = NativeRecord(arcs[0].get("arc"))
    member = arc.get("f08")
    seam = LineIndex(arc, "fc8_s", "fc8", 65535)
    center = LineIndex(arc, "fdc_s", "fdc", 65535)
    Require(arcs[0].get("flags") == 0 and arc.get("ext") is None
            and tuple(arc.get(key) for key in ("f54", "f38", "fd0", "fd8")) == (4, 1, 1, 1)
            and type(member) is int and member > 0
            and 0 <= seam < len(points) and 0 <= center < len(points)
            and seam == LineIndex(arc, "fcc_s", "fcc", 65535) and seam != center,
            "sketch-hole radial operand is not a closed local circle")
    positions = [NativeRecord(NativeRecord(points[index].get("point")).get("pos")) for index in (seam, center)]
    separation = [RequireScalar(positions[0].get(axis)) - RequireScalar(positions[1].get(axis)) for axis in ("x", "y")]
    radius_m = hypot(*separation)
    Require(isfinite(radius_m) and radius_m > 0, "sketch-hole circle radius is invalid")

    dimensions = NativeRecord(fields.get("dims"))
    values = NativeRows(dimensions.get("val_g1"))
    Require(dimensions.get("ng1") == len(values) == 1, "sketch hole must own one radial dimension")
    dim = RequireNative(values[0].get("d"), "sgCircleDim")
    dim_fields = dim.FieldsValue
    driver = dim_fields.get("f50")
    active = RequireNative(dim_fields.get("h1"), "sgArcHandle")
    inactive = RequireNative(dim_fields.get("h2"), "sgEntHandle")
    Require(tuple(dim_fields.get(key) for key in ("f80", "f90", "f68")) == (15, 2, 0)
            and type(driver) is int and driver > 0
            and tuple(active.FieldsValue.get(key) for key in ("idx", "f1c", "f08")) == (0, -1, 0)
            and tuple(inactive.FieldsValue.get(key) for key in ("idx", "f18", "f1c", "f08")) == (0x777f, -2, -1, 0),
            "sketch-hole diameter does not select the local circle")

    display_list = RequireNative(dimensions.get("f118"), "suObList")
    displays = [row.get("o") for row in NativeRows(display_list.FieldsValue.get("items"))]
    Require(all(isinstance(node, ArchiveNode) for node in displays), "sketch-hole dimension display is missing")
    radial = [node for node in displays if node.ClassValue == RuntimeClass("moDisplayRadialDim_c", 1)]
    Require(len(radial) == 1, "sketch hole must own one radial display")
    display = radial[0]
    handles = NativeRows(display.FieldsValue.get("f850"))
    Require(len(handles) == 1, "sketch-hole radial display must own one handle")
    shown = RequireNative(handles[0].get("o"), "moSkDimHandleRadial_c")
    Require(shown.FieldsValue.get("ff0") is sketch and shown.FieldsValue.get("ff8") == 0
            and shown.FieldsValue.get("fe8") is None and shown.FieldsValue.get("f100") is None,
            "sketch-hole radial display does not reach the owned diameter dimension")

    parameter = RequireNative(dim_fields.get("f28"), "moLengthParameter_c")
    owners = ((sketch, dim), (dim, parameter), (dim, active), (dim, inactive),
              (sketch, display_list), (display_list, display), (display, shown))
    def End(node):
        return reader.Cursor.GetOffset() if node is sketch else node.EndOffset

    Require(all(parent.ClassValue == RuntimeClass(parent.ClassValue.NameValue, 1)
                and child.ClassValue == RuntimeClass(child.ClassValue.NameValue, 1)
                and parent.StartOffset < child.StartOffset < End(child) <= End(parent)
                for parent, child in owners), "sketch-hole diameter escapes its local typed records")
    value = RequireScalar(parameter.FieldsValue.get("f58"))
    offset = parameter.EndOffset - 9
    data = reader.Cursor.BytesValue
    Require(type(parameter.FieldsValue.get("f68")) is int and parameter.FieldsValue["f68"] == 0
            and parameter.StartOffset < offset and data[offset + 8] == 0
            and unpack_from("<d", data, offset)[0] == value and isfinite(value * 1000) and value > 0
            and isclose(value, radius_m * 2, rel_tol=1e-11, abs_tol=1e-12),
            "sketch-hole parameter bytes and owned circle disagree")
    provenance = dict(stream=STREAM, slot="pd_f80.dims.val_g1.d.f28.f58", field="f58", offset=offset,
                      length=8, encoding="f64le", unit="m", dimension_id=driver,
                      parameter_name=ReadNativeName(parameter), circle_id=member,
                      owners=[dict(record_class=node.ClassValue.NameValue, schema=1, offset=node.StartOffset,
                                   end=End(node)) for node in (sketch, dim, parameter, active, display, shown)])
    return dict(owner_id=info["native_hole_id"], profile_id=info["native_sketch_id"],
                owner=info["hole"], profile=info["sketch"], diameter_m=value,
                diameter_mm=value * 1000, radius_mm=radius_m * 1000, provenance=provenance)


def Extract(raw, owner_id):
    """Return the serialized diameter for one exact source hole owner."""
    from HoleTypedSupport import ReadSketch

    Require(type(owner_id) is int and owner_id > 0, "invalid sketch-hole diameter owner id")
    fields = ReadSketch(raw, ReadDiameter)
    Require(fields["owner_id"] == owner_id, "requested sketch-hole diameter owner differs")
    return fields


def Project(path, source_sha256, owner_id):
    """Return one source-pinned provisional diameter observation."""
    result = dict(status="held", source=source_sha256, owner_id=owner_id, publication=False,
                  native_acceptance="not_established")
    try:
        file = Path(path).absolute()
        raw = ReadBytes(file)
        Require(sha256(raw).hexdigest() == source_sha256, "working sketch-hole diameter source pin changed")
        fields = Extract(raw, owner_id)
        Require(ReadBytes(file) == raw, "working sketch-hole source changed during decode")
        return dict(result, status="provisional", diameter_m=fields["diameter_m"],
                    diameter_mm=fields["diameter_mm"], fields=fields)
    except (ValueError, KeyError, TypeError, OSError, StructError) as error:
        return dict(result, reason=str(error)[:240])
