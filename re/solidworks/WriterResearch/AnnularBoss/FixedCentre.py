"""Generate the bounded annular fixed-centre logical value group."""

from dataclasses import dataclass
from struct import pack

from DisplayHandle import EncodeEmptyHandle
from RadialValues import (
    RADIAL_CLASS, VALUE_CLASSES, VALUE_OBJECTS, require_compact_capacity, write_annular_sketch_values,
)
from SketchDimBase import WriteDimBase
from SketchGeometry import AnnularGeometry, AnnularPoint
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
from convert.adapters.solidworks.Config.RootLayout import KConfigGen
from convert.adapters.solidworks.Container.Archive import EncodeObjectRef, KBigObjectTag

FIXED_POINT_KIND = 17
POINT_HANDLE = "sgPointHandle"
DISPLAY_HANDLE = "moSkDimHandleRadial_c"


@dataclass(frozen=True)
class FixedCentre:
    point: AnnularPoint


def write_fixed_centre_sketch(writer, generation, geometry, drivers, allocator, constraint):
    """Write geometry, G1 radius values and the logical group up to the display list."""
    if generation != KConfigGen or type(geometry) is not AnnularGeometry:
        raise ValueError("expected an ordinary version-19000 annular sketch")
    if type(constraint) is not FixedCentre or any(constraint.point is not arc.center for arc in geometry.arcs):
        raise ValueError("fixed-point relation must own the actual shared centre")
    center_slot = next(slot for slot, point in enumerate(geometry.points) if point is constraint.point)
    require_compact_capacity(writer, VALUE_CLASSES | {POINT_HANDLE}, VALUE_OBJECTS + 1)

    values = write_annular_sketch_values(writer, generation, geometry, drivers, allocator)
    writer.raw(pack("<4H", 0, 0, 0, 1))
    WriteDimBase(writer, -1, FIXED_POINT_KIND)
    writer.raw(pack("<2H", 0xFFFE, 0))
    writer.begin_object(POINT_HANDLE, 1)
    writer.raw(pack("<H2i", center_slot, -1, 0))
    writer.zeros(7 * 2)
    return values


def bind_radial_display_handle(geometry, values, value):
    """Bind the U1 owner reference and slot without constructing a display body."""
    if (type(geometry) is not AnnularGeometry or type(values) is not tuple
            or len(values) != len(geometry.arcs)
            or any(type(row) is not ArchiveNode or row.ClassValue != RuntimeClass(RADIAL_CLASS, 1)
                   or row.FieldsValue.get("arc_owner") is not arc
                   for row, arc in zip(values, geometry.arcs, strict=True))):
        raise ValueError("display registration requires the actual sketch G1 values")
    for slot, candidate in enumerate(values):
        if candidate is value:
            return ArchiveNode(RuntimeClass(DISPLAY_HANDLE, 1), {"ff0": geometry, "ff8": slot, "value": value})
    raise ValueError("display registration does not own the requested G1 value")


def write_radial_display_handle(writer, generation, owner, sketch_object, geometry, values, value):
    """Write just the local U1 handle in a caller-owned display object map."""
    if generation != KConfigGen or owner is not geometry or type(sketch_object) is not int:
        raise ValueError("radial display handle requires its allocated annular sketch")
    if not 0 < sketch_object < min(writer.next_index, KBigObjectTag) or writer.objects.get(sketch_object) != "sgSketch":
        raise ValueError("radial display handle requires a local sketch object reference")
    binding = bind_radial_display_handle(geometry, values, value)
    require_compact_capacity(writer, {DISPLAY_HANDLE}, 1)
    writer.begin_object(DISPLAY_HANDLE, 1)
    writer.raw(EncodeEmptyHandle(generation))
    writer.raw(EncodeObjectRef(sketch_object))
    writer.i32(binding.FieldsValue["ff8"])
