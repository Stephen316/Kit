"""Generate the confirmed empty region and derived-profile cache records."""

from dataclasses import dataclass
from struct import pack

from ContourChains import PROFILE_CLASS
from RadialValues import require_compact_capacity
from SketchGeometry import AnnularGeometry
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
from convert.adapters.solidworks.Config.RootLayout import KConfigGen

LIST_CLASS = "suObList"
SKETCH_CLASS = "sgSketch"
ORDINARY_PROFILE_BODY_TYPE = 3
PROFILE_CONTOUR_STATE = 100000


@dataclass(frozen=True)
class AnnularCacheState:
    sketch: AnnularGeometry
    regions: tuple = ()
    loops: tuple = ()
    trims: tuple = ()
    embedded_body: bytes | None = None


def require_empty(generation, sketch, state):
    if generation != KConfigGen or type(sketch) is not AnnularGeometry:
        raise ValueError("empty caches require the ordinary version-19000 annular sketch")
    if type(state) is not AnnularCacheState or state.sketch is not sketch:
        raise ValueError("empty cache state must own the actual annular sketch")
    if (state.regions, state.loops, state.trims, state.embedded_body) != ((), (), (), None):
        raise ValueError("populated region, loop, trim and body caches require a separate writer")


def write_empty_sketch_regions(writer, generation, sketch, sketch_object, state):
    """Write from sgSketch.f5d8 to the end of its ordinary resolved record."""
    require_empty(generation, sketch, state)
    if (type(sketch_object) is not int or not 0 < sketch_object < writer.next_index
            or writer.objects.get(sketch_object) != SKETCH_CLASS):
        raise ValueError("region list requires an allocated sketch")
    if LIST_CLASS not in writer.classes:
        raise ValueError("region list requires the enclosing display list class")
    require_compact_capacity(writer, {LIST_CLASS}, 1)

    writer.begin_object(LIST_CLASS, 1)
    writer.u16(len(state.regions))
    writer.u16(0)
    writer.raw(pack("<7i", 0, 0, 0, len(state.loops), 0, 0, 0))


def write_empty_profile_caches(writer, generation, sketch, profile, profile_object, state):
    """Write ca30 and f3e0/f3e8 after d5c0, before the next profile pointer."""
    require_empty(generation, sketch, state)
    if (type(profile) is not ArchiveNode or profile.ClassValue != RuntimeClass(PROFILE_CLASS, 1)
            or profile.FieldsValue.get("pd_f80") is not sketch or type(profile_object) is not int
            or not 0 < profile_object < writer.next_index
            or writer.objects.get(profile_object) != PROFILE_CLASS):
        raise ValueError("profile cache requires the allocated profile and its actual sketch")

    writer.raw(pack("<iBiHIIH", ORDINARY_PROFILE_BODY_TYPE, int(state.embedded_body is None),
                    0, 0, 0, PROFILE_CONTOUR_STATE, len(state.trims)))
