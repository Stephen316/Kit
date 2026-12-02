"""Generate the bounded d5c0 contour chain collection of an annular profile."""

from struct import pack

from RadialValues import require_compact_capacity
from RectangleSupport import KChainClass, KChainFields
from SketchGeometry import AnnularGeometry
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
from convert.adapters.solidworks.Config.RootLayout import KConfigGen
from convert.adapters.solidworks.Container.Archive import EncodeNull, KBigObjectTag

PROFILE_CLASS = "moProfileFeature_c"


def write_circular_chain(writer, arc_slot, member_id):
    writer.begin_object(KChainClass, 1)
    writer.raw(pack("<HIHI6i", 1, member_id, 1, arc_slot, *KChainFields))
    writer.string("")
    writer.raw(pack("<H2I", 0, 0xFFFFFFFF, 0))
    writer.raw(EncodeNull())
    writer.raw(EncodeNull())
    writer.raw(pack("<3i", 0, 0, 0))


def write_annular_contour_chains(writer, generation, profile, profile_slot, sketch, nested_chain):
    """Write the D19 branch, with the nested hole followed by its outer boundary."""
    if generation != KConfigGen or type(sketch) is not AnnularGeometry:
        raise ValueError("expected an ordinary version-19000 annular sketch")
    if (type(profile) is not ArchiveNode or profile.ClassValue != RuntimeClass(PROFILE_CLASS, 1)
            or profile.FieldsValue.get("pd_f80") is not sketch
            or type(profile_slot) is not int or not 0 < profile_slot < min(writer.next_index, KBigObjectTag)
            or writer.objects.get(profile_slot) != PROFILE_CLASS):
        raise ValueError("d5c0 requires its allocated profile and its actual sketch")
    if (type(nested_chain) is not tuple or len(nested_chain) != 2
            or nested_chain[0] is not sketch.arcs[1] or nested_chain[1] is not sketch.arcs[0]):
        raise ValueError("annular contour must bind the actual inner and outer members in that order")
    outer, inner = sketch.arcs
    if inner.center is not outer.center or not 0 < inner.radius_m < outer.radius_m:
        raise ValueError("annular contour does not enclose a distinct concentric hole")
    require_compact_capacity(writer, {KChainClass}, len(nested_chain))

    slots = {arc: slot for slot, arc in enumerate(sketch.arcs)}
    writer.raw(pack("<Ii", len(nested_chain), len(nested_chain)))
    for arc in nested_chain:
        slot = slots[arc]
        write_circular_chain(writer, slot, slot + 1)
