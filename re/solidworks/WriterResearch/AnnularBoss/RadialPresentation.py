"""Generate ordinary U1 radial parents from owned drivers and presentation inputs."""

from dataclasses import dataclass
from math import isfinite, sqrt
from struct import calcsize, pack

from Display.Opening import EncodeDisplayOpen
from DisplayBaseFields import EncodeBaseEndFields, EncodeBaseOptFields, KOverrideLabels
from DisplayBaseHead import EncodeBaseHeadFields
from DisplayCache import EncodeDistanceCache, KAuthoredMask
from DisplayFavorite import EncodeFavoriteFields, KFavoriteClass
from DisplayMasks import DisplayPrefs
from DisplayStyle import (
    EncodeDefaultStyle, KDefaultDisplayGeometry, KDefaultTextTail, KDisplayGeometryFormat,
    KInlineTextTailFormat, KTextPositionFormat,
)
from FixedCentre import DISPLAY_HANDLE, bind_radial_display_handle, write_fixed_centre_sketch, write_radial_display_handle
from OriginSketch import KObjectList, KSketchClass
from PartArchive import PartArchiveWriter
from RadialValues import require_compact_capacity
from SketchGeometry import AnnularGeometry
from convert.adapters.solidworks.Archive.Construction.Nodes.PersistentIds import PersistentIds
from convert.adapters.solidworks.Config.RootLayout import KConfigGen
from convert.adapters.solidworks.Container.Archive import EncodeNull, EncodeString, KBigObjectTag

RADIAL_DISPLAY = "moDisplayRadialDim_c"
SKETCH_VIEW = 200
SOLVED_DIMENSION_COLOR = 4
ZERO = (0.0, 0.0, 0.0)


@dataclass(frozen=True)
class RadialLabel:
    geometry: object
    value: object
    text_local: tuple[float, float, float]
    selected_leader: int


@dataclass(frozen=True)
class RadialDraft:
    preferences: DisplayPrefs
    alignment: tuple[int, int]
    standard: int
    extend_leader: bool
    split_dual: bool
    arrowhead: int
    precision: int
    alternate_precision: int
    solid_style: bool


@dataclass(frozen=True)
class AnnularLabelIntent:
    arc: object
    text_local: tuple[float, float, float]
    selected_leader: int


def radial_placement(center, text, length, *, diameter):
    """Use the witnessed source-model plane projection, with saved-rounding limits."""
    if (type(text) is not tuple or len(text) != 3 or type(center) is not tuple or len(center) != 2
            or any(type(value) is not float or not isfinite(value) for value in (*center, *text))
            or type(length) is not float or not isfinite(length) or length <= 1e-8 or type(diameter) is not bool):
        raise ValueError("radial placement requires a finite active driver and three coordinates")
    dx, dy = text[0] - center[0], text[1] - center[1]
    square = dx * dx + dy * dy
    center_square = center[0] * center[0] + center[1] * center[1]
    if not isfinite(square) or not isfinite(center_square):
        raise ValueError("radial placement distances are outside the finite domain")
    distance = sqrt(square)
    if max(abs(dx), abs(dy)) < 1e-8:
        direction = (1.0, 0.0, 0.0)
    else:
        if square < 1e-17:
            raise ValueError("radial leader is outside the native direction domain")
        reciprocal = 1.0 / distance
        direction = (dx * reciprocal, dy * reciprocal, 0.0)
    radius = length / 2 if diameter else length
    center_norm = sqrt(center_square) if max(map(abs, center)) >= 1e-8 else length
    return direction, distance * (1.0 / radius), distance - radius, center_norm


def presentation_fields(center, local_text, world_text, length, draft, selected_leader, *, diameter):
    """Prepare the typed parent body portions that surround its separately owned handle."""
    if (type(draft) is not RadialDraft or type(draft.preferences) is not DisplayPrefs
            or (draft.arrowhead, draft.precision, draft.alternate_precision, draft.standard) != (1, 2, 2, 0)
            or type(draft.solid_style) is not bool or not draft.solid_style):
        raise ValueError("expected the measured ordinary radial drafting state")
    if type(selected_leader) is not int or not -(1 << 31) <= selected_leader < (1 << 31):
        raise ValueError("radial presentation requires an explicit selected leader")
    direction, ratio, setback, center_norm = radial_placement(center, local_text, length, diameter=diameter)
    center_xyz = (*center, 0.0)
    inline_text = (pack(KDisplayGeometryFormat, *KDefaultDisplayGeometry) + EncodeString("")
                   + pack(KTextPositionFormat, *world_text, 17 if diameter else 20) + EncodeNull()
                   + pack(KInlineTextTailFormat, *KDefaultTextTail) + pack("<i", 1))
    names = EncodeString("<MOD-DIAM>" if diameter else "R") + EncodeString("") * 3
    placement = (pack("<3H", draft.arrowhead, draft.arrowhead, 0) + names
                 + pack("<22di7H3d", *direction, ratio, setback, length, -1.0,
                        *center_xyz, *ZERO, *center_xyz, *ZERO, *ZERO, 0, 0, 0, 0,
                        SOLVED_DIMENSION_COLOR, draft.precision, draft.alternate_precision, 2, *direction))
    # fad0 is a reference-distance scalar, while the independent dynamic array carries the driving length.
    scalar_at = calcsize("<2H2d2i2HI2i") + len(EncodeString("")) + calcsize("<2Hi")
    common_cache = EncodeDistanceCache(length, KAuthoredMask)
    cache = common_cache[:scalar_at] + pack("<d", center_norm) + common_cache[scalar_at + 8:]
    common_head = EncodeBaseHeadFields(draft.preferences, draft.alignment)
    mask_at = calcsize("<d2H")
    mask_two = int.from_bytes(common_head[mask_at:mask_at + 4], "little") | 0x200
    head = common_head[:mask_at] + pack("<I", mask_two) + common_head[mask_at + 4:]
    common_opts = EncodeBaseOptFields(draft.preferences, 4, draft.extend_leader, draft.split_dual)
    standard_at = len(EncodeString("")) * KOverrideLabels + calcsize("<2Hi")
    opts = common_opts[:standard_at] + pack("<I", draft.standard) + common_opts[standard_at + 4:-4] + pack("<i", selected_leader)
    flags = 0x380082 | (0 if diameter else 0x10) | (4 if draft.solid_style else 0)
    radial_return = pack("<i12diH", flags, *(0.0,) * 12, 0, 0) + EncodeString("") + pack("<HiHiHi", 0, 0, 0, 0, 0, 0)
    return inline_text, placement, cache, head + opts + EncodeBaseEndFields() + radial_return


def write_radial_parents(writer, generation, geometry, sketch_object, values, labels, draft):
    """Generate both radius parents in the same live map as the owned G1 values."""
    if generation != KConfigGen or type(geometry) is not AnnularGeometry:
        raise ValueError("expected an ordinary generation-19000 annular sketch")
    if (type(sketch_object) is not int or not 0 < sketch_object < min(writer.next_index, KBigObjectTag)
            or writer.objects.get(sketch_object) != KSketchClass):
        raise ValueError("radial parents require the actual allocated annular sketch")
    if sketch_object != max(index for index, name in writer.objects.items() if name == KSketchClass):
        raise ValueError("radial parents cannot reference an earlier sketch in this open owner")
    if type(labels) is not tuple or len(labels) != 2 or any(type(label) is not RadialLabel for label in labels):
        raise ValueError("radial parents require two explicit label inputs")
    if any(label.geometry is not geometry for label in labels):
        raise ValueError("radial label has a foreign sketch owner")
    bindings = [bind_radial_display_handle(geometry, values, label.value) for label in labels]
    if {binding.FieldsValue["ff8"] for binding in bindings} != {0, 1}:
        raise ValueError("radial parents must reach each of the actual drivers exactly once")
    classes = {KObjectList, RADIAL_DISPLAY, DISPLAY_HANDLE, KFavoriteClass}
    if KObjectList not in writer.classes or any(name in writer.classes for name in classes - {KObjectList}):
        raise ValueError("radial parents require the first display classes and existing list class")
    require_compact_capacity(writer, classes, 7)
    prepared = []
    for label in labels:
        length = label.value.FieldsValue["f28"].FieldsValue["f58"]
        prepared.append(presentation_fields(tuple(map(float, geometry.center_m)), label.text_local, label.text_local, length,
                                            draft, label.selected_leader, diameter=False))
    writer.begin_object(KObjectList, 1)
    owner = writer.next_index - 1
    writer.u16(len(labels))
    for visual_slot, (label, (inline, place, cache, close)) in enumerate(zip(labels, prepared, strict=True), 10):
        writer.begin_object(RADIAL_DISPLAY, 1)
        writer.raw(EncodeDisplayOpen(generation, SKETCH_VIEW, visual_slot))
        writer.raw(EncodeDefaultStyle())
        writer.raw(inline)
        write_radial_display_handle(writer, generation, geometry, sketch_object, geometry, values, label.value)
        writer.raw(place + cache)
        writer.begin_object(KFavoriteClass, 1)
        writer.raw(EncodeFavoriteFields() + close)
    return owner


def write_sketch_through_radial(writer, generation, geometry, sketch_object, drivers, allocator, constraint, intents, draft):
    """Compose the point-count through U1 close without inventing the sketch envelopes."""
    if (type(geometry) is not AnnularGeometry or type(allocator) is not PersistentIds
            or type(intents) is not tuple or len(intents) != 2
            or any(type(intent) is not AnnularLabelIntent for intent in intents)
            or {id(intent.arc) for intent in intents} != {id(arc) for arc in geometry.arcs}):
        raise ValueError("radial text inputs must reference both actual annular members")
    scratch = PartArchiveWriter()
    scratch.SetNextIndex(writer.next_index)
    scratch.classes.update(writer.classes)
    scratch.objects.update(writer.objects)
    allocated = PersistentIds(allocator.CounterValue, tuple(sorted(allocator.ReservedSet)))
    values = write_fixed_centre_sketch(scratch, generation, geometry, drivers, allocated, constraint)
    labels = tuple(RadialLabel(geometry, next(value for value in values if value.FieldsValue["arc_owner"] is label.arc),
                               label.text_local, label.selected_leader) for label in intents)
    owner = write_radial_parents(scratch, generation, geometry, sketch_object, values, labels, draft)
    writer.raw(scratch.build())
    writer.SetNextIndex(scratch.next_index)
    writer.classes.update(scratch.classes)
    writer.objects.update(scratch.objects)
    allocator.CounterValue = allocated.CounterValue
    allocator.Allocations.update(allocated.Allocations)
    return values, owner
