from math import copysign as CopySign

from interchange.serialization.EncodeData import ToData
from interchange.serialization.WireData import KWireData


# neutral structural comparisons must distinguish flags and signed floating point values
def IsExactSpanData(Actual: KWireData, Expected: KWireData) -> bool:
    if isinstance(Actual, dict) and isinstance(Expected, dict):
        return Actual.keys() == Expected.keys() and all(
            IsExactSpanData(Value, Expected[Field]) for Field, Value in Actual.items()
        )
    if isinstance(Actual, list) and isinstance(Expected, list):
        return len(Actual) == len(Expected) and all(
            IsExactSpanData(LeftValue, RightValue)
            for LeftValue, RightValue in zip(Actual, Expected)
        )
    if isinstance(Actual, bool) or isinstance(Expected, bool):
        return Actual is Expected
    if isinstance(Expected, int):
        return isinstance(Actual, int) and Actual == Expected
    if isinstance(Expected, float) and isinstance(Actual, (int, float)):
        return Actual == Expected and CopySign(1.0, Actual) == CopySign(1.0, Expected)
    return Actual == Expected


# the wire shape includes model types and extras while allowing equal unit numbers
def CheckSpanShape(Actual: object, Expected: object, Domain: str) -> None:
    if not IsExactSpanData(ToData(Actual), ToData(Expected)):
        raise ValueError(f"Fusion span does not preserve the supplied {Domain}")
