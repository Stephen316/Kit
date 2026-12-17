# SPDX-License-Identifier: MIT
from functools import partial

from convert.adapters.solidworks import SldprtArchive
from convert.adapters.solidworks.Container.Archive import ContainerMo
from convert.adapters.solidworks.Container.Format import KitResolvedStream
from convert.adapters.solidworks.Archive.Header.ReadNativeHeader import ReadHeaderGraph
from convert.adapters.solidworks.Archive.Config.ReadConfigMut import ReadConfigMut
from convert.adapters.solidworks.Archive.Cmgr.ReadCmgrMut import ReadCmgrMut
from convert.adapters.solidworks.Archive.Config.MakeLinkContext import MakeLinkContext
from convert.adapters.solidworks.Archive.Resolved.MakeResolvedCtx import MakeResolvedCtx
from convert.adapters.solidworks.Archive.Resolved.ReadMbsMut import ReadMbsMut
from convert.adapters.solidworks.Archive.Resolved.FindModelRoot import FindModelRoot
from convert.adapters.solidworks.Archive.Bodies.ReadBodyMut import ReadBodyMut
from convert.adapters.solidworks.Archive.Bodies.NormalizeCount import NormalizeCount
from convert.adapters.solidworks.Archive.Counts.ReadCount import ReadCount
from convert.adapters.solidworks.Archive.Maps.ArchiveMaps import ArchiveMaps
from convert.adapters.solidworks.Archive.Reading.BinaryReader import BinaryReader
from convert.adapters.solidworks.Archive.Reading.GraphReader import GraphReader
from convert.adapters.solidworks.Archive.Reading.ReadGraphNode import ReadNodeMut
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from InferenceGrid.Authoring.Mirror.Grammar import Extend
from InferenceGrid.Authoring.OperationFields import Require


def ReadGraph(raw):
    archive = SldprtArchive.from_bytes(raw)
    version = ContainerMo(archive.streams)
    Require(
        version == 19000
        and archive.format_version == 4
        and KitResolvedStream not in archive.streams,
        "mirror requires ordinary version 19000 archive",
    )
    name = "Contents/Config-0"
    header = ReadHeaderGraph(archive.require(name + "-ModelHeader"), version)
    config = ReadConfigMut(archive.require(name), version, header)
    manager = ReadCmgrMut(archive.require("Contents/CMgr"), version)
    flags = MakeLinkContext(config, manager)
    context = Extend(
        MakeResolvedCtx(version, config.MapValue, flags, None, ReadSource=True)
    )
    cursor = BinaryReader(archive.require(name + "-ResolvedFeatures"))
    base = cursor.ReadUnsigned(4)
    Require(base == config.MapValue.CounterValue, "mirror inherited map mismatch")
    count, cursor.OffsetValue = ReadCount(cursor.BytesValue, cursor.OffsetValue)
    count = NormalizeCount(count, "")
    reader = GraphReader(
        cursor, ArchiveMaps(base, config.MapValue), partial(ReadBodyMut, context)
    )
    roots = tuple(ReadNodeMut(reader) for _ in range(count))
    ReadMbsMut(context, reader, FindModelRoot(config.MapValue))
    Require(cursor.GetRemaining() == 0, "mirror resolved graph has trailing bytes")
    nodes = tuple(
        e.EntryValue
        for e in reader.MapValue.Snapshot().EntriesValue
        if isinstance(e.EntryValue, ArchiveNode)
    )
    return roots, nodes, base
