from pathlib import Path as FilePath
from tempfile import TemporaryDirectory as TempDirectory

from pytest import raises as RaisesError

from convert import convert as ConvertFile
from convert import open_document as OpenDocument
from convert.adapters.base.UsabilityError import UsabilityError
from interchange.Payloads.PayloadRoles import PayloadRole
from tests.Convert.Api.JsonIntake.BuildIntake import BuildIntake
from tests.Convert.Api.JsonIntake.CheckSdkFilter import CheckCustom, CheckSdkFilter
from tests.Convert.Api.JsonIntake.CustodyCases import (
    CheckBadMarker,
    CheckCombined,
    CheckCustody,
    CheckEmbedded,
)


# a fresh process checks unqualified generation and unsupported records through the installed sdk
def RunSdkIntake(Directory: FilePath) -> None:
    Source = Directory / "sdkcontrol.json"
    Target = Directory / "sdkcontrol.f3d"
    Clean = BuildIntake()
    _ = Source.write_text(Clean.to_json(), encoding="utf-8")
    _ = Target.write_bytes(b"occupied destination")
    with RaisesError(UsabilityError):
        _ = ConvertFile(
            Source,
            Target,
            source_format="interchange.json",
            destination_format="fusion.f3d",
            overwrite=True,
            allow_carrier=False,
        )
    assert Target.read_bytes() == b"occupied destination"
    for IncludeGeometry in (True, False):
        Result = ConvertFile(
            Source,
            Target,
            source_format="interchange.json",
            destination_format="fusion.f3d",
            overwrite=True,
            allow_carrier=True,
            include_brep=IncludeGeometry,
            include_tessellation=IncludeGeometry,
        )
        assert Result.document == Clean and not Result.output.DroppedCaps
        assert (
            not Result.output.vendor_loadable and not Result.output.application_usable
        )
        assert not Result.output.carrier_capabilities
        assert OpenDocument(Target, source_format="fusion.f3d").sketches
    Occupied = Target.read_bytes()
    _ = Source.write_text(BuildIntake(PayloadRole.KBrep).to_json(), encoding="utf-8")
    with RaisesError(ValueError, match="authoring contract and neutral graph disagree"):
        _ = ConvertFile(
            Source,
            Target,
            source_format="interchange.json",
            destination_format="fusion.f3d",
            overwrite=True,
        )
    assert Target.read_bytes() == Occupied
    for RoleValue in (PayloadRole.KBrep, PayloadRole.KTessellation):
        CheckSdkFilter(Directory, RoleValue)
        CheckCustody(Directory, RoleValue)
    CheckCustom(Directory)
    CheckJsonGeom(Directory)
    CheckEmbedded(Directory)
    CheckCombined(Directory)
    CheckBadMarker(Directory)


# filtering real projected brep remains available through the selected neutral writer
def CheckJsonGeom(Directory: FilePath) -> None:
    Source = Directory / "projected.json"
    Target = Directory / "projected.view.json"
    Solid = BuildIntake(ProfileKind="cuboid")
    assert Solid.brep is not None
    _ = Source.write_text(Solid.to_json(), encoding="utf-8")
    Result = ConvertFile(
        Source,
        Target,
        source_format="interchange.json",
        destination_format="interchange.json",
        include_brep=False,
    )
    assert Result.document.brep is None and Result.document.bodies == Solid.bodies
    assert Result.document.metadata == Solid.metadata
    assert OpenDocument(Target, source_format="interchange.json").brep is None


if __name__ == "__main__":
    with TempDirectory(prefix="KitJsonIntake-") as WorkPath:
        RunSdkIntake(FilePath(WorkPath))
