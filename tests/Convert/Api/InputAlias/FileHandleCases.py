from os import link as LinkFile
from pathlib import Path as FilePath
from tempfile import NamedTemporaryFile as NamedTempFile

from pytest import raises as RaisesError

from convert import convert as ConvertFile
from convert import open_document as OpenDocument
from convert import write_document as WriteDocument
from convert.adapters.base.ContractTypes import KSourceType, KTargetType


# both descriptors and either ordering with a path must reject the same underlying file
def CheckHandles(Directory: FilePath, Original: bytes) -> None:
    Source = Directory / "handle-source.f3d"
    Linked = Directory / "handle-linked.f3d"
    _ = Source.write_bytes(Original)
    LinkFile(Source, Linked)
    Before = set(Directory.iterdir())
    for FileValue in (Source, Linked):
        with Source.open("rb") as Reader, FileValue.open("r+b") as Writer:
            _ = Writer.seek(13)
            for ReadValue, WriteValue in (
                (Reader, Writer),
                (Source, Writer),
                (Reader, FileValue),
            ):
                RefuseHandles(ReadValue, WriteValue)
                assert Reader.tell() == 0 and Writer.tell() == 13
                assert (
                    Source.read_bytes() == Original
                    and FileValue.read_bytes() == Original
                )
                assert set(Directory.iterdir()) == Before
    assert Source.samefile(Linked)
    CheckWrapper(Directory, Original)
    CheckRealTarget(Directory, Source, Original)
    CheckClosed(Directory, Source)


# all live file aliases need the same public error before either side is used
def RefuseHandles(Source: KSourceType, Target: KTargetType) -> None:
    with RaisesError(
        ValueError, match="Source and destination must be different files"
    ):
        _ = ConvertFile(
            Source,
            Target,
            source_format="fusion.f3d",
            destination_format="fusion.f3d",
            overwrite=True,
            allow_carrier=False,
        )


# the standard named temporary file wrapper also refers to a live regular file
def CheckWrapper(Directory: FilePath, Original: bytes) -> None:
    with NamedTempFile(
        mode="w+b", dir=Directory, suffix=".f3d", delete=False
    ) as Writer:
        _ = Writer.write(Original)
        Writer.flush()
        _ = Writer.seek(13)
        Source = FilePath(Writer.name)
        with Source.open("rb") as Reader:
            RefuseHandles(Reader, Writer)
            assert Reader.tell() == 0 and Writer.tell() == 13
        assert Source.read_bytes() == Original


# distinct real descriptors and a separate document write still produce the expected neutral history
def CheckRealTarget(Directory: FilePath, Source: FilePath, Original: bytes) -> None:
    Target = Directory / "real-target.f3d"
    _ = Target.write_bytes(b"occupied destination")
    with Source.open("rb") as Reader, Target.open("r+b") as Writer:
        with RaisesError(ValueError, match="empty seekable binary stream"):
            _ = ConvertFile(
                Reader,
                Writer,
                source_format="fusion.f3d",
                destination_format="fusion.f3d",
                overwrite=True,
            )
        assert Writer.tell() == 0
    assert Target.read_bytes() == b"occupied destination"
    assert Source.read_bytes() == Original
    with Source.open("rb") as Reader, Target.open("w+b") as Writer:
        Result = ConvertFile(
            Reader,
            Writer,
            source_format="fusion.f3d",
            destination_format="fusion.f3d",
            overwrite=True,
        )
        assert not Result.output.DroppedCaps
        assert not Result.output.carrier_capabilities
        assert (
            not Result.output.vendor_loadable and not Result.output.application_usable
        )
    Expected = OpenDocument(Target, source_format="fusion.f3d")
    assert Target.read_bytes() != Original and Expected.feature_timeline
    _ = Target.write_bytes(b"another occupied destination")
    Document = OpenDocument(Source, source_format="fusion.f3d")
    with Target.open("r+b") as Writer:
        with RaisesError(ValueError, match="empty seekable binary stream"):
            _ = WriteDocument(
                Document, Writer, destination_format="fusion.f3d", overwrite=True
            )
        assert Writer.tell() == 0
    assert Target.read_bytes() == b"another occupied destination"
    with Target.open("w+b") as Writer:
        Direct = WriteDocument(
            Document, Writer, destination_format="fusion.f3d", overwrite=True
        )
        assert not Direct.DroppedCaps
        assert not Direct.carrier_capabilities
        assert not Direct.vendor_loadable and not Direct.application_usable
    assert OpenDocument(Target, source_format="fusion.f3d") == Expected
    assert Source.read_bytes() == Original


# a closed descriptor keeps its existing io failure without an invented file identity
def CheckClosed(Directory: FilePath, Source: FilePath) -> None:
    Target = Directory / "closed-target.f3d"
    _ = Target.write_bytes(b"occupied destination")
    Reader = Source.open("rb")
    Reader.close()
    with RaisesError(ValueError, match="closed file"):
        _ = ConvertFile(
            Reader,
            Target,
            source_format="fusion.f3d",
            destination_format="fusion.f3d",
            overwrite=True,
        )
    assert Target.read_bytes() == b"occupied destination"
