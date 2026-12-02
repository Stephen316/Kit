from dataclasses import dataclass as Dataclass
from math import isclose as IsClose
from struct import pack as PackFields

from AuthoredProfile import KSketchClass
from BlindDepth import DepthFields
from OriginProxy import KPointBackup
from OriginSketch import KPointHandle
from PartArchive import PartArchiveWriter
from ResolvedFolders import KNameClass
from SketchDimBase import WriteDimBase
from convert.adapters.solidworks.Container.Archive import KBigObjectTag, EncodeNull
from convert.adapters.solidworks.Container.ArchiveCheck import RequireArch

KDistanceClass = "sgPntPntDist"
KLengthClass = "moLengthParameter_c"
KDrivingNames = ("width_mm", "height_mm")


# both driving dimensions keep their own identity, local name and system length
@Dataclass(frozen=True, slots=True)
class RectangleLength:
    Name: str
    Identity: int
    Millimetres: float
    PointSlots: tuple[int, int]


# the source operands determine the emitted edge while the scalar checks its actual extent
def RequireLengthSlots(
    Corners: tuple[tuple[float, float], ...], Length: RectangleLength
) -> tuple[int, int]:
    RequireArch(len(Corners), 4, "four corners for local driving length")
    RequireArch(Corners[0], (0.0, 0.0), "measured anchored rectangle")
    Slots = Length.PointSlots
    RequireArch(
        type(Slots) is tuple
        and len(Slots) == 2
        and all(type(Slot) is int for Slot in Slots)
        and Slots in ((0, 2), (0, 3)),
        True,
        "ordered local dimension operands require the anchor and incident edge",
    )
    XValue, YValue = Corners[Slots[1]]
    RequireArch(
        (XValue == 0) != (YValue == 0)
        and IsClose(
            abs(XValue + YValue),
            Length.Millimetres / 1000.0,
            rel_tol=0.0,
            abs_tol=1e-15,
        ),
        True,
        "owned local edge matches the driving length",
    )
    return Slots


# the named scalar remains owned by its distance while both operands allocate new handles
def WriteRectLength(
    Writer: PartArchiveWriter,
    Identity: int,
    Name: bytes,
    Value: bytes,
    Slots: tuple[int, int],
) -> int:
    Writer.BeginObject(KDistanceClass, 1)
    ObjectIndex = Writer.next_index - 1
    WriteDimBase(Writer, Identity, 1, (Name, Value))
    Writer.u16(0)
    for Slot in Slots:
        Writer.BeginObject(KPointHandle, 1)
        Writer.raw(PackFields("<H2i", Slot, -1, 0))
    Writer.raw(PackFields("<4H", 1, 1, 1, 0))
    Writer.raw(EncodeNull())
    Writer.raw(PackFields("<3d", 0.0, 0.0, 0.0))
    return ObjectIndex


# the ordinary inline sketch owns two independently editable distances and no other geometry
def WriteRectDims(
    Writer: PartArchiveWriter,
    Generation: int,
    Sketch: int,
    Corners: tuple[tuple[float, float], ...],
    Lengths: tuple[RectangleLength, RectangleLength],
) -> tuple[int, int]:
    RequireArch(Generation, 19000, "ordinary rectangle dimension generation")
    RequireArch(
        Writer.objects.get(Sketch) == KSketchClass
        and Writer.next_index == Sketch + 20
        and Writer.objects.get(Writer.next_index - 1) == KPointBackup
        and all(
            0 < Writer.classes.get(Name, 0) < Writer.next_index
            for Name in (KNameClass, KPointHandle)
        )
        and all(Name not in Writer.classes for Name in (KDistanceClass, KLengthClass))
        and Writer.next_index <= KBigObjectTag - 12,
        True,
        "first pair of owned sketch dimensions",
    )
    Width, Height = Lengths
    RequireArch(
        (Width.Name, Height.Name), KDrivingNames, "ordinary driving dimension roles"
    )
    RequireArch(
        all(
            type(Length.Identity) is int and 0 < Length.Identity <= 0x7FFFFFFF
            for Length in Lengths
        )
        and Width.Identity != Height.Identity,
        True,
        "distinct allocated dimension identities",
    )
    WidthName, WidthValue = DepthFields(Width.Name, Width.Millimetres)
    HeightName, HeightValue = DepthFields(Height.Name, Height.Millimetres)
    WidthSlots = RequireLengthSlots(Corners, Width)
    HeightSlots = RequireLengthSlots(Corners, Height)
    RequireArch(WidthSlots != HeightSlots, True, "distinct width and height edges")
    Writer.raw(PackFields("<11i2H", *(0,) * 12, len(Lengths)))
    return (
        WriteRectLength(Writer, Width.Identity, WidthName, WidthValue, WidthSlots),
        WriteRectLength(Writer, Height.Identity, HeightName, HeightValue, HeightSlots),
    )
