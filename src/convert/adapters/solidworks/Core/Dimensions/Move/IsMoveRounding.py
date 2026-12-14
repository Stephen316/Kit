from decimal import (
    Context,
    Decimal,
    ROUND_HALF_UP as RoundHalfUp,
    localcontext as LocalContext,
)
from math import isfinite as IsFinite
from re import fullmatch as FullMatch


# saved display precision corroborates exact binary coordinates without substituting printed values
def IsMoveRounding(TextValue: str, NativeValue: float, Decimals: int) -> bool:
    if (
        not 0 <= Decimals <= 12
        or not IsFinite(NativeValue)
        or abs(NativeValue) >= 1e9
        or not FullMatch(r"[+-]?[0-9]{1,12}(?:[.][0-9]{1,12})?", TextValue.strip())
    ):
        return False
    Fraction = TextValue.strip().partition(".")[2].rstrip("0")
    if len(Fraction) > Decimals:
        return False
    with LocalContext(Context(prec=34, rounding=RoundHalfUp)):
        Exact = Decimal(str(NativeValue)) * 1000
        return Exact.quantize(Decimal(1).scaleb(-Decimals)) == Decimal(
            TextValue.strip()
        )
