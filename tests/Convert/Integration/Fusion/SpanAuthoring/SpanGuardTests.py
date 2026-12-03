from dataclasses import replace as ReplaceData

from pytest import mark as MarkTests, raises as RaisesError

from convert.adapters.Fusion import PrepareNeutral
from interchange.document.Models.DocumentModel import CadDocument
from interchange.Records.RecordParameter import Expression
from tests.Convert.Integration.Fusion.SpanAuthoring.MakeSpanModel import MakeSpanModel


# complete neutral validation must reject fields outside the independently supported request
@MarkTests.parametrize(
    ("CaseName", "Message"),
    (
        ("metadata", "document metadata, units, schema or extra data"),
        ("material", "requires one complete circular extrusion graph"),
        ("owner", "unlinked or unowned extrusion parameter"),
        ("expression", "positive plain-mm decimal literal"),
        ("numeric", "does not preserve the supplied owned d1 driver"),
        ("result", "does not preserve the supplied ordered feature history"),
    ),
)
def TestSpanGuard(CaseName: str, Message: str) -> None:
    Changed = ChangeSpanModel(MakeSpanModel(), CaseName)
    with RaisesError(ValueError, match=Message):
        _ = PrepareNeutral(Changed)


# inputs change only the requested semantic field before crossing the normal preparation entry
def ChangeSpanModel(Document: CadDocument, CaseName: str) -> CadDocument:
    if CaseName == "metadata":
        return ReplaceData(Document, metadata={"fusion.native_state": {}})
    if CaseName == "material":
        (Solid,) = Document.bodies
        return ReplaceData(
            Document, materials=(), bodies=(ReplaceData(Solid, material_id=None),)
        )
    if CaseName == "result":
        SketchStep, Extrusion = Document.feature_timeline
        return ReplaceData(
            Document,
            feature_timeline=(SketchStep, ReplaceData(Extrusion, OutputBodyIds=())),
        )
    Driver = Document.parameters[0]
    if CaseName == "owner":
        Driver = ReplaceData(Driver, owner_id=Document.feature_timeline[0].id)
    elif CaseName == "expression":
        Driver = ReplaceData(Driver, expression=Expression("1.4123 cm"))
    else:
        Driver = ReplaceData(Driver, value=ReplaceData(Driver.value, value=14.123))
    return ReplaceData(Document, parameters=(Driver, *Document.parameters[1:]))
