# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from functools import partial as PartialValue
from struct import pack as PackBytes

from convert.adapters.solidworks.Archive.Bodies.BodyContext import BodyContext
from convert.adapters.solidworks.Archive.Bodies.BodyWriter import BodyWriter
from convert.adapters.solidworks.Archive.Bodies.Layouts.Config.Part.PartLayouts import (
    KPartLayouts,
)
from convert.adapters.solidworks.Archive.Bodies.ReadBodyMut import ReadBodyMut
from convert.adapters.solidworks.Archive.Bodies.WriteBodyMut import WriteBodyMut
from convert.adapters.solidworks.Archive.Maps.ArchiveMaps import ArchiveMaps
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
from convert.adapters.solidworks.Archive.Reading.BinaryReader import BinaryReader
from convert.adapters.solidworks.Archive.Reading.GraphReader import GraphReader
from convert.adapters.solidworks.Assembly.PlanarMates.GraphValue import RequireRecord
from convert.adapters.solidworks.Container.Archive import (
    EncodeObjectRef,
    KClassRefKind,
    KDefinitionKind,
    KObjectRefKind,
)
from convert.adapters.solidworks.Container.ArchiveCheck import RequireArch
from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor
from convert.adapters.solidworks.Container.Definition import ArchiveWriter

# the ordinary representation store owns assigned material and feature visibility independently
KVisualMember = "ThirdPtyStore/VisualStates"

# named runtime classes separate representation edges from appearance and display objects
KRootClass = "visStateKeyData_c"

# the standalone representation root has a document specific component identity
KHolderClass = "moCompHolder_c"

# feature component pointers use their own persistent identity and creation time
KFeatureClass = "moCompFeature_c"

# local component references carry no external documents in the admitted part
KUnitClass = "moUnitComponent_c"

# a representation can alias an already modeled appearance attribute
KMaterialClass = "visStateVisualPropertiesAttribute_c"

# the appearance body uses the ordinary model visual schema under its own archive class
KAppearanceClass = "moVisualProperties_c"

# identical display values share one typed object in the ordinary representation
KDisplayClass = "visStateVisualStateAttribute_c"

# standalone holders and local feature components share the measured empty reference prefix
KComponentFields = (0,) * 12 + (-1,) * 4 + (0,) * 5


# the reader and writer retain the exact object allocation for shared representation attributes
def NewObject(
    Cursor: ArchiveCursor, Writer: ArchiveWriter, Names: tuple[str, ...]
) -> str:
    TagValue, StateName, _ = Cursor.TakePointer(Names, CompactOnly=True)
    if StateName is None or TagValue.kind not in (KDefinitionKind, KClassRefKind):
        raise ValueError(
            "saved display state expected a new native representation owner"
        )
    Writer.BeginObject(StateName, 1)
    return StateName


# the appearance body uses the existing typed model scalar codecs without carrying underlying source bytes
def WriteAppearMut(
    Cursor: ArchiveCursor, Writer: ArchiveWriter, Generation: int
) -> None:
    Context = BodyContext(Generation, KPartLayouts, {}, {KAppearanceClass: (1,)})
    VisualNode = ArchiveNode(RuntimeClass(KAppearanceClass, 1), {})
    Reader = GraphReader(
        BinaryReader(Cursor.BlobValue, Cursor.Offset),
        ArchiveMaps(1),
        PartialValue(ReadBodyMut, Context),
    )
    ReadBodyMut(Context, Reader, VisualNode)
    Material = RequireRecord(VisualNode.FieldsValue.get("f20"))
    if (
        Context.UsageValue.ByteFields
        or Material.get("has80") != 0
        or Material.get("has98") != 0
        or Material.get("props") != {"n": 0, "props": []}
        or VisualNode.FieldsValue.get("has88") != 1
    ):
        raise ValueError("saved visual holder has unsupported material attachments")
    Cursor.Offset = Reader.Cursor.GetOffset()
    TypedWriter = BodyWriter(ArchiveMaps(1), Context, WriteBodyMut)
    WriteBodyMut(TypedWriter, VisualNode)
    Writer.raw(bytes(TypedWriter.OutputValue))


# an appearance can only belong to the document holder or reuse the null inherited material
def EmitMaterialMut(
    Cursor: ArchiveCursor,
    Writer: ArchiveWriter,
    Generation: int,
    Holder: bool,
    MaterialSlots: dict[int, tuple[int, bool]],
) -> None:
    TagValue, _, SourceSlot = Cursor.TakePointer((KMaterialClass,), CompactOnly=True)
    if TagValue.kind == KObjectRefKind:
        if Holder or SourceSlot not in MaterialSlots or MaterialSlots[SourceSlot][1]:
            raise ValueError("saved visual owner uses a foreign material alias")
        Writer.raw(EncodeObjectRef(MaterialSlots[SourceSlot][0]))
        return
    if TagValue.kind not in (KDefinitionKind, KClassRefKind):
        raise ValueError("saved visual owner requires a material attribute")
    GeneratedSlot = Writer.next_index + int(KMaterialClass not in Writer.classes)
    Writer.BeginObject(KMaterialClass, 1)
    RequireArch(Cursor.ReadInts("<I"), (1,), "ordinary visual material selector")
    Writer.u32(1)
    if Holder:
        _ = NewObject(Cursor, Writer, (KAppearanceClass,))
        WriteAppearMut(Cursor, Writer, Generation)
    else:
        Cursor.ReadNull()
        Writer.u16(0)
    if any(Holder == Assigned for _, Assigned in MaterialSlots.values()):
        raise ValueError("saved visual owner did not reuse its material attribute")
    MaterialSlots[SourceSlot] = (GeneratedSlot, Holder)


# visibility is source state while the remaining measured display selectors are scoped to this form
def WriteDisplayMut(
    Cursor: ArchiveCursor,
    Writer: ArchiveWriter,
    DisplaySlots: dict[int, tuple[int, int]],
) -> None:
    TagValue, _, SourceSlot = Cursor.TakePointer((KDisplayClass,), CompactOnly=True)
    if TagValue.kind == KObjectRefKind:
        if SourceSlot not in DisplaySlots:
            raise ValueError("saved visual owner uses a foreign display alias")
        Writer.raw(EncodeObjectRef(DisplaySlots[SourceSlot][0]))
        return
    if TagValue.kind not in (KDefinitionKind, KClassRefKind):
        raise ValueError("saved visual owner requires a display attribute")
    Selector, Visibility, DisplayMode, Edges, Quality = Cursor.ReadInts("<I4i")
    if (
        (Selector, DisplayMode, Edges, Quality) != (1, 6, 1, 0)
        or Visibility not in (0, 1)
        or any(Visibility == Visible for _, Visible in DisplaySlots.values())
    ):
        raise ValueError("saved visual owner has unqualified display selectors")
    DisplaySlots[SourceSlot] = (
        Writer.next_index + int(KDisplayClass not in Writer.classes),
        Visibility,
    )
    Writer.BeginObject(KDisplayClass, 1)
    Writer.raw(PackBytes("<I4i", Selector, Visibility, DisplayMode, Edges, Quality))


# the ordinary visual state remaps native appearances and visibility onto actual local feature chronology
def BuildVisual(SourceData: bytes, Generation: int, Created: dict[int, int]) -> bytes:
    if len(SourceData) > 2 * 1024 * 1024:
        raise ValueError("saved visual state exceeds the ordinary bounded record")
    Cursor = ArchiveCursor(SourceData, 0, 1, {}, {})
    Writer = ArchiveWriter()
    Representation, Count = WriteVisualTop(Cursor, Writer, Generation)
    WriteOwnersMut(Cursor, Writer, Generation, Representation, Count, Created)
    RequireArch(
        Cursor.ReadInts("<Ii"), (0, 0), "empty visual entity and representation tails"
    )
    RequireArch(Cursor.Offset, len(SourceData), "complete ordinary visual state")
    Writer.raw(PackBytes("<Ii", 0, 0))
    Result = Writer.build()
    RequireArch(Result == SourceData, True, "canonical typed saved visual state")
    return Result


# the representation graph binds each feature chronology independently of root framing
def WriteOwnersMut(
    Cursor: ArchiveCursor,
    Writer: ArchiveWriter,
    Generation: int,
    Representation: int,
    Count: int,
    Created: dict[int, int],
) -> None:
    Materials: dict[int, tuple[int, bool]] = {}
    Displays: dict[int, tuple[int, int]] = {}
    Features: set[int] = set()
    for Index in range(Count):
        OwnerClass = KHolderClass if Index == 0 else KFeatureClass
        _ = NewObject(Cursor, Writer, (OwnerClass,))
        _ = NewObject(Cursor, Writer, (KUnitClass,))
        RequireArch(
            Cursor.ReadInts("<HB10i4i5iI"),
            (*KComponentFields, Generation),
            "ordinary display state local component",
        )
        Writer.raw(PackBytes("<HB10i4i5iI", *KComponentFields, Generation))
        if Index:
            FeatureId, Epoch = Cursor.ReadInts("<iI")
            if (
                FeatureId <= 0
                or FeatureId in Features
                or Epoch != Created.get(FeatureId)
            ):
                raise ValueError(
                    "saved visual owner differs from its actual feature creation event"
                )
            Features.add(FeatureId)
            Writer.raw(PackBytes("<iI", FeatureId, Epoch))
        RequireArch(
            Cursor.ReadInts("<IiI"),
            (1, Representation, 2),
            "owner representation and attributes",
        )
        Writer.raw(PackBytes("<IiI", 1, Representation, 2))
        EmitMaterialMut(Cursor, Writer, Generation, Index == 0, Materials)
        WriteDisplayMut(Cursor, Writer, Displays)


# root framing is independent of the model chronology on its local feature owners
def WriteVisualTop(
    Cursor: ArchiveCursor, Writer: ArchiveWriter, Generation: int
) -> tuple[int, int]:
    RequireArch(
        Cursor.ReadInts("<Ii"), (Generation, 0), "standalone display state header"
    )
    Writer.raw(PackBytes("<Ii", Generation, 0))
    _ = NewObject(Cursor, Writer, (KRootClass,))
    RequireArch(Cursor.ReadInts("<3I"), (5, 0, 1), "ordinary display root fields")
    Configuration, Representation, Marker, Count, Repeated = Cursor.ReadInts("<iiIIi")
    StateName = Cursor.ReadText()
    RequireArch(
        (Configuration, Marker, Count, Repeated),
        (0, 1, 1, Representation),
        "saved display configuration",
    )
    RequireArch(Cursor.ReadInts("<3iI"), (0, 0, 0, 0), "standalone display graph owner")
    (Count,) = Cursor.ReadInts("<I")
    if not (
        1 <= Count <= 64 and Representation > 0 and StateName and "\0" not in StateName
    ):
        raise ValueError(
            "saved display state requires one named representation and bounded owners"
        )
    Writer.raw(
        PackBytes(
            "<3IiiIIi",
            5,
            0,
            1,
            Configuration,
            Representation,
            Marker,
            1,
            Representation,
        )
    )
    Writer.string(StateName)
    Writer.raw(PackBytes("<3iII", Configuration, 0, 0, 0, Count))
    return Representation, Count
