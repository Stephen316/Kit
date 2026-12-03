from hashlib import sha256 as HashBytes
from json import dumps as DumpJson, loads as LoadJson
from typing import cast as CastValue


# all observed red masses can agree across repeated states and still contradict the model
def BindMetricCase(
    Receipt: bytes, Evidence: dict[str, bytes], Contrast: str
) -> tuple[bytes, dict[str, bytes]]:
    if Contrast == "Original":
        return Receipt, Evidence
    Manifest: dict[str, object] = LoadJson(Receipt)
    ArtifactPins = CastValue(dict[str, str], Manifest["artifacts"])
    Modified = dict(Evidence)
    StageNames = tuple(
        NameValue
        for NameValue in Evidence
        if NameValue.endswith("-NativeStage.json")
        and (Contrast == "MassCohort" or NameValue == "ControlBefore-NativeStage.json")
    )
    assert len(StageNames) == (8 if Contrast == "MassCohort" else 1)
    Changed: set[str] = set()
    for StageName in StageNames:
        TransportName = StageName.replace("-NativeStage.json", "-Transport.json")
        Native: dict[str, object] = LoadJson(Evidence[StageName])
        Transport: dict[str, object] = LoadJson(Evidence[TransportName])
        ChangeMetricMut(Native, Contrast)
        NativeBytes = EncodeProofJson(Native)
        RebindStageMut(Transport, NativeBytes)
        Modified[StageName] = NativeBytes
        Modified[TransportName] = EncodeProofJson(Transport)
        Changed.update((StageName, TransportName))
    for NameValue in Changed:
        ArtifactPins[NameValue] = HashBytes(Modified[NameValue]).hexdigest()
    assert {
        NameValue
        for NameValue in Evidence
        if Evidence[NameValue] != Modified[NameValue]
    } == Changed
    return EncodeProofJson(Manifest), Modified


# mass controls change every phase while an off axis centroid remains inside the solid bounds
def ChangeMetricMut(Native: dict[str, object], Contrast: str) -> None:
    Observations = CastValue(dict[str, dict[str, object]], Native["observations"])
    if Contrast == "Center":
        Observations = {"authored": Observations["authored"]}
    else:
        assert Contrast == "MassCohort"
    for Observation in Observations.values():
        (BodyValue,) = CastValue(list[dict[str, object]], Observation["bodies"])
        if Contrast == "Center":
            Center = CastValue(list[float], BodyValue["center_cm"])
            Lower = CastValue(list[float], BodyValue["min_cm"])
            Upper = CastValue(list[float], BodyValue["max_cm"])
            Center[0] += (Upper[0] - Lower[0]) / 8
            assert Lower[0] < Center[0] < Upper[0]
        else:
            BodyValue["mass_kg"] = CastValue(float, BodyValue["mass_kg"]) * 2


# the process transport must acknowledge the rewritten raw observation before intake can parse it
def RebindStageMut(Transport: dict[str, object], NativeBytes: bytes) -> None:
    Artifacts = CastValue(list[dict[str, object]], Transport["artifacts"])
    (RowValue,) = (Value for Value in Artifacts if Value["name"] == "NativeStage.json")
    Digest = HashBytes(NativeBytes).hexdigest()
    RowValue.update(size=len(NativeBytes), sha256=Digest)
    Transport["stage_sha256"] = Digest


# deterministic json serialization keeps exact custody hashes stable across the runners
def EncodeProofJson(Value: dict[str, object]) -> bytes:
    return (DumpJson(Value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
