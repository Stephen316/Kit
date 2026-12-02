from io import BytesIO as ByteStream
from json import loads as LoadJson
from pathlib import Path as FilePath

from pytest import mark as MarkTests
from pytest import raises as Raises

from convert import open_document as OpenDocument
from convert import write_document as WriteDocument
from convert.adapters.base.UsabilityError import UsabilityError
from tests.Convert.Api.Fusion.SetProbeSolids import SetProbeSolids

# these generated archives and receipts are retained from the controlled vendor runs
KMeasureRoot = FilePath(__file__).resolve().parents[4] / "re/Fusion/WriterMeasurement"


# exact emitted bytes qualify only when the independent native control retains material
@MarkTests.parametrize("RoleText", ("reconstruction", "edited"))
def TestFuseMatPair(RoleText: str, TmpPath: FilePath) -> None:
    Source = KMeasureRoot / f"{RoleText}.f3d"
    Receipt = LoadJson((KMeasureRoot / f"{RoleText}-receipt.json").read_bytes())
    Document = OpenDocument(Source)
    Target = TmpPath / "Published.f3d"
    Result = WriteDocument(Document, Target)
    assert not Result.vendor_loadable and not Result.application_usable
    assert Result.dropped == frozenset()
    assert Target.read_bytes() == Source.read_bytes()
    for PathValue in (Target, TmpPath / "missing" / "New.f3d"):
        with Raises(ValueError, match="explicitly solid body"):
            _ = WriteDocument(
                Document,
                PathValue,
                overwrite=True,
                allow_carrier=False,
                values={"fusion_native_measurement": Receipt},
            )
    assert Target.read_bytes() == Source.read_bytes()
    assert not (TmpPath / "missing").exists()


# contradictory or missing evidence must leave a caller stream untouched on strict writes
@MarkTests.parametrize(
    ("CaseText", "Message"),
    (
        ("missing", ""),
        ("digest", "exact generated archive"),
        ("driver", "driving edit and reopen"),
        ("edit", "expected cuboid geometry"),
        ("reopen", "reopen both distinct saved archives"),
        ("material", "native body material"),
        ("mass", "consistent material mass and density"),
        ("candidate", "emitted cuboid material"),
    ),
)
def TestFuseRefuse(CaseText: str, Message: str) -> None:
    Source = KMeasureRoot / "edited.f3d"
    Receipt = LoadJson((KMeasureRoot / "edited-receipt.json").read_bytes())
    SetProbeSolids(Receipt)
    Edits = Receipt["candidate"]["edits"]
    if CaseText == "digest":
        Receipt["candidate_sha256"] = "0" * 64
    if CaseText == "driver":
        Edits[0]["parameter"] = "kitWidth"
    if CaseText == "edit":
        Edits[0]["edited_value"] += 0.1
    if CaseText == "reopen":
        Edits[0]["reopen_pid"] = Receipt["candidate"]["pid"]
    if CaseText == "material":
        del Receipt["candidate"]["opened"]["bodies"][0]["material"]
    if CaseText == "mass":
        Edits[0]["reopened"]["bodies"][0]["mass_kg"] *= 2
    if CaseText == "candidate":
        for StageText in ("opened", "rebuilt"):
            BodyFields = Receipt["candidate"][StageText]["bodies"][0]
            BodyFields["density_kg_per_cm3"] *= 2
            BodyFields["mass_kg"] *= 2
    Target = ByteStream(b"existing output")
    ErrorType = UsabilityError if CaseText == "missing" else ValueError
    Values = {} if CaseText == "missing" else {"fusion_native_measurement": Receipt}
    with Raises(ErrorType, match=Message or None):
        _ = WriteDocument(
            OpenDocument(Source),
            Target,
            destination_format="f3d",
            allow_carrier=False,
            values=Values,
        )
    assert Target.getvalue() == b"existing output" and Target.tell() == 0


# matching control and candidate archives cannot establish independent native acceptance
def TestFuseControl() -> None:
    Source = KMeasureRoot / "edited.f3d"
    Receipt = LoadJson((KMeasureRoot / "edited-receipt.json").read_bytes())
    SetProbeSolids(Receipt)
    for StageText in ("before", "after"):
        Receipt["controls"][StageText]["source_sha256"] = Receipt["candidate_sha256"]
    Target = ByteStream(b"existing output")
    with Raises(ValueError, match="equivalent fresh-process controls"):
        _ = WriteDocument(
            OpenDocument(Source),
            Target,
            destination_format="f3d",
            allow_carrier=False,
            values={"fusion_native_measurement": Receipt},
        )
    assert Target.getvalue() == b"existing output" and Target.tell() == 0


# a generated archive cannot be embedded in an occupied destination stream
def TestFuseExtent() -> None:
    Source = KMeasureRoot / "edited.f3d"
    Target = ByteStream(b"existing output")
    with Raises(ValueError, match="empty"):
        _ = WriteDocument(
            OpenDocument(Source),
            Target,
            destination_format="f3d",
        )
    assert Target.getvalue() == b"existing output" and Target.tell() == 0
