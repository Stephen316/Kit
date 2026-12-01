from dataclasses import replace as ReplaceValue
from pathlib import Path as FilePath

from pytest import raises as RaisesError

from convert import open_document as OpenDocument
from convert import write_document as WriteDocument
from interchange.document.Models.DocumentModel import CadDocument
from interchange.Payloads.PayloadRoles import PayloadRole
from tests.Convert.Api.JsonIntake.BuildIntake import BuildIntake
from tests.Convert.Commands.WrapDocument import WrapDocument

# the persisted key is part of the interchange behavior checked across public entry points
KCustodyMarker = "kit.filtered_payload_roles"


# inspection and persistence must retain refusal evidence after the payload record itself is omitted
def CheckCustody(Directory: FilePath, RoleValue: PayloadRole) -> None:
    Source = Directory / f"custody.{RoleValue.value}.json"
    Neutral = Directory / f"projected.{RoleValue.value}.json"
    Target = Directory / f"custody.{RoleValue.value}.f3d"
    Complete = BuildIntake(RoleValue)
    Original = Complete.to_json()
    _ = Source.write_text(Original, encoding="utf-8")
    Filtered = ReadView(Source, RoleValue)
    assert not Filtered.brep_payloads
    assert Filtered.metadata[KCustodyMarker] == (RoleValue.value,)
    CheckHeld(Filtered, Target, "RetainedPayload.*" + RoleValue.value)
    _ = WriteDocument(Filtered, Neutral, destination_format="interchange.json")
    Reloaded = OpenDocument(Neutral, source_format="interchange.json")
    assert Reloaded == Filtered and ReadView(Neutral, RoleValue) == Filtered
    CheckHeld(Reloaded, Target, "RetainedPayload.*" + RoleValue.value)
    assert Source.read_text(encoding="utf-8") == Original
    assert OpenDocument(Source, source_format="interchange.json") == Complete


# a filtered read can still serve inspection without carrying excluded native bytes
def ReadView(Source: FilePath, RoleValue: PayloadRole) -> CadDocument:
    return OpenDocument(
        Source,
        source_format="interchange.json",
        include_brep=RoleValue != PayloadRole.KBrep,
        include_tessellation=RoleValue != PayloadRole.KTessellation,
    )


# a refused public write must preserve the main destination and its neighboring entries
def CheckHeld(Document: CadDocument, Target: FilePath, Diagnostic: str) -> None:
    Prior = b"occupied target"
    _ = Target.write_bytes(Prior)
    Before = set(Target.parent.iterdir())
    with RaisesError(ValueError, match=Diagnostic):
        _ = WriteDocument(
            Document,
            Target,
            destination_format="fusion.f3d",
            overwrite=True,
            allow_carrier=True,
        )
    assert Target.read_bytes() == Prior and set(Target.parent.iterdir()) == Before


# custody belongs to the filtered embedded document even after it leaves the assembly
def CheckEmbedded(Directory: FilePath) -> None:
    Source = Directory / "embeddedcustody.json"
    Target = Directory / "embeddedcustody.f3d"
    PayloadRoleValue = PayloadRole.KBrep
    Outer = WrapDocument(BuildIntake(PayloadRoleValue, HasData=False))
    _ = Source.write_text(Outer.to_json(), encoding="utf-8")
    Parent = ReadView(Source, PayloadRoleValue)
    assert Parent.assembly is not None
    Child = Parent.assembly.documents[0].document
    assert KCustodyMarker not in Parent.metadata
    assert Child.metadata[KCustodyMarker] == (PayloadRoleValue.value,)
    CheckHeld(Child, Target, "RetainedPayload.*brep")


# sequential views must retain earlier omissions when the next filter removes another role
def CheckCombined(Directory: FilePath) -> None:
    Source = Directory / "combined.json"
    Neutral = Directory / "combined.view.json"
    Primary = BuildIntake(PayloadRole.KBrep)
    MeshPayload = BuildIntake(PayloadRole.KTessellation).brep_payloads[0]
    Complete = ReplaceValue(
        Primary,
        brep_payloads=(
            *Primary.brep_payloads,
            ReplaceValue(MeshPayload, id="payload:mesh"),
        ),
    )
    _ = Source.write_text(Complete.to_json(), encoding="utf-8")
    First = ReadView(Source, PayloadRole.KBrep)
    assert First.metadata[KCustodyMarker] == ("brep",)
    assert len(First.brep_payloads) == 1
    _ = WriteDocument(First, Neutral, destination_format="interchange.json")
    Second = ReadView(Neutral, PayloadRole.KTessellation)
    assert Second.metadata[KCustodyMarker] == ("brep", "tessellation")
    assert not Second.brep_payloads
    CheckHeld(Second, Directory / "combined.f3d", "RetainedPayload.*brep.*tessellation")


# corrupt persisted evidence must never become an unmarked native write request
def CheckBadMarker(Directory: FilePath) -> None:
    Source = Directory / "badmarker.json"
    Target = Directory / "badmarker.f3d"
    Clean = BuildIntake()
    for MarkerValue in ((), ("unknown",), ("brep", "brep"), "brep", None):
        Document = ReplaceValue(
            Clean, metadata={**Clean.metadata, KCustodyMarker: MarkerValue}
        )
        _ = Source.write_text(Document.to_json(), encoding="utf-8")
        Filtered = OpenDocument(Source, source_format="interchange.json")
        CheckHeld(Filtered, Target, "Invalid JSON retained payload custody marker")
