"""Generate bounded empty and repeated chooser records from owned selections."""

from dataclasses import dataclass
from struct import pack

from BlindBossRecords import KBossClass, require_alias, require_intent
from BossChoice import BeginChoiceFace, KFaceClass, WriteChoiceId
from RadialValues import require_compact_capacity
from RectangleTrim import KReferenceClass
from convert.adapters.solidworks.Container.Archive import EncodeNull, KBigObjectTag
from convert.adapters.solidworks.Container.Cmgr import KExtObjectClass
from convert.adapters.solidworks.Resolved.FaceIdentity import KCapClass, KEdgeClass


@dataclass(frozen=True, eq=False)
class AllocatedSurface:
    boss: object
    atom: object
    class_name: str
    occurrence: object
    archive_object: int


@dataclass(frozen=True)
class SelectedWallFace:
    arc: object
    slots: tuple


@dataclass(frozen=True)
class ChooserFileBinding:
    boss: object
    atom: object
    archive_object: int
    reference_time: int


def write_empty_secondary_chooser(writer, generation, intent, owner, boss_object, selections):
    """Write the explicitly empty, present f4b0 branch and its Boss backlink."""
    require_intent(generation, intent)
    if owner is not intent:
        raise ValueError("the secondary chooser requires its actual Boss owner")
    if selections != ():
        raise ValueError("populated secondary chooser requires a separate constructor")
    require_alias(writer, boss_object, KBossClass)
    writer.raw(pack("<2H", 1, len(selections)))
    writer.ReferenceObject(boss_object, KBossClass)


def write_face_alias(writer, generation, slots):
    BeginChoiceFace(writer, len(slots) - 2)
    for surface in slots:
        if surface is None:
            writer.raw(EncodeNull())
        else:
            writer.ReferenceObject(surface.archive_object, surface.class_name)
    writer.raw(pack("<5I", 0, 0, generation, 0, 0))


def write_existing_file_surface(writer, generation, intent, boss_object, file, surface):
    """Write one primary identity after its historical file has been allocated."""
    require_intent(generation, intent)
    if (type(file) is not ChooserFileBinding or file.boss is not intent or file.atom is not intent.output_atom
            or type(file.archive_object) is not int or not 0 < file.archive_object < min(writer.next_index, KBigObjectTag)
            or writer.objects.get(file.archive_object) != KExtObjectClass
            or type(file.reference_time) is not int or not 0 <= file.reference_time < 0xFFFFFFFF):
        raise ValueError("primary surface requires its already allocated historical file and reference clock")
    require_alias(writer, boss_object, KBossClass)
    if type(surface) is not AllocatedSurface or surface.boss is not intent or surface.atom is not intent.output_atom:
        raise ValueError("primary surface must belong to the actual Boss output")
    if surface.class_name == KEdgeClass and any(surface.occurrence is arc for arc in intent.contours):
        occurrence = next(slot + 1 for slot, arc in enumerate(intent.sketch.arcs) if surface.occurrence is arc)
    elif surface.class_name == KCapClass and surface.occurrence in ("start", "end"):
        occurrence = int(surface.occurrence == "end")
    else:
        raise ValueError("primary surface must select an actual annular wall or cap")
    if KReferenceClass not in writer.classes:
        raise ValueError("historical feature-reference class must already be registered")
    require_compact_capacity(writer, {surface.class_name, KReferenceClass}, 2)
    object_index = writer.next_index + int(surface.class_name not in writer.classes)
    if surface.archive_object != object_index:
        raise ValueError("planned surface identity differs from the actual allocator")
    return WriteChoiceId(writer, {
        "object_index": boss_object, "native_feature_id": intent.feature_id,
        "file_ref_object": file.archive_object,
    }, file.reference_time, surface.class_name, occurrence)


def check_wall_slots(writer, intent, wall, arc):
    if type(wall) is not SelectedWallFace or wall.arc is not arc or type(wall.slots) is not tuple:
        raise ValueError("chooser wall must select its actual ordered annular contour")
    chosen = [node for node in wall.slots if node is not None]
    if len(wall.slots) != 5 or len(chosen) != 3:
        raise ValueError("expected one wall, two end surfaces and two empty entity slots")
    for node in chosen:
        if (type(node) is not AllocatedSurface or node.boss is not intent or node.atom is not intent.output_atom
                or type(node.archive_object) is not int
                or not 0 < node.archive_object < min(writer.next_index, KBigObjectTag)
                or writer.objects.get(node.archive_object) != node.class_name):
            raise ValueError("chooser surface is not an allocated occurrence owned by the actual Boss output")
    walls = [node for node in chosen if node.class_name == KEdgeClass]
    caps = [node for node in chosen if node.class_name == KCapClass]
    if (len(walls) != 1 or walls[0].occurrence is not arc or len(caps) != 2
            or {node.occurrence for node in caps} != {"start", "end"}):
        raise ValueError("chooser must bind the actual wall and both end surface roles")
    return chosen


def write_repeated_faces(writer, generation, intent, owner, boss_object, primary, repeated):
    """Write only f4c0's face array. Primary identities must already be allocated."""
    require_intent(generation, intent)
    if owner is not intent:
        raise ValueError("the repeated chooser requires its actual Boss owner")
    require_alias(writer, boss_object, KBossClass)
    if type(primary) is not tuple or type(repeated) is not tuple or len(primary) != len(repeated) or len(primary) != 2:
        raise ValueError("two primary and two corresponding repeated wall faces are required")
    surface_objects = []
    for original, copy, arc in zip(primary, repeated, intent.contours, strict=True):
        surface_objects.extend(node.archive_object for node in check_wall_slots(writer, intent, original, arc))
        if (type(copy) is not SelectedWallFace or copy.arc is not arc or type(copy.slots) is not tuple
                or len(copy.slots) != len(original.slots)
                or any(old is not new for old, new in zip(original.slots, copy.slots, strict=True))):
            raise ValueError("repeated face must alias the exact ordered primary selection")
    if len(set(surface_objects)) != len(surface_objects):
        raise ValueError("independent primary faces require distinct allocated surface representations")
    if KFaceClass not in writer.classes:
        raise ValueError("repeated faces require their already allocated primary face class")
    require_compact_capacity(writer, {KFaceClass}, len(repeated))
    writer.u16(len(repeated))
    for face in repeated:
        write_face_alias(writer, generation, face.slots)
