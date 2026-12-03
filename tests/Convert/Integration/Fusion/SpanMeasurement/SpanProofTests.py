from pathlib import Path as FilePath

from convert.adapters.Fusion import PrepareNeutral
from tests.Convert.Integration.Fusion.SpanAuthoring.MakeSpanModel import MakeSpanModel
from tests.Convert.Integration.Fusion.SpanMeasurement.ReadSpanRecord import (
    ReadSpanRecord,
)
from tests.Convert.Integration.Fusion.SpanMeasurement.RejectSpan import RejectSpan


# earlier research records cannot authorize publication of the measured writer family
def TestSpanRecords(TmpPath: FilePath) -> None:
    Model = MakeSpanModel()
    Candidate = PrepareNeutral(Model)
    for Filename in ("PublicCandidateReceipt.json", "BoundSdkSaveAudit.json"):
        RejectSpan(
            TmpPath, Model, Candidate, ReadSpanRecord(Filename), {}, "(?i)receipt"
        )


# the earlier saved cuboid proof domain cannot authorize independent span publication
def TestCuboidProof(TmpPath: FilePath) -> None:
    Model = MakeSpanModel()
    Candidate = PrepareNeutral(Model)
    Legacy = b'{"schema":"kit.fusion.saved-cuboid-experimental-replay-sanitized/1"}'
    RejectSpan(TmpPath, Model, Candidate, Legacy, {}, "(?i)receipt")


# duplicate evidence keys cannot change which raw hash the public boundary reads
def TestSpanKeys(TmpPath: FilePath) -> None:
    Model = MakeSpanModel()
    Candidate = PrepareNeutral(Model)
    Duplicate = (
        b'{"schema":"fusion-span-native-proof-v1","artifacts":{},'
        b'"artifacts":{"Intake.json":"00"}}'
    )
    RejectSpan(TmpPath, Model, Candidate, Duplicate, {}, "(?i)duplicate")
