from dataclasses import replace as ReplaceModel
from pathlib import Path as FilePath

from convert.adapters.Fusion import PrepareNeutral, SpanCandidate
from tests.Convert.Integration.Fusion.SpanAuthoring.MakeSpanModel import MakeSpanModel
from tests.Convert.Integration.Fusion.SpanMeasurement.PackBadProof import (
    MakeBadEvidence,
    PackBadProof,
)
from tests.Convert.Integration.Fusion.SpanMeasurement.RejectSpan import RejectSpan


# parsing the receipt cannot turn different input model or candidate bytes into the measured file
def TestProofInputs(TmpPath: FilePath) -> None:
    Model = MakeSpanModel()
    Candidate = PrepareNeutral(Model)
    Evidence = MakeBadEvidence()
    Receipt = PackBadProof(Model, Candidate, Evidence)
    Modified = ReplaceModel(
        Model,
        materials=(ReplaceModel(Model.materials[0], EntityName="Another appearance"),),
    )
    RejectSpan(
        TmpPath, Modified, Candidate, Receipt, Evidence, "(?i)model.*(digest|hash)"
    )
    Changed = SpanCandidate(Candidate.Payload + b"extra")
    RejectSpan(
        TmpPath, Model, Changed, Receipt, Evidence, "(?i)candidate.*(digest|hash)"
    )


# an incomplete inventory or a changed artifact cannot share the same receipt binding
def TestProofRaw(TmpPath: FilePath) -> None:
    Model = MakeSpanModel()
    Candidate = PrepareNeutral(Model)
    Evidence = MakeBadEvidence()
    Receipt = PackBadProof(Model, Candidate, Evidence)
    Partial = dict(Evidence)
    del Partial["Probe2ReopenRestored-Transport.json"]
    RejectSpan(TmpPath, Model, Candidate, Receipt, Partial, "(?i)(inventory|missing)")
    Changed = {**Evidence, "ControlAfter.f3d": b"changed raw custody"}
    RejectSpan(TmpPath, Model, Candidate, Receipt, Changed, "ControlAfter[.]f3d")
    Rehashed = PackBadProof(Model, Candidate, Changed)
    RejectSpan(TmpPath, Model, Candidate, Rehashed, Evidence, "ControlAfter[.]f3d")
