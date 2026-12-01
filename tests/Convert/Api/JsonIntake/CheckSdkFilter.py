from pathlib import Path as FilePath

from pytest import raises as RaisesError

from convert import convert as ConvertFile
from convert import open_document as OpenDocument
from convert.api.ApiContext import GetRegistry
from interchange.Payloads.PayloadRoles import PayloadRole
from tests.Convert.Api.JsonIntake.BuildIntake import BuildIntake
from tests.Convert.Commands.WrapDocument import WrapDocument
from tests.Convert.Registry.RegistryRaceTests import MakeBundle


# the payload inventory must survive both native target selection routes and custom writers
def CheckSdkFilter(Directory: FilePath, RoleValue: PayloadRole) -> None:
    Source = Directory / f"{RoleValue.value}.json"
    _ = Source.write_text(BuildIntake(RoleValue).to_json(), encoding="utf-8")
    Inspect = OpenDocument(
        Source,
        source_format="interchange.json",
        include_brep=RoleValue != PayloadRole.KBrep,
        include_tessellation=RoleValue != PayloadRole.KTessellation,
    )
    assert Inspect.brep_payloads == ()
    CheckTargets(Source, RoleValue, "full")
    _ = Source.write_text(
        BuildIntake(RoleValue, HasData=False).to_json(), encoding="utf-8"
    )
    CheckTargets(Source, RoleValue, "descriptor")
    _ = Source.write_text(
        WrapDocument(BuildIntake(RoleValue, HasData=False)).to_json(), encoding="utf-8"
    )
    CheckRefusal(Source, Directory / "nested.f3d", "fusion.f3d", RoleValue)


# built in json is the intentional filtered export and both native selections must refuse
def CheckTargets(Source: FilePath, RoleValue: PayloadRole, CaseName: str) -> None:
    for Index, FormatId in enumerate(("fusion.f3d", None)):
        Target = Source.with_name(f"{Source.stem}.{CaseName}.{Index}.f3d")
        CheckRefusal(Source, Target, FormatId, RoleValue)
    Neutral = Source.with_name(f"{Source.stem}.{CaseName}.view.json")
    Result = ConvertFile(
        Source,
        Neutral,
        source_format="interchange.json",
        include_brep=RoleValue != PayloadRole.KBrep,
        include_tessellation=RoleValue != PayloadRole.KTessellation,
    )
    assert Result.destination_format == "interchange.json"
    assert OpenDocument(Neutral).brep_payloads == ()


# filtering must refuse before staging can change existing destinations or companions
def CheckRefusal(
    Source: FilePath,
    Target: FilePath,
    FormatId: str | None,
    RoleValue: PayloadRole,
) -> None:
    Prior = b"previous target"
    Original = Source.read_bytes()
    _ = Target.write_bytes(Prior)
    Before = set(Target.parent.iterdir())
    with RaisesError(ValueError, match="RetainedPayload.*" + RoleValue.value):
        _ = ConvertFile(
            Source,
            Target,
            source_format="interchange.json",
            destination_format=FormatId,
            include_brep=RoleValue != PayloadRole.KBrep,
            include_tessellation=RoleValue != PayloadRole.KTessellation,
            overwrite=True,
            allow_carrier=True,
        )
    assert Target.read_bytes() == Prior and Source.read_bytes() == Original
    assert set(Target.parent.iterdir()) == Before


# a writer that already accepts carriers still cannot publish a source whose evidence was removed
def CheckCustom(Directory: FilePath) -> None:
    Registry = GetRegistry()
    Registry.register(MakeBundle().GetWriter("format.bundle"))
    RoleValue = PayloadRole.KBrep
    Source = Directory / "custom.json"
    _ = Source.write_text(
        BuildIntake(RoleValue, HasData=False).to_json(), encoding="utf-8"
    )
    CheckRefusal(Source, Directory / "custom.bundle", "format.bundle", RoleValue)
