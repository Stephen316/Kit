from dataclasses import replace as ReplaceModel
from hashlib import sha256 as HashBytes

from pytest import raises as RaisesError

from convert.adapters.Fusion import PrepareNeutral
from convert.adapters.Fusion.Authoring.SpanMeasurement.BuildSpanPlan import (
    BuildSpanPlan,
)
from interchange.document.Models.DocumentModel import CadDocument
from tests.Convert.Integration.Fusion.SpanAuthoring.CheckPlanShape import CheckPlanShape
from tests.Convert.Integration.Fusion.SpanAuthoring.CheckSpanCaps import CheckSpanCaps
from tests.Convert.Integration.Fusion.SpanAuthoring.MakeSpanModel import MakeSpanModel

# frozen probe spellings preserve trailing zeros and distinguish projected binary distances
KAlongProbe = "18.91900 mm"

# this against probe differs by one ulp from computing its centimeters by division
KAgainstProbe = "27.31500 mm"


# a public prepared candidate binds both independent edits and its exact restoration state
def TestSpanPlan() -> None:
    Model = MakeSpanModel()
    Candidate = PrepareNeutral(Model)
    Original = Candidate.Payload
    Digest = HashBytes(Original).hexdigest()
    PlanValue = BuildSpanPlan(Model, Candidate, KAlongProbe, KAgainstProbe)
    assert PlanValue.Payload == Candidate.Payload == Original
    assert PlanValue.Digest == Candidate.Digest == Digest
    CheckSpanCaps(PlanValue.Payload)
    CheckPlanShape(PlanValue.Baseline, "-0x1.034cccccccccdp+5", "0x1.c3ef9db22d0e6p+3")
    assert (PlanValue.Along.Role, PlanValue.Against.Role) == ("d1", "d3")
    AlongEdit = PlanValue.Along.Expected
    AssertPlanEdit(
        PlanValue.Baseline, AlongEdit, 0, KAlongProbe, "0x1.e4538ef34d6a2p+0"
    )
    CheckPlanShape(AlongEdit, "-0x1.034cccccccccdp+5", "0x1.2eb4395810625p+4")
    AgainstEdit = PlanValue.Against.Expected
    AssertPlanEdit(
        PlanValue.Baseline, AgainstEdit, 2, KAgainstProbe, "0x1.5da1cac083128p+1"
    )
    CheckPlanShape(AgainstEdit, "-0x1.b50a3d70a3d72p+4", "0x1.c3ef9db22d0e6p+3")
    assert PlanValue.Baseline == Model


# preserving every untouched record proves an edit cannot change the other driver or ownership
def AssertPlanEdit(
    Baseline: CadDocument, Expected: CadDocument, Index: int, Literal: str, RawCm: str
) -> None:
    Expected.AssertValid()
    Before = Baseline.parameters[Index]
    assert Before.expression is not None
    Distance = float.fromhex(RawCm) * 10
    Controls = list(Baseline.parameters)
    Controls[Index] = ReplaceModel(
        Before,
        expression=ReplaceModel(Before.expression, source=Literal),
        value=ReplaceModel(Before.value, value=Distance),
    )
    assert Expected.parameters == tuple(Controls)
    assert Expected.bodies == (
        ReplaceModel(Baseline.bodies[0], topology=Expected.bodies[0].topology),
    )
    assert (
        ReplaceModel(
            Expected,
            parameters=Baseline.parameters,
            bodies=Baseline.bodies,
            brep=Baseline.brep,
        )
        == Baseline
    )


# a valid candidate prepared from another model must fail even when its byte digest is valid
def TestSpanBind() -> None:
    Model = MakeSpanModel()
    Other = ReplaceModel(
        Model,
        materials=(ReplaceModel(Model.materials[0], EntityName="Another appearance"),),
    )
    Candidate = PrepareNeutral(Other)
    with RaisesError(ValueError):
        _ = BuildSpanPlan(Model, Candidate, KAlongProbe, KAgainstProbe)


# different expression spellings must still reject unchanged or colliding projected lengths
def TestPlanGuards() -> None:
    Model = MakeSpanModel()
    Candidate = PrepareNeutral(Model)
    Checks = (
        ("14.123 mm", KAgainstProbe, "distinct d1 driving edit"),
        (KAlongProbe, "32.412500 mm", "distinct d3 driving edit"),
        ("32.412500 mm", KAgainstProbe, "d1 edit collapses"),
        (KAlongProbe, "14.123 mm", "d3 edit collapses"),
        (KAlongProbe, "18.9190 mm", "distinct evaluated probe"),
    )
    for AlongEdit, AgainstEdit, Message in Checks:
        with RaisesError(ValueError, match=Message):
            _ = BuildSpanPlan(Model, Candidate, AlongEdit, AgainstEdit)


# caller changes after binding cannot alter any of the recorded stage expectations
def TestPlanDetach() -> None:
    Metadata: dict[str, object] = {}
    Model = ReplaceModel(MakeSpanModel(), metadata=Metadata)
    Candidate = PrepareNeutral(Model)
    PlanValue = BuildSpanPlan(Model, Candidate, KAlongProbe, KAgainstProbe)
    Metadata["caller_note"] = "changed after binding"
    assert Model.metadata == {"caller_note": "changed after binding"}
    assert PlanValue.Baseline.metadata == {}
    assert PlanValue.Along.Expected.metadata == {}
    assert PlanValue.Against.Expected.metadata == {}
