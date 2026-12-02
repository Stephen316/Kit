from hashlib import sha256 as HashBytes
from pathlib import Path as FilePath

from pytest import raises as RaisesError

from convert import open_document as OpenDocument
from convert import write_document as WriteDocument
from convert.adapters.base.WriteOptions import WriteOptions
from convert.adapters.base.UsabilityError import UsabilityError
from convert.adapters.json.Adapter import JsonAdapter
from convert.adapters.solidworks.Core.Native import KRefSupportSource
from tests.Convert.Api.ApiTestPaths import KSamplePath
from tests.Convert.Api.Fusion.AdapterCases import AdapterCase


# direct json inspection must retain typed native content without inventing measured publication
def TestDirectJson(TmpPath: FilePath) -> None:
    NativePath = TmpPath / "Source.f3d"
    _ = NativePath.write_bytes(b"existing destination")
    with RaisesError(UsabilityError):
        _ = WriteDocument(
            AdapterCase("rectangle"),
            NativePath,
            destination_format="f3d",
            allow_carrier=False,
            overwrite=True,
        )
    assert NativePath.read_bytes() == b"existing destination"
    Source = FilePath(__file__).resolve().parents[4] / (
        "re/Fusion/WriterMeasurement/reconstruction.f3d"
    )
    SourceBytes = Source.read_bytes()
    assert HashBytes(SourceBytes).hexdigest() == (
        "bb662739916ed12c21680f9e4b53f553625ea799f066ba4e7d2f88417ea55112"
    )
    Original = OpenDocument(Source)
    TargetPath = TmpPath / "Target.json"
    Result = JsonAdapter().write(Original, TargetPath, WriteOptions())
    assert Result.bytes_written == TargetPath.stat().st_size
    assert OpenDocument(TargetPath) == Original
    assert Source.read_bytes() == SourceBytes
    assert NativePath.read_bytes() == b"existing destination"


# legacy json inspection needs an escape for complete serialization of retained evidence
def TestLegacyJson(TmpPath: FilePath) -> None:
    Original = OpenDocument(KSamplePath)
    assert Original.sketches
    assert any(
        Sketch.attributes.get("support_plane_source") != KRefSupportSource
        or Sketch.attributes.get("unframed_support_plane_native_id") is not None
        for Sketch in Original.sketches
    )
    TargetPath = TmpPath / "Target.json"
    _ = TargetPath.write_bytes(b"existing destination")
    with RaisesError(ValueError, match="unqualified SOLIDWORKS sketch support"):
        _ = JsonAdapter().write(Original, TargetPath, WriteOptions(overwrite=True))
    assert TargetPath.read_bytes() == b"existing destination"
