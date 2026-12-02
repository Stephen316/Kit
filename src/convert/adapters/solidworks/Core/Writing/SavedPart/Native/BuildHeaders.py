from math import dist as Distance, isclose as IsClose
from typing import cast as CastValue

from convert.adapters.solidworks.Archive.Header.HeaderFields import (
    KHeaderFields,
    KHeaderVersion,
)
from convert.adapters.solidworks.Archive.Header.NativeHeader import NativeHeader
from convert.adapters.solidworks.Archive.Header.ReadNativeHeader import ReadHeaderGraph
from convert.adapters.solidworks.Archive.Header.WriteHeaderGraph import WriteHeadGraph
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Views.RequireScalar import RequireScalar
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Core.TypedResolved.NativeLink import NativeLink
from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
from convert.adapters.solidworks.Core.TypedResolved.NativeRecord import NativeRecord
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName
from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative
from convert.adapters.solidworks.Core.Writing.SavedPart.Native.ReadSavedDepth import (
    ReadSavedPrism,
)

# the standalone header and configuration header each have an independent stream owner
KTopHeader = "Header2"

# linked feature serialization uses the regenerated configuration header allocation
KConfigHeader = "Contents/Config-0-ModelHeader"


# authored revision records must match their actual title and extrusion owners
def CheckRevision(
    HeaderValue: ArchiveNode, Profile: ArchiveNode, Extrusion: ArchiveNode
) -> None:
    Roster = RequireNative(HeaderValue.FieldsValue.get("f20"), "suObList").FieldsValue[
        "items"
    ]
    Expected = (
        *range(19),
        *range(21, 26),
        NativeNodeId(Profile),
        NativeNodeId(Extrusion),
    )
    if not isinstance(Roster, tuple) or len(set(Expected)) != len(Expected):
        raise ValueError("invalid saved header revision roster")
    Records = tuple(
        RequireNative(Record, "moLogs_c")
        for Record in CastValue(tuple[object, ...], Roster)
    )
    if tuple(Record.FieldsValue["id"] for Record in Records) != Expected:
        raise ValueError("saved header revision fields have a foreign owner")
    for Record, Feature in zip(Records[-2:], (Profile, Extrusion), strict=True):
        if Record.FieldsValue["name"] != ReadNativeName(Feature):
            raise ValueError(
                "saved revision name differs from its actual authored feature"
            )


# the principal front frame retains exact native metre coordinates without a units round trip
def ReadHeaderBox(LinkValue: NativeLink, HeaderValue: ArchiveNode) -> tuple[float, ...]:
    Extrusion, LoopValue = ReadSavedPrism(LinkValue)
    CheckRevision(HeaderValue, Extrusion.ProfileValue, Extrusion.NodeValue)
    PointsValue = tuple(
        NativeRecord(Point.FieldsValue["pos"]) for Point in LoopValue.PointsValue
    )
    XValues, YValues = (
        tuple(RequireScalar(Point.get(AxisValue)) for Point in PointsValue)
        for AxisValue in ("x", "y")
    )
    Lower = (min(XValues), min(YValues), 0.0)
    Upper = (
        max(XValues),
        max(YValues),
        RequireScalar(Extrusion.DepthValue.DepthValue.native_value),
    )
    Center = tuple(
        (Start + Finish) * 0.5 for Start, Finish in zip(Lower, Upper, strict=True)
    )
    return (*Center, *Upper, *Lower, Distance(Center, Upper))


# the typed header retains known fields while its bounds follow reconstructed model geometry
def RewriteHeader(OwnerValue: ArchiveNode, Bounds: tuple[float, ...]) -> ArchiveNode:
    Fields = OwnerValue.FieldsValue
    Original = Fields["bbox"]
    if not isinstance(Original, tuple):
        raise ValueError("saved header extent disagrees with the linked line Boss")
    Observed = CastValue(tuple[object, ...], Original)
    if len(Observed) != len(Bounds) or not all(
        IsClose(RequireScalar(Supplied), Derived, rel_tol=0.0, abs_tol=1e-15)
        for Supplied, Derived in zip(Observed, Bounds, strict=True)
    ):
        raise ValueError("saved header extent disagrees with the linked line Boss")
    return ArchiveNode(
        OwnerValue.ClassValue,
        {
            **{FieldName: Fields[FieldName] for FieldName, _ in KHeaderFields},
            "bbox": Bounds,
        },
    )


# both standalone owners must agree before allocating their separate header streams
def BuildHeaders(
    Archive: SldprtArchive, LinkValue: NativeLink
) -> tuple[ArchiveNode, dict[str, bytes]]:
    ConfigValue = LinkValue.ConfigValue
    if (
        ConfigValue.VersionValue != KHeaderVersion
        or LinkValue.ConfigName != "Contents/Config-0"
    ):
        raise ValueError("saved part headers require linked version-19000 Config-0")
    HeaderValue = ConfigValue.HeaderValue
    TopHeader = ReadHeaderGraph(Archive.require(KTopHeader), KHeaderVersion)
    Fields = HeaderValue.FieldsValue
    Identity = Fields.get("header")
    if (
        not isinstance(Identity, NativeHeader)
        or Identity.ModelFiles
        or Fields["f30"] is not None
        or Identity.SelfFile.ConfigValue != "Default"
        or WriteHeadGraph(TopHeader, KHeaderVersion)
        != WriteHeadGraph(HeaderValue, KHeaderVersion)
    ):
        raise ValueError(
            "saved headers require a matching standalone Default configuration"
        )
    Bounds = ReadHeaderBox(LinkValue, HeaderValue)
    ConfigOwner = RewriteHeader(HeaderValue, Bounds)
    return ConfigOwner, {
        KTopHeader: WriteHeadGraph(RewriteHeader(TopHeader, Bounds), KHeaderVersion),
        KConfigHeader: WriteHeadGraph(ConfigOwner, KHeaderVersion),
    }
