"""Write model-owned annular profile and sketch framing around the generated geometry."""

from dataclasses import dataclass
from struct import pack

from BossBase import FeatureInstant, FeatureRelease, write_inherited_feature
from ContourChains import PROFILE_CLASS, write_annular_contour_chains
from EmptyContourCaches import write_empty_profile_caches, write_empty_sketch_regions
from LocalComponent import KPartClass, WriteLocalComponent
from OriginSketch import KSketchClass
from PrincipalPlaneView import KPrincipalFrames
from RadialPresentation import write_sketch_through_radial
from RadialValues import require_compact_capacity
from ResolvedFolders import KNameClass, WriteFolderName
from ResolvedOrigin import KPlaneRef
from ResolvedPrincipal import KPlaneClass, KUnitPose
from SketchGeometry import AnnularGeometry
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
from convert.adapters.solidworks.Config.RootLayout import KConfigGen
from convert.adapters.solidworks.Container.Archive import EncodeString


@dataclass(frozen=True)
class ProfileSave:
    profile: ArchiveNode
    name: str
    creation_release: FeatureRelease
    last_update_version: tuple[int, int]
    update_stamp: int
    feature_time: FeatureInstant
    regeneration_seconds: float
    visible: bool


@dataclass(frozen=True)
class PrincipalSupport:
    profile: ArchiveNode
    datum: ArchiveNode
    part: ArchiveNode
    reference_time: int
    profile_access: int


def profile_geometry(profile):
    if type(profile) is not ArchiveNode or profile.ClassValue != RuntimeClass(PROFILE_CLASS, 1):
        raise ValueError("ordinary framing requires the actual profile object")
    return profile.FieldsValue.get("pd_f80")


def write_profile_open(writer, generation, profile, origin_sketch, save):
    if (generation != KConfigGen or type(save) is not ProfileSave or save.profile is not profile
            or type(profile_geometry(profile)) is not AnnularGeometry):
        raise ValueError("profile opening requires its actual ordinary sketch and saved feature state")
    if (save.visible is not True or type(save.name) is not str or not save.name.strip() or "\0" in save.name
            or type(profile.FieldsValue.get("f08")) is not int or not 0 < profile.FieldsValue["f08"] <= 0x7FFFFFFF):
        raise ValueError("ordinary profile opening requires visible local name and persistent identity")
    if (writer.objects.get(origin_sketch) != KSketchClass or KSketchClass not in writer.classes
            or KNameClass not in writer.classes or PROFILE_CLASS in writer.classes):
        raise ValueError("profile opening needs the actual preceding Origin and inherited sketch class")
    require_compact_capacity(writer, {PROFILE_CLASS, KNameClass, KSketchClass}, 3)
    writer.begin_object(PROFILE_CLASS, 1)
    profile_object = writer.next_index - 1
    WriteFolderName(writer, EncodeString(save.name), profile.FieldsValue["f08"])
    writer.raw(pack("<Hi", 0, 0))
    write_inherited_feature(writer, generation, save)
    writer.raw(pack("<2iHi", 0, 0, 0, 0))
    writer.begin_object(KSketchClass, 1)
    return profile_object, writer.next_index - 1


def write_circular_sketch_environment(writer, generation, point_count, arc_count):
    """File empty sketch managers and allocations for a newly authored circular arrangement."""
    if (generation != KConfigGen or type(point_count) is not int or type(arc_count) is not int
            or not 1 <= arc_count < point_count <= 0xFFFF or point_count > arc_count * 2):
        raise ValueError("ordinary circular framing requires actual circle and point counts")
    next_member = arc_count + 1
    writer.raw(pack("<7H2Hi15i4H", *(0,) * 7, 2, 1, next_member, point_count + 1, 1, next_member,
                    *(1,) * 10, 0, 1, *(0,) * 4))
    writer.string("")
    writer.raw(pack("<hf3i3dI2i2H5i", -1, -1.0, -1, 1, -1, 0.0, 0.0, 0.0, next_member, 1, 0, *(0,) * 7))


def write_profile_support(writer, generation, profile, support, part_object, datum_object):
    if (generation != KConfigGen or type(support) is not PrincipalSupport or support.profile is not profile
            or profile.FieldsValue.get("owner") is not support.part or profile.FieldsValue.get("datum") is not support.datum
            or support.part.ClassValue != RuntimeClass(KPartClass, 1)
            or support.datum.ClassValue != RuntimeClass(KPlaneClass, 1)
            or writer.objects.get(part_object) != KPartClass or writer.objects.get(datum_object) != KPlaneClass):
        raise ValueError("profile support requires the actual part and principal datum")
    datum_id = support.datum.FieldsValue.get("f08")
    if (type(datum_id) is not int or datum_id not in (2, 3, 4)
            or type(support.reference_time) is not int or not 0 <= support.reference_time <= 0xFFFFFFFF
            or type(support.profile_access) is not int or not 0 <= support.profile_access <= 0xFFFFFFFF):
        raise ValueError("principal support requires its own reference clock and profile access stamp")
    if KPlaneRef not in writer.classes:
        raise ValueError("profile support requires the already allocated unit-plane class")
    frame = KPrincipalFrames[datum_id - 2]
    writer.u16(0)
    writer.begin_object(KPlaneRef, 1)
    reference = writer.next_index - 1
    WriteLocalComponent(writer, generation, part_object)
    writer.raw(pack("<iIHiB", datum_id, support.reference_time, 0, 5 - datum_id, int(frame.Basis is not None)))
    if frame.Basis is not None:
        writer.raw(pack("<9d", *frame.Basis))
    writer.raw(pack("<4dB3HiiI4Hi", *KUnitPose, 0, 0, 4, 0, -1, 0, support.profile_access, 1, 0, 0, 0, 0))
    return reference


def write_annular_profile(writer, generation, intent, origin_sketch, save, support, part_object, datum_object,
                          drivers, allocator, constraint, labels, radial_draft, caches):
    geometry = profile_geometry(intent.profile)
    profile, sketch = write_profile_open(writer, generation, intent.profile, origin_sketch, save)
    write_sketch_through_radial(writer, generation, geometry, sketch, drivers, allocator, constraint, labels, radial_draft)
    write_circular_sketch_environment(writer, generation, len(geometry.points), len(geometry.arcs))
    write_empty_sketch_regions(writer, generation, geometry, sketch, caches)
    write_annular_contour_chains(writer, generation, intent.profile, profile, geometry, intent.contours)
    write_empty_profile_caches(writer, generation, geometry, intent.profile, profile, caches)
    write_profile_support(writer, generation, intent.profile, support, part_object, datum_object)
    return profile, sketch
