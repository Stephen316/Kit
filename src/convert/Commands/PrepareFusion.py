from json import dumps as DumpJson
from pathlib import Path as FilePath

from convert.adapters.Fusion import PrepareNeutral
from convert.adapters.Fusion.Authoring.StageSpanBytes import StageSpanBytes
from convert.adapters.Staging.PathStaging import HasPath
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanFinishMode import (
    KSpanFinishMode,
)
from interchange import CadDocument


# candidate output stays outside conversion routing and publishes only validated bytes
def PrepareFusion(
    Source: FilePath, Target: FilePath | None, FinishMode: KSpanFinishMode = "shared"
) -> None:
    if (
        Source.suffix.casefold() != ".json"
        or Target is None
        or Target.suffix.casefold() != ".f3d"
    ):
        raise ValueError("Fusion preparation requires SOURCE.json and DESTINATION.f3d")
    if HasPath(Target):
        raise FileExistsError(Target)
    Document = CadDocument.read_json(Source)
    Candidate = PrepareNeutral(Document, FinishMode=FinishMode)
    StageSpanBytes(Candidate.Payload, Target)
    print(
        DumpJson(
            {
                "status": "prepared",
                "candidate_sha256": Candidate.Digest,
                "candidate_bytes": len(Candidate.Payload),
                "vendor_loadable": False,
                "application_usable": False,
            },
            ensure_ascii=True,
        )
    )
