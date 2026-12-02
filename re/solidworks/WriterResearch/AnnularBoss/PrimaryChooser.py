"""Generate the annular primary chooser through its owned face roster."""

from dataclasses import dataclass
from math import isfinite, sqrt
from struct import pack

from BlindBossRecords import ATOM_CLASS, KBossClass, require_alias, require_intent
from BossChoice import BeginChoiceFace, KCentreClass, KChooserClass, KFaceClass
from ChooserAliases import (
    AllocatedSurface, ChooserFileBinding, SelectedWallFace, write_empty_secondary_chooser,
    write_existing_file_surface, write_repeated_faces,
)
from CmgrExternal import ExternalFile, RequireExtState, WriteExtRecord
from RadialValues import require_compact_capacity
from RectangleTrim import KReferenceClass
from convert.adapters.solidworks.Container.Archive import EncodeString
from convert.adapters.solidworks.Container.Cmgr import KExtObjectClass, KStringHandleClass
from convert.adapters.solidworks.Resolved.FaceIdentity import KCapClass, KEdgeClass


@dataclass(frozen=True, eq=False)
class HistoricalDocument:
    title: str
    configuration: str
    saved_time: int


@dataclass(frozen=True)
class HistoricalContext:
    document: HistoricalDocument
    boss: object
    atom: object
    feature_time: int


@dataclass(frozen=True)
class BodyEnclosure:
    atom: object
    low: tuple[float, float, float]
    high: tuple[float, float, float]


@dataclass(frozen=True)
class CompanionSelection:
    boss: object
    atom: object
    primary_rows: tuple[SelectedWallFace, ...]


def enclosure_centre(enclosure):
    if (type(enclosure) is not BodyEnclosure or any(type(point) is not tuple or len(point) != 3
            or any(type(value) is not float or not isfinite(value) for value in point)
            for point in (enclosure.low, enclosure.high))):
        raise ValueError("chooser enclosure requires finite three-axis extrema")
    if any(low >= high for low, high in zip(enclosure.low, enclosure.high, strict=True)):
        raise ValueError("chooser enclosure requires a nondegenerate solid")
    axes = tuple(zip(enclosure.low, enclosure.high, strict=True))
    center = tuple((low + high) * 0.5 for low, high in axes)
    dx, dy, dz = (high - low for low, high in axes)
    diameter = sqrt(dx * dx + dy * dy + dz * dz)
    if not all(map(isfinite, (*center, diameter))) or diameter <= 0:
        raise ValueError("unrepresentable chooser enclosure")
    return center, diameter


def historical_state(intent, document, context):
    if (type(document) is not HistoricalDocument or type(context) is not HistoricalContext
            or context.document is not document or context.boss is not intent or context.atom is not intent.output_atom):
        raise ValueError("historical file requires the actual document, Boss and output body")
    if (type(document.title) is not str or type(document.configuration) is not str
            or type(document.saved_time) is not int or type(context.feature_time) is not int
            or not 0 <= context.feature_time < 0xFFFFFFFF):
        raise ValueError("historical document fields and feature reference clock are required")
    state = ExternalFile("", document.title, document.saved_time, 0, document.configuration)
    RequireExtState(state, False)
    EncodeString(state.Title)
    EncodeString(state.ConfigName)
    return state


def surface_occurrence(intent, occurrence):
    for slot, member in enumerate(intent.sketch.arcs, 1):
        if occurrence is member:
            return KEdgeClass, slot
    if type(occurrence) is str and occurrence in ("start", "end"):
        return KCapClass, int(occurrence == "end")
    raise ValueError("primary selection must reach an actual wall or cap of this output")


def write_first_surface(writer, generation, intent, document, context, occurrence):
    """Materialize the first surface and its nested standalone historical file."""
    require_intent(generation, intent)
    state = historical_state(intent, document, context)
    name, mark = surface_occurrence(intent, occurrence)
    fresh = {KReferenceClass, KExtObjectClass, KStringHandleClass}
    if not fresh.isdisjoint(writer.classes):
        raise ValueError("first primary surface requires fresh file and reference classes")
    require_compact_capacity(writer, fresh | {name}, 5)
    writer.begin_object(name, 1)
    surface = AllocatedSurface(intent, intent.output_atom, name, occurrence, writer.next_index - 1)
    writer.u16(0)
    writer.begin_object(KReferenceClass, 1)
    file = ChooserFileBinding(intent, intent.output_atom, writer.next_index + 1, context.feature_time)
    WriteExtRecord(writer, generation, state, SelfReference=False, ModifiedTime=0)
    writer.raw(pack("<iIi", intent.feature_id, context.feature_time, mark))
    if name == KCapClass:
        writer.i32(0)
    return surface, file


def write_primary_faces(writer, generation, intent, boss_object, atom, atom_object, document, context, selections):
    """Open a one-body chooser and allocate both face rows; leave its bounding tail pending."""
    require_intent(generation, intent)
    require_alias(writer, boss_object, KBossClass)
    require_alias(writer, atom_object, ATOM_CLASS)
    if atom is not intent.output_atom:
        raise ValueError("primary chooser requires the actual configured output body")
    historical_state(intent, document, context)
    if type(selections) is not tuple or len(selections) != len(intent.contours):
        raise ValueError("primary chooser requires one ordered face per actual contour")
    for row, arc in zip(selections, intent.contours, strict=True):
        if (type(row) is not SelectedWallFace or row.arc is not arc or type(row.slots) is not tuple
                or len(row.slots) != 5 or sum(item is None for item in row.slots) != 2
                or sum(item is arc for item in row.slots) != 1
                or {item for item in row.slots if type(item) is str} != {"start", "end"}
                or any(item is not None and item is not arc and type(item) is not str for item in row.slots)):
            raise ValueError("primary face must contain its actual wall, both caps and two explicit empty slots")
    names = {KChooserClass, KFaceClass, KReferenceClass, KExtObjectClass, KStringHandleClass, KCapClass, KEdgeClass}
    if not names.isdisjoint(writer.classes):
        raise ValueError("primary chooser requires its first body and face class definitions")
    require_compact_capacity(writer, names, 18)
    writer.raw(pack("<2H", 1, 1))
    writer.begin_object(KChooserClass, 1)
    writer.u16(len(selections))
    rows = []
    file = None
    for row in selections:
        BeginChoiceFace(writer, len(row.slots) - 2)
        surfaces = []
        for occurrence in row.slots:
            if occurrence is None:
                writer.u16(0)
                surface = None
            elif file is None:
                surface, file = write_first_surface(writer, generation, intent, document, context, occurrence)
            else:
                name, _ = surface_occurrence(intent, occurrence)
                surface = AllocatedSurface(intent, atom, name, occurrence, writer.next_index + int(name not in writer.classes))
                write_existing_file_surface(writer, generation, intent, boss_object, file, surface)
            surfaces.append(surface)
        writer.raw(pack("<5I", 0, 0, generation, 0, 0))
        rows.append(SelectedWallFace(row.arc, tuple(surfaces)))
    return tuple(rows), file


def write_primary_chooser(writer, generation, intent, boss_object, atom, atom_object, document, context,
                          selections, enclosure):
    """File the measured one-body branch from explicit exact model enclosure extents."""
    if type(enclosure) is not BodyEnclosure or enclosure.atom is not atom:
        raise ValueError("primary chooser enclosure requires the actual output body")
    center, diameter = enclosure_centre(enclosure)
    names = {KChooserClass, KFaceClass, KReferenceClass, KExtObjectClass, KStringHandleClass,
             KCapClass, KEdgeClass, KCentreClass}
    require_compact_capacity(writer, names, 19)
    faces, file = write_primary_faces(writer, generation, intent, boss_object, atom, atom_object,
                                      document, context, selections)
    write_chooser_tail(writer, boss_object, center, diameter)
    return faces, file


def write_chooser_tail(writer, boss_object, center, diameter):
    writer.raw(pack("<2H", 0, 1))
    writer.begin_object(KCentreClass, 1)
    centre_object = writer.next_index - 1
    writer.raw(pack("<i4d", 1, *center, diameter))
    writer.raw(pack("<2iHIi", 0, 0, 1, 0, 0))
    writer.ReferenceObject(boss_object, KBossClass)
    return centre_object


def write_primary_and_companion(writer, generation, intent, boss_object, atom, atom_object, document, context,
                                selections, enclosure, companion):
    """Write the observed explicit empty-secondary and present companion branch."""
    require_intent(generation, intent)
    if (type(companion) is not CompanionSelection or companion.boss is not intent or companion.atom is not atom
            or type(selections) is not tuple or type(companion.primary_rows) is not tuple
            or len(companion.primary_rows) != len(selections)
            or any(copy is not original for copy, original in zip(companion.primary_rows, selections, strict=True))):
        raise ValueError("companion must repeat the actual primary selection and output body")
    center, diameter = enclosure_centre(enclosure)
    names = {KChooserClass, KFaceClass, KReferenceClass, KExtObjectClass, KStringHandleClass,
             KCapClass, KEdgeClass, KCentreClass}
    require_compact_capacity(writer, names, 23)
    faces, file = write_primary_chooser(writer, generation, intent, boss_object, atom, atom_object, document, context,
                                       selections, enclosure)
    writer.u16(1)
    write_empty_secondary_chooser(writer, generation, intent, intent, boss_object, ())
    writer.raw(pack("<i2H", 1, 1, 1))
    writer.begin_object(KChooserClass, 1)
    chooser_object = writer.next_index - 1
    write_repeated_faces(writer, generation, intent, intent, boss_object, faces, faces)
    centre_object = write_chooser_tail(writer, boss_object, center, diameter)
    writer.u16(0)
    return faces, file, chooser_object, centre_object
