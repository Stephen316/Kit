from json import loads as LoadJson
from math import isfinite as IsFinite


# duplicate fields could otherwise change the meaning of independently retained stage bytes
def UniqueFields(Pairs: list[tuple[str, object]]) -> dict[str, object]:
    Result: dict[str, object] = {}
    for NameValue, Value in Pairs:
        if NameValue in Result:
            raise ValueError("Fusion span native proof has repeated JSON fields")
        Result[NameValue] = Value
    return Result


# python accepts nonstandard and overflowing number forms that cannot evidence native quantities
def FiniteFloat(TextValue: str) -> float:
    Result = float(TextValue)
    if not IsFinite(Result):
        raise ValueError("Fusion span native proof has a nonfinite JSON number")
    return Result


# decode the exact retained json once and report malformed data as proof refusal
def ReadProofJson(Payload: bytes) -> object:
    try:
        return LoadJson(
            Payload.decode("utf-8"),
            object_pairs_hook=UniqueFields,
            parse_float=FiniteFloat,
            parse_constant=FiniteFloat,
        )
    except (ValueError, RecursionError) as Error:
        raise ValueError(
            "Fusion span native proof has invalid JSON evidence"
        ) from Error
