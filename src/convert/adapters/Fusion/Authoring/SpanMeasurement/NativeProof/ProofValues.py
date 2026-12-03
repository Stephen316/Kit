from hashlib import sha256 as HashBytes
from math import isfinite as IsFinite
from re import fullmatch as FullMatch
from typing import cast as CastValue


# native proof failures must propagate through the same export refusal as invalid preparation
def RequireProof(Condition: bool, Label: str) -> None:
    if not Condition:
        raise ValueError(f"Fusion span native proof disagrees at {Label}")


# object keys stay validated even when a caller supplies a decoded sdk mapping
def ProofObject(Value: object, Label: str) -> dict[str, object]:
    if not isinstance(Value, dict) or any(
        not isinstance(KeyValue, str)
        for KeyValue in CastValue(dict[object, object], Value)
    ):
        raise ValueError(f"Fusion span native proof has invalid {Label} fields")
    return CastValue(dict[str, object], Value)


# exact object keys prevent ambiguous custody fields and silently excluded observations
def ProofMap(Value: object, Fields: set[str], Label: str) -> dict[str, object]:
    Object = ProofObject(Value, Label)
    if Object.keys() != Fields:
        raise ValueError(f"Fusion span native proof has invalid {Label} fields")
    return Object


# literal source and identifiers must remain strings throughout the proof
def ProofText(Value: object, Label: str) -> str:
    if not isinstance(Value, str) or not Value:
        raise ValueError(f"Fusion span native proof has invalid {Label} text")
    return Value


# booleans are distinct from numeric counters and clock values in native evidence
def ProofInt(Value: object, Label: str) -> int:
    if not isinstance(Value, int) or isinstance(Value, bool):
        raise ValueError(f"Fusion span native proof has invalid {Label} integer")
    return Value


# native numbers compare as binary64 and may never carry nonfinite values
def ProofFloat(Value: object, Label: str) -> float:
    if not isinstance(Value, (int, float)) or isinstance(Value, bool):
        raise ValueError(f"Fusion span native proof has invalid {Label} number")
    try:
        Number = float(Value)
    except OverflowError as Error:
        raise ValueError(
            f"Fusion span native proof has invalid {Label} number"
        ) from Error
    RequireProof(IsFinite(Number), Label)
    return Number


# source and custody records use only full lowercase hexadecimal identifiers
def ProofHex(Value: object, Length: int, Label: str) -> str:
    Result = ProofText(Value, Label)
    RequireProof(FullMatch(f"[0-9a-f]{{{Length}}}", Result) is not None, Label)
    return Result


# all compared artifact hashes derive from immutable bytes rather than receipt claims
def ProofDigest(Payload: bytes) -> str:
    return HashBytes(Payload).hexdigest()


# native list cardinality is part of the observed graph
def ProofList(Value: object, Count: int, Label: str) -> list[object]:
    if not isinstance(Value, list) or len(CastValue(list[object], Value)) != Count:
        raise ValueError(f"Fusion span native proof has invalid {Label} count")
    return CastValue(list[object], Value)
