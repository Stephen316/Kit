"""Generate the proven bounded owner records of an ordinary annular Boss."""

from dataclasses import dataclass
from struct import pack

from BlindDepth import DepthFields, WriteDepthMut
from BossOpen import KBossClass
from ContourChains import PROFILE_CLASS
from Display.EndOwner import KBlindEndClass
from RadialValues import require_compact_capacity
from ResolvedFolders import KNameClass, WriteFolderName
from SketchGeometry import AnnularGeometry
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
from convert.adapters.solidworks.Config.RootLayout import KConfigGen
from convert.adapters.solidworks.Container.Archive import EncodeNull, EncodeString, KBigObjectTag

ATOM_CLASS = "moAtom_c"
PARAM_CLASS = "moLengthParameter_c"
ORDINARY_BOSS_NODE_FLAGS = 0x40000140


@dataclass(frozen=True)
class AnnularBossIntent:
    sketch: AnnularGeometry
    profile: ArchiveNode
    contours: tuple
    output_atom: ArchiveNode
    name: str
    feature_id: int
    depth_name: str
    depth_mm: float
    direction: int = 0

    def __post_init__(self):
        self.validate()

    def validate(self):
        if (type(self.sketch) is not AnnularGeometry or type(self.profile) is not ArchiveNode
                or self.profile.ClassValue != RuntimeClass(PROFILE_CLASS, 1)
                or self.profile.FieldsValue.get("pd_f80") is not self.sketch):
            raise ValueError("the Boss requires its actual profile and sketch")
        if (type(self.contours) is not tuple or len(self.contours) != 2
                or self.contours[0] is not self.sketch.arcs[1] or self.contours[1] is not self.sketch.arcs[0]):
            raise ValueError("the Boss requires the actual inner then outer profile contours")
        profile_id = self.profile.FieldsValue.get("f08")
        if (type(self.feature_id) is not int or not 0 < self.feature_id <= 0x7FFFFFFF
                or type(profile_id) is not int or not 0 < profile_id <= 0x7FFFFFFF or self.feature_id == profile_id):
            raise ValueError("the Boss requires its own distinct persistent feature identity")
        if type(self.output_atom) is not ArchiveNode or self.output_atom.ClassValue != RuntimeClass(ATOM_CLASS, 1):
            raise ValueError("the Boss requires a configured output atom")
        fields = self.output_atom.FieldsValue
        atom_id = fields.get("f140")
        if (fields.get("f130") != self.feature_id or fields.get("f12c") != self.feature_id
                or fields.get("body_kind") != 0 or type(atom_id) is not int or not 0 < atom_id <= 0x7FFFFFFF):
            raise ValueError("the configured solid output must belong to this Boss")
        if type(self.direction) is not int or self.direction != 0:
            raise ValueError("the bounded annular Boss requires a forward single blind end")
        if type(self.name) is not str or not self.name.strip() or "\0" in self.name:
            raise ValueError("the Boss requires an authored feature name")
        if (type(self.depth_name) is not str or not self.depth_name.strip()
                or any(char in self.depth_name for char in "\0@\t\r\n")):
            raise ValueError("the Boss requires one local depth name")
        EncodeString(self.name)
        DepthFields(self.depth_name, self.depth_mm)


def require_intent(generation, intent):
    if generation != KConfigGen or type(intent) is not AnnularBossIntent:
        raise ValueError("expected an ordinary version-19000 annular Boss")
    intent.validate()


def require_alias(writer, index, class_name):
    if (type(index) is not int or not 0 < index < min(writer.next_index, KBigObjectTag)
            or writer.objects.get(index) != class_name
            or sum(name == class_name for name in writer.objects.values()) != 1):
        raise ValueError(f"expected the caller's unique allocated {class_name} alias")


def write_boss_profile_prefix(writer, generation, intent, profile, profile_object):
    require_intent(generation, intent)
    if profile is not intent.profile:
        raise ValueError("extrusion does not own the referenced profile node")
    require_alias(writer, profile_object, PROFILE_CLASS)
    if KBossClass in writer.classes or KNameClass not in writer.classes:
        raise ValueError("expected first extrusion class and the existing node name class")
    require_compact_capacity(writer, {KBossClass, KNameClass}, 2)

    writer.begin_object(KBossClass, 1)
    WriteFolderName(writer, EncodeString(intent.name), intent.feature_id, Flags=ORDINARY_BOSS_NODE_FLAGS)
    writer.u16(1)
    writer.ReferenceObject(profile_object, PROFILE_CLASS)
    writer.i32(0)


def write_output_roster(writer, generation, intent, atom, atom_object):
    require_intent(generation, intent)
    if atom is not intent.output_atom:
        raise ValueError("extrusion does not own the configured output atom node")
    require_alias(writer, atom_object, ATOM_CLASS)

    writer.raw(pack("<iH", 1, 1))
    writer.ReferenceObject(atom_object, ATOM_CLASS)
    writer.i32(0)
    writer.raw(EncodeNull())
    writer.raw(pack("<5i", 1, atom.FieldsValue["f140"], 3, 0, 1))


def write_blind_end_prefix(writer, generation, intent):
    require_intent(generation, intent)
    if KBlindEndClass in writer.classes:
        raise ValueError("expected the first annular blind end class definition")
    require_compact_capacity(writer, {KBlindEndClass}, 1)
    writer.begin_object(KBlindEndClass, 1)
    writer.raw(pack("<H3iH2i", 0, 1, 0, intent.direction, 0, 0, 0))


def write_blind_depth_parameter(writer, generation, intent):
    require_intent(generation, intent)
    classes = {PARAM_CLASS, KNameClass}
    if not classes <= writer.classes.keys():
        raise ValueError("blind depth requires its enclosing length and name classes")
    require_compact_capacity(writer, classes, 2)
    WriteDepthMut(writer, *DepthFields(intent.depth_name, intent.depth_mm))
