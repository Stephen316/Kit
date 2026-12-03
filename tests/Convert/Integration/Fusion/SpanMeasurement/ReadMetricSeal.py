from hashlib import sha256 as HashBytes
from json import loads as LoadJson
from pathlib import Path as FilePath
from typing import cast as CastValue

# the frozen red source is independently identified alongside its native candidate
KRedSourceHash = "6d0e65ee9a1abaff2220de90acfaa13958f56e58a65df2ca0f8de4d7267c992d"

# the immutable candidate was measured before the receipt reached the verifier
KRedCandidateHash = "c78b18026eeeea60f24a10d03a22e6e692f232b5a6d5d01506cd42396e47d218"

# the frozen receipt binds every independently recorded artifact including the archives
KRedReceiptHash = "993aecf3f1e2ec68fd020da23f68198ae9eaceb03a95329eb545ee82220e155b"


# a renamed research path keeps the exact archived content and restores the public evidence name
def RedEvidencePath(Directory: FilePath, NameValue: str) -> FilePath:
    Stored = NameValue.replace("Probe1", "Along").replace("Probe2", "Against")
    if Stored.endswith(".f3d"):
        return Directory / "Archives" / Stored
    if "-" in Stored:
        Scope, Filename = Stored.split("-", 1)
        return Directory / "Stages" / Scope / Filename
    assert Stored == "Intake.json"
    return Directory / Stored


# only the originally sealed research bytes can form the integration input
def ReadMetricSeal() -> tuple[bytes, bytes, bytes, dict[str, bytes]]:
    Directory = (
        FilePath(__file__).resolve().parents[5]
        / "re/Fusion/SwarmSpanNativeAudit/SpanPreparation/PublicationMetrics/RedMetricEvidence"
    )
    Source = ReadSealedFile(Directory / "Source.json", KRedSourceHash)
    Candidate = ReadSealedFile(Directory / "Candidate.f3d", KRedCandidateHash)
    Receipt = ReadSealedFile(Directory / "Receipt.json", KRedReceiptHash)
    Manifest: dict[str, object] = LoadJson(Receipt)
    ArtifactPins = CastValue(dict[str, str], Manifest["artifacts"])
    assert len(ArtifactPins) == 39 and Manifest["candidate_sha256"] == KRedCandidateHash
    Evidence = {
        NameValue: ReadSealedFile(RedEvidencePath(Directory, NameValue), Digest)
        for NameValue, Digest in ArtifactPins.items()
    }
    return Source, Candidate, Receipt, Evidence


# exact digest checks keep the publication tests independent of working tree normalization
def ReadSealedFile(Source: FilePath, Expected: str) -> bytes:
    Payload = Source.read_bytes()
    assert HashBytes(Payload).hexdigest() == Expected, Source.name
    return Payload
