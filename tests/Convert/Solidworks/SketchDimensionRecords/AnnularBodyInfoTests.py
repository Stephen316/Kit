from pathlib import Path as FilePath
from struct import pack as PackValue

from pytest import MonkeyPatch as PatchScope

from convert import open_document as OpenDocument
from convert.adapters.solidworks.Archive.ContentBody.ReadFolders import (
    KBodyFolderStream,
)
from convert.adapters.solidworks.Container.Container import BuildSldprt, SldprtArchive
from interchange.document.Models.DocumentModel import CadDocument
from tests.Convert.Solidworks.SketchDimensionRecords.AnnularSketchOwnershipTests import (
    KAnnularSource,
    ReadAnnularCli,
)


# the folder names the solid produced by the annular feature in its active configuration
def AssertBodyInfo(Document: CadDocument) -> None:
    (BodyValue,) = Document.bodies
    (ConfigValue,) = Document.configurations
    assert ConfigValue.name == "Default" and ConfigValue.active
    assert BodyValue.name == "CurveBoss"
    assert BodyValue.final_feature_id == "sldprt:feature:34"
    assert BodyValue.attributes["native_body_atom_id"] == 101
    assert BodyValue.attributes["solidworks.body_visible"] is True
    Source = BodyValue.provenance
    assert Source is not None and Source.native_id == "101"
    assert Source.adapter == "solidworks.sldprt"
    assert tuple(
        (
            SourceSpan.stream,
            SourceSpan.record_kind,
            SourceSpan.offset,
            SourceSpan.length,
        )
        for SourceSpan in Source.spans
    ) == (
        (KBodyFolderStream, "body-folder-name", 287, 26),
        (KBodyFolderStream, "body-folder-visibility", 343, 8),
    )


# both public modes and the fresh cli recover the same saved content owner
def TestAnnBodyInfo(TmpPath: FilePath, MonkeyPatch: PatchScope) -> None:
    Source = KAnnularSource.read_bytes()
    FullRead = OpenDocument(Source, source_format="solidworks.sldprt", strict=True)
    DesignRead = OpenDocument(
        Source, source_format="solidworks.sldprt", strict=True, include_brep=False
    )
    assert DesignRead.brep is None
    for Document in (FullRead, DesignRead, ReadAnnularCli(TmpPath, MonkeyPatch)):
        AssertBodyInfo(Document)
        AssertBodyInfo(CadDocument.from_json(Document.to_json()))


# repacking the original archive changes only the nominated content folder word
def ChangeBodyWord(Source: bytes, Offset: int, OldValue: int, NewValue: int) -> bytes:
    Streams = SldprtArchive.from_bytes(Source).streams
    Folder = Streams[KBodyFolderStream]
    assert Folder[Offset : Offset + 4] == PackValue("<I", OldValue)
    Streams[KBodyFolderStream] = (
        Folder[:Offset] + PackValue("<I", NewValue) + Folder[Offset + 4 :]
    )
    Changed = BuildSldprt(Streams, Template=Source)
    assert SldprtArchive.from_bytes(Changed).streams == Streams
    return Changed


# a foreign row or extra configuration cannot identify the proven solid
def TestBodyOwner() -> None:
    Source = KAnnularSource.read_bytes()
    for Offset, OldValue, NewValue in ((287, 101, 102), (343, 101, 102), (257, 1, 2)):
        Document = OpenDocument(
            ChangeBodyWord(Source, Offset, OldValue, NewValue),
            source_format="solidworks.sldprt",
            include_brep=False,
            strict=True,
        )
        (BodyValue,) = Document.bodies
        assert BodyValue.name == "Body 1"
        assert BodyValue.provenance is None
        assert "native_body_atom_id" not in BodyValue.attributes
        assert "solidworks.body_visible" not in BodyValue.attributes
        (BossValue,) = (
            Feature
            for Feature in Document.feature_timeline
            if Feature.id == BodyValue.final_feature_id
        )
        assert BossValue.operation == "create"
        assert BossValue.attributes["solidworks.configured_output_atom_id"] == 101
