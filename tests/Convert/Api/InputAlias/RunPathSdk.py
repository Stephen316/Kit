from dataclasses import replace as ReplaceValue
from io import BytesIO
from pathlib import Path as FilePath
from tempfile import TemporaryDirectory as TempDirectory

from pytest import raises as RaisesError

from convert import convert as ConvertFile
from convert import open_document as OpenDocument
from convert import write_document as WriteDocument
from convert.adapters.base.UsabilityError import UsabilityError
from tests.Convert.Api.InputAlias.AliasTargets import AliasTargets
from tests.Convert.Api.InputAlias.FileHandleCases import CheckHandles

# the stored editable history reencodes to different bytes even when its strict model remains equal
KNativeControl = (
    FilePath(__file__).resolve().parents[4]
    / "re/Fusion/LocalOracle/Authored/NativeHistoryReemitted.f3d"
)


# a fresh sdk conversion process must preserve any alias of its actual source
def CheckPathAlias(Directory: FilePath, Original: bytes) -> None:
    Source = Directory / "design.f3d"
    _ = Source.write_bytes(Original)
    Targets = AliasTargets(Source)
    Before = set(Directory.iterdir())
    for Target in Targets:
        with RaisesError(
            ValueError, match="Source and destination must be different files"
        ):
            _ = ConvertFile(Source, Target, overwrite=True)
        assert Target.samefile(Source) and Target.read_bytes() == Original
        assert set(Directory.iterdir()) == Before
    assert Targets[-1].is_symlink()
    assert Source.read_bytes() == Original


# the guard must preserve both genuine overwrite and separately requested writes from a read document
def CheckDistinct(Directory: FilePath, Original: bytes) -> None:
    Source = Directory / "design.f3d"
    Target = Directory / "distinct.f3d"
    _ = Target.write_bytes(b"occupied destination")
    Expected = OpenDocument(Source, source_format="fusion.f3d")
    with RaisesError(UsabilityError):
        _ = ConvertFile(Source, Target, overwrite=True, allow_carrier=False)
    assert Target.read_bytes() == b"occupied destination"
    Result = ConvertFile(Source, Target, overwrite=True, allow_carrier=True)
    assert not Result.output.vendor_loadable and not Result.output.application_usable
    assert not Result.output.carrier_capabilities
    assert not Result.output.DroppedCaps and Target.read_bytes() != Original
    Restored = OpenDocument(Target, source_format="fusion.f3d")
    assert ReplaceValue(Restored, source=Expected.source) == Expected
    NativeBytes = Target.read_bytes()
    _ = Target.write_bytes(b"another occupied destination")
    Direct = WriteDocument(
        Expected, Target, destination_format="fusion.f3d", overwrite=True
    )
    assert not Direct.DroppedCaps and Target.read_bytes() == NativeBytes
    assert not Direct.vendor_loadable and not Direct.application_usable
    assert not Direct.carrier_capabilities
    assert Source.read_bytes() == Original


# one buffer cannot supply both live io roles while independent streams and bytes stay supported
def CheckStreams(Original: bytes) -> None:
    Stream = BytesIO(Original)
    with RaisesError(
        ValueError, match="Source and destination must be different streams"
    ):
        _ = ConvertFile(
            Stream,
            Stream,
            source_format="fusion.f3d",
            destination_format="fusion.f3d",
            overwrite=True,
        )
    assert Stream.tell() == 0 and Stream.getvalue() == Original
    for InputData in (Stream, Original):
        Target = BytesIO()
        Result = ConvertFile(
            InputData,
            Target,
            source_format="fusion.f3d",
            destination_format="fusion.f3d",
        )
        assert not Result.output.DroppedCaps
        assert OpenDocument(
            Target.getvalue(), source_format="fusion.f3d"
        ).feature_timeline


# subprocess execution covers the supported public sdk rather than private path helpers
def RunPathSdk(Directory: FilePath) -> None:
    Original = KNativeControl.read_bytes()
    CheckPathAlias(Directory, Original)
    CheckDistinct(Directory, Original)
    CheckStreams(Original)
    CheckHandles(Directory, Original)


if __name__ == "__main__":
    with TempDirectory(prefix="KitInputAlias-") as WorkPath:
        RunPathSdk(FilePath(WorkPath))
