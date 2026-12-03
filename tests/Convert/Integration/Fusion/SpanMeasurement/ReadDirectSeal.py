from hashlib import sha256 as HashBytes
from json import loads as LoadJson
from pathlib import Path as FilePath
from typing import cast as CastValue

from tests.Convert.Integration.Fusion.SpanMeasurement.BindMetricCase import (
    EncodeProofJson,
    RebindStageMut,
)
from tests.Convert.Integration.Fusion.SpanMeasurement.ReadMetricSeal import (
    ReadSealedFile,
    RedEvidencePath,
)

# the independent discovery and holdout each require their own original neutral candidate and receipt hashes
KDirectPins = {
    "Blue": (
        "2b985771eeed0ed209ad2ff423dbe59170e82c7db50442a6cd927d6c3bea9336",
        "0454ebb1429c50a67c9ce67390a832e141025ecc6b97aa8b9588c74d3fae5106",
        "a50193e54e29e9f73b6f78738495b34ab6573afaa9a298b128d34ef6a064819c",
    ),
    "Green": (
        "b459547cffd0f22a977bd857cb2e5c104f3fce41da654f63133dd254c4a8ae8e",
        "23f2faa5f5d4516f79101df9c45c6d0978d05f08d99d76f30a992c9a4200daba",
        "5360a602c4ab213de75b401acf28881512d1814a08a07ed5664721bd43f92b8b",
    ),
}


# the research fixture retains each measured artifact under its original digest
def ReadDirectSeal(CaseName: str) -> tuple[bytes, bytes, bytes, dict[str, bytes]]:
    Directory = (
        FilePath(__file__).resolve().parents[5]
        / "re/Fusion/SwarmSpanNativeAudit/SpanPreparation/Publication"
        / f"{CaseName}DirectEvidence"
    )
    SourceHash, CandidateHash, ReceiptHash = KDirectPins[CaseName]
    Source = ReadSealedFile(Directory / "Source.json", SourceHash)
    Candidate = ReadSealedFile(Directory / "Candidate.f3d", CandidateHash)
    Receipt = ReadSealedFile(Directory / "Receipt.json", ReceiptHash)
    Manifest: dict[str, object] = LoadJson(Receipt)
    ArtifactPins = CastValue(dict[str, str], Manifest["artifacts"])
    assert len(ArtifactPins) == 39 and Manifest["candidate_sha256"] == CandidateHash
    Evidence = {
        NameValue: ReadSealedFile(RedEvidencePath(Directory, NameValue), Digest)
        for NameValue, Digest in ArtifactPins.items()
    }
    return Source, Candidate, Receipt, Evidence


# a coherent transport mutation tests model bounds after every changed hash has been rebound
def RehashBlueBox(
    Receipt: bytes, Evidence: dict[str, bytes]
) -> tuple[bytes, dict[str, bytes]]:
    StageName = "ControlBefore-NativeStage.json"
    TransferName = "ControlBefore-Transport.json"
    Native: dict[str, object] = LoadJson(Evidence[StageName])
    Observations = CastValue(dict[str, dict[str, object]], Native["observations"])
    MoveBlueBoxMut(Observations["authored"])
    Stage = EncodeProofJson(Native)
    Transfer: dict[str, object] = LoadJson(Evidence[TransferName])
    RebindStageMut(Transfer, Stage)
    Changes = {StageName: Stage, TransferName: EncodeProofJson(Transfer)}
    Manifest: dict[str, object] = LoadJson(Receipt)
    ArtifactPins = CastValue(dict[str, str], Manifest["artifacts"])
    ArtifactPins.update(
        {
            NameValue: HashBytes(Payload).hexdigest()
            for NameValue, Payload in Changes.items()
        }
    )
    return EncodeProofJson(Manifest), {**Evidence, **Changes}


# all three copies of the ordinary box must represent the same adversarial measurement
def MoveBlueBoxMut(Observation: dict[str, object]) -> None:
    (BodyValue,) = CastValue(list[dict[str, object]], Observation["bodies"])
    Upper = CastValue(list[float], BodyValue["max_cm"])
    Upper[2] += 1e-4
    Geometry = CastValue(
        dict[str, list[list[str]]], Observation["independent_geometry_channels"]
    )
    Geometry["bbox_cm_hex"][1][2] = Upper[2].hex()
    Literal = CastValue(
        dict[str, dict[str, dict[str, list[str]]]], Observation["literal_measurement"]
    )
    Literal["actual"]["cap_cm"]["body_bounds"][1] = Upper[2].hex()
