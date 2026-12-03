from math import isclose as IsClose, ulp as UnitInLast

from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.CheckMeasures import (
    KLengthFloorCm,
    KMetricRelative,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    ProofFloat,
    ProofList,
    ProofText,
    RequireProof,
)


# recorded native points use canonical finite binary64 values
def ReadPoints(Value: object, Source: str) -> tuple[tuple[str, ...], ...]:
    return tuple(
        tuple(ProofText(Scalar, Source) for Scalar in ProofList(Point, 3, Source))
        for Point in ProofList(Value, 2, Source)
    )


# reparse the exact retained hex value without normalizing its spelling or silently rounding it
def ReadBoxCoord(Value: str, Source: str) -> float:
    try:
        Actual = float.fromhex(Value)
    except (ValueError, OverflowError) as Error:
        raise ValueError(
            f"Fusion direct proof has invalid {Source} coordinate"
        ) from Error
    RequireProof(Actual.hex() == Value, Source)
    return ProofFloat(Actual, Source)


# read only derived bounds independently within the declared axis local measurement budget
def CheckApiBox(
    Value: object,
    Expected: tuple[tuple[float, ...], tuple[float, ...]],
    Scale: tuple[float, float, float],
    Source: str,
) -> tuple[tuple[str, ...], ...]:
    Recorded = ReadPoints(Value, Source)
    Lower, Upper = tuple(
        tuple(ReadBoxCoord(Scalar, Source) for Scalar in Point) for Point in Recorded
    )
    RequireProof(
        all(Minimum < Maximum for Minimum, Maximum in zip(Lower, Upper, strict=True)),
        Source,
    )
    for Actual, Target in zip((Lower, Upper), Expected, strict=True):
        for Observed, Wanted, Local in zip(Actual, Target, Scale, strict=True):
            RequireProof(
                IsClose(
                    Observed,
                    Wanted,
                    rel_tol=0.0,
                    abs_tol=max(
                        KLengthFloorCm, Local * KMetricRelative, 8 * UnitInLast(Wanted)
                    ),
                ),
                Source,
            )
    return Recorded
