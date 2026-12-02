# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from collections.abc import Sequence
from pathlib import PureWindowsPath
from typing import cast as CastValue

from convert.adapters.solidworks.Archive.Header.NativeHeader import NativeHeader
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Assembly.PlanarMates.GraphValue import FieldInt
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Core.TypedResolved.IndexFeatures import IndexFeatures
from convert.adapters.solidworks.Core.TypedResolved.NativeLink import NativeLink
from convert.adapters.solidworks.Core.TypedResolved.ReadExtrude import ReadExtrude
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName
from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative
from convert.adapters.solidworks.Core.Writing.SavedPart.Sidecars.ExchangeRecords import (
    BuildExchange,
    ConfigRecord,
    KConfigurationMember,
    KObjectMember,
    KPmiMember,
    PmiRecord,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Sidecars.ObjectExchange import (
    BuildObjectDb,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Sidecars.VisualSidecar import (
    BuildVisual,
    KVisualMember,
)


# native revision logs contain actual typed objects rather than flattened semantic records
def ReadLogItems(ListNode: ArchiveNode, ClassName: str) -> tuple[ArchiveNode, ...]:
    Items = ListNode.FieldsValue.get("items")
    if type(Items) not in (tuple, list):
        raise ValueError("saved display state requires a typed feature revision list")
    return tuple(
        RequireNative(ItemValue, ClassName)
        for ItemValue in CastValue(Sequence[object], Items)
    )


# the saved visual and exchange members must agree with the actual current feature and header owners
def BuildSidecars(
    Archive: SldprtArchive,
    LinkValue: NativeLink,
    PartPath: str,
    DepthOwner: tuple[str, int],
    BossOwner: tuple[str, int],
) -> dict[str, bytes]:
    Generation = LinkValue.ConfigValue.VersionValue
    if Generation != 19000 or LinkValue.ResolvedValue.VersionValue != Generation:
        raise ValueError(
            "saved sidecars require the ordinary version nineteen thousand part"
        )
    Nodes = IndexFeatures(LinkValue)
    BossNode = RequireNative(Nodes.get(BossOwner[1]), "moExtrusion_c")
    Depth = ReadExtrude(LinkValue, BossNode, Nodes).DepthValue
    if (
        ReadNativeName(BossNode) != BossOwner[0]
        or ReadNativeName(Depth.Parameter) != DepthOwner[0]
        or FieldInt(Depth.Dimension.FieldsValue, "f50") != DepthOwner[1]
    ):
        raise ValueError(
            "saved PMI name or persistent identity differs from the actual driving Boss"
        )
    Header = LinkValue.ConfigValue.HeaderValue
    Identity = Header.FieldsValue.get("header")
    if type(Identity) is not NativeHeader:
        raise ValueError("saved sidecars require the actual typed part locator")
    FileOwner = Identity.SelfFile
    if (
        FileOwner.ConfigValue != "Default"
        or FileOwner.PathValue
        and PureWindowsPath(PartPath) != PureWindowsPath(FileOwner.PathValue)
    ):
        raise ValueError("saved sidecars require the original part locator")
    Component = (
        PureWindowsPath(PartPath).stem if FileOwner.PathValue else FileOwner.NameValue
    )
    Metres = Depth.DepthValue.native_value
    if type(Metres) is not float:
        raise ValueError("saved PMI requires the exact native driving depth")
    PmiValue = PmiRecord(DepthOwner[0], BossOwner[0], Metres, Component)
    Created: dict[int, int] = {}
    for FeatureLog in ReadLogItems(
        RequireNative(Header.FieldsValue.get("f20"), "suObList"), "moLogs_c"
    ):
        FeatureId = FieldInt(FeatureLog.FieldsValue, "id")
        Events = ReadLogItems(FeatureLog, "moStamp_c")
        if FeatureId in Created or not Events:
            raise ValueError(
                "saved visual sidecar requires distinct feature creation log owners"
            )
        Created[FeatureId] = FieldInt(Events[0].FieldsValue, "f18")
    return {
        KVisualMember: BuildVisual(Archive.require(KVisualMember), Generation, Created),
        KConfigurationMember: BuildExchange(
            Archive.require(KConfigurationMember), (ConfigRecord(),)
        ),
        KPmiMember: BuildExchange(Archive.require(KPmiMember), (PmiValue,)),
        KObjectMember: BuildObjectDb(Archive.require(KObjectMember), Nodes),
    }
