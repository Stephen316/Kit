from re import fullmatch as FullMatch
from typing import cast as CastValue

from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanShape import (
    CheckSpanShape,
)
from interchange.document.Models.DocumentModel import CadDocument
from interchange.Enums.EnumDocument import Capability
from interchange.Enums.EnumUnits import UnitSystem
from interchange.geometry.Models.SupportPlane import SupportPlane
from interchange.geometry.Models.Transform import KTransformIdentity
from interchange.Records.RecordConfig import Configuration
from interchange.Records.RecordSource import CadSource


# model admission cannot silently discard native custody or unqualified metadata
def CheckSpanRoot(Document: CadDocument, Native: bool, *, DriverCount: int = 4) -> None:
    if type(Document) is not CadDocument:
        raise ValueError("Fusion span requires a typed neutral document")
    Digest = Document.source.sha256
    if Native:
        if (
            not isinstance(CastValue(object, Digest), str)
            or FullMatch(r"[0-9a-f]{64}", Digest) is None
        ):
            raise ValueError("Strict Fusion span projection requires a source digest")
        Source = CadSource("fusion.f3d", "", Digest)
        Metadata: dict[str, object] = {"fusion.read_only": True}
    else:
        Source = CadSource("interchange.json", "", "")
        Metadata = {}
    CheckSpanShape(Document.source, Source, "source custody")
    CheckSpanShape(
        (
            Document.metadata,
            Document.units,
            Document.schema_version,
            Document.selections,
            Document.meshes,
            Document.brep_payloads,
            Document.diagnostics,
            Document.capabilities,
            Document.assembly,
        ),
        (
            Metadata,
            UnitSystem.KMillimeter,
            "1.0",
            (),
            (),
            (),
            (),
            frozenset[Capability](),
            None,
        ),
        "document metadata, units, schema or extra data",
    )
    if (
        len(Document.configurations) != 1
        or len(Document.support_planes) != 1
        or len(Document.sketches) != 1
        or len(Document.feature_timeline) != 2
        or len(Document.bodies) != 1
        or len(Document.materials) != 1
        or len(Document.parameters) != DriverCount
    ):
        raise ValueError("Fusion span requires one complete circular extrusion graph")
    CheckSpanIds(Document)
    ConfigurationValue = Document.configurations[0]
    Plane = Document.support_planes[0]
    CheckSpanShape(
        ConfigurationValue,
        Configuration("default", ConfigurationValue.name, True),
        "configuration",
    )
    CheckSpanShape(
        Plane, SupportPlane(Plane.id, "XY", KTransformIdentity), "XY support plane"
    )


# distinct record identifiers let fresh native identities preserve every relationship
def CheckSpanIds(Document: CadDocument) -> None:
    IdValues = (
        *(Record.id for Record in Document.configurations),
        *(Record.id for Record in Document.support_planes),
        *(Record.id for Record in Document.sketches),
        *(Record.id for Record in Document.sketches[0].entities),
        *(Record.id for Record in Document.parameters),
        *(Record.id for Record in Document.feature_timeline),
        *(Record.id for Record in Document.bodies),
        *(Record.id for Record in Document.materials),
    )
    if any(
        not isinstance(CastValue(object, Identity), str) or not Identity.strip()
        for Identity in IdValues
    ) or len(set(IdValues)) != len(IdValues):
        raise ValueError("Fusion span record identities must be nonempty and distinct")
