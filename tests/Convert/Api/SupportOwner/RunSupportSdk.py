from pathlib import Path as FilePath
from tempfile import TemporaryDirectory as TempDirectory

from pytest import raises as RaisesError

from convert import (
    convert as ConvertFile,
    open_document as OpenDocument,
    write_document as WriteDocument,
)
from tests.Convert.Api.SupportOwner.SupportFixture import (
    CheckTarget,
    KSource,
    PrepareTarget,
)
from tests.Convert.Api.SupportOwner.SupportVariants import ForgedSketches


# the public sdk must independently qualify the support edge before reaching the part properties refusal
def CheckSdkSupport(Directory: FilePath) -> None:
    Target, Companion = PrepareTarget(Directory)
    Original = KSource.read_bytes()
    Document = OpenDocument(Original, source_format="solidworks.sldprt", strict=True)
    with RaisesError(
        ValueError, match="SOLIDWORKS part text properties are unavailable for writing"
    ):
        _ = ConvertFile(
            KSource,
            Target,
            source_format="solidworks.sldprt",
            destination_format="fusion.f3d",
            allow_carrier=False,
            overwrite=True,
        )
    CheckTarget(Target, Companion)
    with RaisesError(
        ValueError, match="SOLIDWORKS part text properties are unavailable for writing"
    ):
        _ = WriteDocument(
            Document,
            Target,
            destination_format="fusion.f3d",
            allow_carrier=False,
            overwrite=True,
        )
    CheckTarget(Target, Companion)
    for Forged in ForgedSketches(Document, Original):
        with RaisesError(
            ValueError, match="unqualified SOLIDWORKS sketch support references"
        ):
            _ = WriteDocument(
                Forged,
                Target,
                destination_format="fusion.f3d",
                allow_carrier=False,
                overwrite=True,
            )
        CheckTarget(Target, Companion)


if __name__ == "__main__":
    with TempDirectory(prefix="KitSupportOwner-") as WorkPath:
        CheckSdkSupport(FilePath(WorkPath))
