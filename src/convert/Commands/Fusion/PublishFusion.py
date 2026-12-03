from json import dumps as DumpJson

from convert.adapters.Fusion import PublishSpan, SpanCandidate
from convert.adapters.Fusion.Authoring.SpanMeasurement.ProofIntake import (
    KProofJsonLimit,
)
from convert.Commands.CliOptions import CliOptions
from convert.Commands.Fusion.ReadSpanProof import ReadProofFile, ReadSpanProof
from convert.Commands.WriteReport import WriteReport
from convert.Formats.Fusion.ArchiveRead.ArchiveBounds import KArchiveLimit
from convert.Formats.Fusion.BundleCodec.Json.ReadJson import ReadJson
from interchange import CadDocument


# measured publication consumes retained candidate bytes instead of regenerating a fusion archive
def PublishFusion(Options: CliOptions) -> None:
    CandidatePath = Options.CandidatePath
    ReceiptPath = Options.ReceiptPath
    EvidencePath = Options.EvidencePath
    Target = Options.Destination
    if (
        CandidatePath is None
        or ReceiptPath is None
        or EvidencePath is None
        or Target is None
    ):
        raise ValueError(
            "Fusion publication requires a source, candidate, receipt and evidence"
        )
    if (
        Options.Source.suffix.casefold() != ".json"
        or CandidatePath.suffix.casefold() != ".f3d"
        or ReceiptPath.suffix.casefold() != ".json"
    ):
        raise ValueError(
            "Fusion publication requires SOURCE.json CANDIDATE.f3d RECEIPT.json"
        )
    Model = ReadJson(ReadProofFile(Options.Source, KProofJsonLimit))
    if not isinstance(Model, dict):
        raise ValueError("Fusion publication requires a typed neutral document")
    Candidate = SpanCandidate(ReadProofFile(CandidatePath.expanduser(), KArchiveLimit))
    Receipt = ReadProofFile(ReceiptPath.expanduser(), KProofJsonLimit)
    Result = PublishSpan(
        CadDocument.from_dict(Model),
        Candidate,
        Receipt,
        ReadSpanProof(EvidencePath.expanduser()),
        Target,
    )
    Report = WriteReport(Result)
    Report["acceptance"] = "Exact output matches a qualified offline Fusion measurement"
    Report["candidate_sha256"] = Candidate.Digest
    Report["receipt_sha256"] = Result.metadata["receipt_sha256"]
    print(DumpJson(Report, ensure_ascii=True, allow_nan=False))
