from typing import Mapping as TypeMap
from typing import cast as CastValue

from convert.adapters.Fusion.Authoring.SpanCandidate import SpanCandidate
from convert.Formats.Fusion.ArchiveRead.ArchiveBounds import KArchiveLimit
from convert.Formats.Fusion.BundleCodec.Json.ReadJson import ReadJson
from interchange import CadDocument

# native stage snapshots must fit the transport ceiling before any archive decode
KEvidenceLimit = 256 * 1024 * 1024

# receipt and raw stage json use the bounded fusion parser size
KProofJsonLimit = 4 * 1024 * 1024


# capture immutable evidence before comparing the receipt and stage bytes
def ProofIntake(
    Model: CadDocument,
    Candidate: SpanCandidate,
    Receipt: bytes,
    Evidence: TypeMap[str, bytes],
) -> TypeMap[str, object]:
    from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofArtifacts import (
        KSpanArtifacts,
    )
    from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.VerifySpanProof import (
        VerifySpanProof,
    )

    if type(CastValue(object, Receipt)) is not bytes:
        raise ValueError("Fusion publication requires immutable receipt bytes")
    Parsed = ReadJson(Receipt)
    if len(Evidence) > len(KSpanArtifacts):
        raise ValueError("Fusion measurement contains unsupported artifacts")
    Snapshot = dict(Evidence)
    if set(Snapshot) - set(KSpanArtifacts):
        raise ValueError("Fusion measurement contains unsupported artifacts")
    if (
        any(
            type(CastValue(object, Value)) is not bytes
            or len(Value)
            > (KArchiveLimit if ArtifactName.endswith(".f3d") else KProofJsonLimit)
            for ArtifactName, Value in Snapshot.items()
        )
        or sum(map(len, Snapshot.values())) > KEvidenceLimit
    ):
        raise ValueError(
            "Fusion measurement artifact bytes exceed the supported bounds"
        )
    return VerifySpanProof(Model, Candidate, Parsed, Snapshot)
