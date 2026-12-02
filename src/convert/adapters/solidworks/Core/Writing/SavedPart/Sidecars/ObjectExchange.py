# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from convert.adapters.solidworks.Archive.Construction.Geometry.ReadRigidXform import (
    ReadRigidXform,
)
from convert.adapters.solidworks.Archive.Construction.PlanarMates.ReadDatumFrame import (
    ReadDatumFrame,
)
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Assembly.PlanarMates.GraphValue import (
    FieldInt,
    RequireRecord,
)
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName
from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative
from convert.adapters.solidworks.Core.Writing.SavedPart.Sidecars.ExchangeDatabase import (
    ReadDatabase,
    WriteDatabase,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Sidecars.ExchangeRecords import (
    EncodeExchange,
    ExchangeMap,
    KConfiguration,
    BuildRecordKey,
)

# the document class contributes the independently characterized ordinary desktop exchange settings
KDocumentRecord = ExchangeMap(
    (
        ("ModelDocFrozen", False),
        ("RenameTitleAsPP", True),
        ("SaveAsNewCalled", False),
        ("class", "uiPartDoc_c"),
        ("platformflag", 2),
        ("repairDTForDefaultConfigflag", False),
        ("useEnglishDescriptionForWeldmentCutList", False),
    )
)

# the exchange index uses three principal datum roles in resolved feature order
KPlaneNames = ("Front Plane", "Top Plane", "Right Plane")

# exchange reference records distinguish the role of the selection folder from native datum objects
KSelectionClass = "moSelectionSetFolder_c"

# the same datum class carries both the sidecar role and the resolved native frame
KPlaneClass = "moRefPlane_c"


# the empty selection folder uses its actual name id and feature update clock
def SelectionRecord(OwnerNode: ArchiveNode) -> ExchangeMap:
    OwnerName = ReadNativeName(OwnerNode)
    Stamp = FieldInt(OwnerNode.FieldsValue, "f29c")
    if OwnerName != "Selection Sets":
        raise ValueError(
            "saved exchange requires the actual ordinary selection set folder"
        )
    return ExchangeMap(
        (
            ("NumSelectionSets", 0),
            ("class", KSelectionClass),
            ("class", KSelectionClass),
            ("description", OwnerName),
            ("hidden", 0),
            ("hidden", False),
            ("id", 25),
            ("name", OwnerName),
            ("suppressed", 0),
            ("suppressed", False),
            ("updatestamp", Stamp),
            ("updatestamp", Stamp),
        )
    )


# exchange matrices use the physical principal datum but store its transposed basis
def DatumRecord(OwnerNode: ArchiveNode, TreeId: int, OwnerName: str) -> ExchangeMap:
    Frame, AxisCode = ReadDatumFrame(OwnerNode)
    if ReadNativeName(OwnerNode) != OwnerName or AxisCode != 5 - TreeId:
        raise ValueError("saved exchange datum differs from the actual principal plane")
    Geometry = RequireNative(OwnerNode.FieldsValue.get("f6f8"), "moDefaultRefPlnData_c")
    Basis, _ = ReadRigidXform(RequireRecord(Geometry.FieldsValue.get("f20")))
    Matrix = tuple(
        Basis[RowIndex + 3 * Column] for RowIndex in range(3) for Column in range(3)
    )
    Transform = ExchangeMap(
        (("class", "mgXform_c"), ("elems", (*Matrix, *Frame.OriginValue, 1.0)))
    )
    Stamp = FieldInt(OwnerNode.FieldsValue, "f29c")
    Normal = tuple(float(Index == AxisCode) for Index in (1, 2, 3))
    return ExchangeMap(
        (
            ("class", KPlaneClass),
            ("class", KPlaneClass),
            ("description", OwnerName),
            ("hidden", 0),
            ("hidden", True),
            ("id", TreeId),
            ("name", OwnerName),
            ("normal", Normal),
            ("point", Frame.OriginValue),
            ("subtype", "swRefPlaneSWStandard"),
            ("suppressed", 0),
            ("suppressed", False),
            ("transform", Transform),
            ("updatestamp", Stamp),
            ("updatestamp", Stamp),
        )
    )


# index links name the actual uuid keys of the rebuilt records under each feature group
def ObjectReference(RecordKey: bytes) -> tuple[str, ExchangeMap]:
    return (
        "object",
        ExchangeMap((("class", "object"), ("guid", RecordKey.decode("ascii")))),
    )


# physical index order is admitted only after the regenerated model matches the full typed index value
def BuildObjectDb(SourceData: bytes, Nodes: dict[int, ArchiveNode]) -> bytes:
    Clock, Source = ReadDatabase(SourceData, 6)
    RecordKeys = tuple(RecordKey for RecordKey, _ in Source)
    Folder, Front, TopKey, Right, Index, Document = RecordKeys
    Planes = (Front, TopKey, Right)
    if Index != b"TOC":
        raise ValueError("saved exchange requires the standalone object index")
    Folder, Front, TopKey, Right, Document = (
        BuildRecordKey(RecordKey) for RecordKey in (Folder, *Planes, Document)
    )
    Planes = (Front, TopKey, Right)
    RecordKeys = (Folder, *Planes, b"TOC", Document)
    IndexValue = Source[4][1]
    if any(IndexValue.count(RecordKey) != 1 for RecordKey in Planes):
        raise ValueError(
            "saved exchange index must reference its distinct principal datum keys"
        )
    SortedPlanes = sorted(Planes, key=IndexValue.index)
    Selection = ExchangeMap((("class", KSelectionClass), ObjectReference(Folder)))
    DatumGroup = ExchangeMap(
        (
            ("class", KPlaneClass),
            *(ObjectReference(RecordKey) for RecordKey in SortedPlanes),
        )
    )
    Model = ExchangeMap(
        (
            ("class", "moPart_c"),
            ("configid", 0),
            ("configname", KConfiguration),
            ("object", Selection),
            ("object", DatumGroup),
        )
    )
    IndexRecord = ExchangeMap((("class", "object-map"), ("model", Model)))
    Certificates = (
        SelectionRecord(RequireNative(Nodes.get(25), KSelectionClass)),
        *(
            DatumRecord(
                RequireNative(Nodes.get(TreeId), KPlaneClass), TreeId, OwnerName
            )
            for TreeId, OwnerName in zip((2, 3, 4), KPlaneNames, strict=True)
        ),
        IndexRecord,
        KDocumentRecord,
    )
    Fresh = tuple(
        (RecordKey, EncodeExchange(Value))
        for RecordKey, Value in zip(RecordKeys, Certificates, strict=True)
    )
    if Fresh != Source:
        raise ValueError(
            "saved object exchange differs from the actual configuration or resolved model"
        )
    return WriteDatabase(Clock, Fresh)
