from pathlib import Path as FilePath

from convert.adapters.Fusion.Authoring.SpanMeasurement.ProofIntake import (
    KEvidenceLimit,
    KProofJsonLimit,
)
from convert.Formats.Fusion.ArchiveRead.ArchiveBounds import KArchiveLimit


# limit each explicit path read even when the file size changes after preflight
def ReadProofFile(Source: FilePath, Limit: int) -> bytes:
    if not Source.is_file():
        raise ValueError("Fusion measurement input must be an existing regular file")
    with Source.open("rb") as Stream:
        Payload = Stream.read(Limit + 1)
    if len(Payload) > Limit:
        raise ValueError("Fusion measurement input exceeds its byte limit")
    return Payload


# only fixed proof filenames can enter the evidence snapshot
def ReadSpanProof(Directory: FilePath) -> dict[str, bytes]:
    from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofArtifacts import (
        KSpanArtifacts,
    )

    if not Directory.is_dir():
        raise ValueError("Fusion measurement evidence directory must exist")
    if any(Entry.name not in KSpanArtifacts for Entry in Directory.iterdir()):
        raise ValueError("Fusion measurement contains unsupported artifacts")
    Values: dict[str, bytes] = {}
    Remaining = KEvidenceLimit
    for ArtifactName in KSpanArtifacts:
        Source = Directory / ArtifactName
        if Source.is_symlink():
            raise ValueError("Fusion measurement evidence cannot use symbolic links")
        if Source.exists():
            SizeLimit = KArchiveLimit if Source.suffix == ".f3d" else KProofJsonLimit
            Payload = ReadProofFile(Source, min(Remaining, SizeLimit))
            Remaining -= len(Payload)
            Values[ArtifactName] = Payload
    return Values
