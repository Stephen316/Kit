"""Generate the actual G1 radius values owned by a bounded annular sketch."""

from dataclasses import dataclass
from math import isclose
from struct import pack

from SketchDimBase import WriteDimBase
from SketchGeometry import ARC_HANDLE, AnnularArc, AnnularGeometry, write_annular_geometry
from convert.adapters.solidworks.Archive.Construction.Nodes.InitNodeMut import InitNodeMut
from convert.adapters.solidworks.Archive.Construction.Nodes.PersistentIds import PersistentIds
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
from convert.adapters.solidworks.Config.RootLayout import KConfigGen
from convert.adapters.solidworks.Container.Archive import EncodeNull, EncodeString, KBigObjectTag

RADIAL_CLASS = "sgCircleDim"
LENGTH_CLASS = "moLengthParameter_c"
INACTIVE_CLASS = "sgEntHandle"
RADIUS_KIND = 3
VALUE_CLASSES = frozenset((ARC_HANDLE, RADIAL_CLASS, LENGTH_CLASS, "moNodeName_c", INACTIVE_CLASS))
VALUE_OBJECTS = 2 * 6


@dataclass(frozen=True)
class RadialDriver:
    arc: AnnularArc
    name: str

    def __post_init__(self):
        if type(self.arc) is not AnnularArc:
            raise TypeError("a radius driver requires its actual circular member")
        if (type(self.name) is not str or len(self.name) > 255 or not self.name.strip()
                or any(char in self.name for char in "\0@\t\r\n")):
            raise ValueError("the radius driver requires one native parameter label")
        self.name.encode("utf-16-le")


def make_parameter(driver, radius_m):
    parameter = ArchiveNode(RuntimeClass(LENGTH_CLASS, 1), {})
    InitNodeMut(parameter, driver.name)
    parameter.FieldsValue.update({"f0c": 0, "f48": None, "f58": radius_m, "f68": 0})
    return parameter


def parameter_fields(parameter):
    fields = parameter.FieldsValue
    name = ArchiveNode.RequireNode(fields["f18"])
    return EncodeString(name.FieldsValue["f08"]), (
        pack("<iIiI", fields["f0c"], fields["f28"], fields["f08"], fields["f2c"])
        + EncodeString(fields["f20"])
        + EncodeNull()
        + pack("<dB", fields["f58"], fields["f68"])
    )


def write_radius(writer, arc_slot, persistent_id, parameter):
    writer.begin_object(RADIAL_CLASS, 1)
    WriteDimBase(writer, persistent_id, RADIUS_KIND, parameter)
    writer.u16(0)
    writer.begin_object(ARC_HANDLE, 1)
    writer.raw(pack("<H2i", arc_slot, -1, 0))
    writer.begin_object(INACTIVE_CLASS, 1)
    writer.raw(pack("<H3i", 0x777F, -2, -1, 0))
    writer.raw(pack("<2i3d", 0, 0, 1.0, 0.0, 0.0))


def require_compact_capacity(writer, classes, new_objects):
    existing = [value for name, value in writer.classes.items() if name in classes]
    new_classes = len(classes) - len(existing)
    if (not 1 <= writer.next_index <= KBigObjectTag - new_objects - new_classes
            or len(set(existing)) != len(existing)
            or any(not 1 <= value < writer.next_index for value in existing)):
        raise ValueError("the annular value group requires a valid compact archive allocation")


def write_annular_sketch_values(writer, generation, geometry, drivers, allocator):
    """Write geometry followed by its G1 values in the same archive namespace."""
    if generation != KConfigGen or type(geometry) is not AnnularGeometry:
        raise ValueError("expected ordinary version-19000 annular sketch values")
    if type(drivers) is not tuple or len(drivers) != 2 or any(type(row) is not RadialDriver for row in drivers):
        raise ValueError("expected exactly two annular radius drivers")
    if any(driver.arc is not arc for driver, arc in zip(drivers, geometry.arcs, strict=True)):
        raise ValueError("radius drivers must target the actual outer and inner geometry members")
    if len({driver.name for driver in drivers}) != len(drivers):
        raise ValueError("the radial parameters require distinct local names")
    if type(allocator) is not PersistentIds:
        raise TypeError("radial dimension objects require the enclosing persistent allocator")
    require_compact_capacity(writer, VALUE_CLASSES, VALUE_OBJECTS)
    next_id = allocator.NextValue + 1
    while next_id in allocator.ReservedSet:
        next_id += 1
    if next_id >= 0x7FFFFFFF:
        raise ValueError("the annular value group requires two persistent identities")
    authored = (geometry.outer_radius_m, geometry.inner_radius_m)
    nodes = []
    for driver, radius in zip(drivers, authored, strict=True):
        value = driver.arc.radius_m
        if value < 1e-14 or not isclose(value, radius, rel_tol=1e-14, abs_tol=0.0):
            raise ValueError("radius cannot be resolved from its owned seam")
        nodes.append(ArchiveNode(RuntimeClass(RADIAL_CLASS, 1), {
            "arc_owner": driver.arc, "f28": make_parameter(driver, value),
        }))
    parameters = [parameter_fields(node.FieldsValue["f28"]) for node in nodes]
    identities = [allocator.AllocateMut(node, "f50") for node in nodes]

    write_annular_geometry(writer, generation, geometry)
    writer.u16(len(nodes))
    for slot, (identity, parameter) in enumerate(zip(identities, parameters, strict=True)):
        write_radius(writer, slot, identity, parameter)
    return tuple(nodes)
