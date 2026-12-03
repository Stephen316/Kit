from math import isfinite as IsFinite
from re import fullmatch as FullMatch
from typing import cast as CastValue


# native direct literals need exact centimeter evaluation to preserve editable cap stations
def EvaluatePlainMm(Expression: str) -> float:
    if (
        not isinstance(CastValue(object, Expression), str)
        or FullMatch(r"(?:0|[1-9][0-9]*)(?:\.[0-9]+)? mm", Expression) is None
    ):
        raise ValueError("Expected a positive plain-mm decimal literal")
    Value = float(Expression[:-3]) * 0.1
    if Value <= 0 or not IsFinite(Value * 10):
        raise ValueError("Plain-mm literal cannot represent a positive finite extent")
    return Value
