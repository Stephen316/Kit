from hashlib import sha256 as HashBytes
from json import dumps as DumpJson

from convert.adapters.Fusion import SpanCandidate
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofArtifacts import (
    KSpanArtifacts,
)
from interchange.document.Models.DocumentModel import CadDocument


# deliberately invalid artifact bytes let the public gate reach individual custody errors
def MakeBadEvidence() -> dict[str, bytes]:
    return {NameValue: b"unmeasured test marker" for NameValue in KSpanArtifacts}


# manifest hashes bind exact model and candidate bytes without declaring a native outcome
def PackBadProof(
    Model: CadDocument, Candidate: SpanCandidate, Evidence: dict[str, bytes]
) -> bytes:
    return DumpJson(
        {
            "schema": "fusion-span-native-proof-v1",
            "model_sha256": HashBytes(Model.to_json(indent=None).encode()).hexdigest(),
            "candidate_sha256": HashBytes(Candidate.Payload).hexdigest(),
            "artifacts": {
                NameValue: HashBytes(Payload).hexdigest()
                for NameValue, Payload in Evidence.items()
            },
        }
    ).encode()
