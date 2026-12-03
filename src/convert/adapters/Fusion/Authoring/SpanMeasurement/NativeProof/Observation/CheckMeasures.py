from math import isclose as IsClose, pi as PiValue, ulp as UnitInLast

from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    RequireProof,
)

# the circular span oracle requires tighter agreement than the fusion api guarantees
KMetricRelative = 1e-8


# the native length floor is used only for derived spatial measurements
KLengthFloorCm = 1e-8


# independently predict native physical properties from the evaluated cylinder and authored density
def CheckMeasures(
    Metrics: tuple[float, ...],
    Center: tuple[float, ...],
    CenterXY: tuple[float, float],
    Stations: tuple[float, float],
    Radius: float,
    DensitySi: float,
) -> None:
    Lower, Upper = Stations
    Height = Upper - Lower
    Volume = PiValue * Radius * Radius * Height
    SurfaceArea = 2.0 * PiValue * Radius * (Height + Radius)
    Density = DensitySi / 1_000_000.0
    ExpectedCenter = (*CenterXY, (Lower + Upper) / 2.0)
    for Actual, Expected, Label in zip(
        Metrics[:3],
        (Volume, SurfaceArea, Volume * Density),
        (
            "model cylinder volume",
            "model cylinder area",
            "model body mass",
        ),
        strict=True,
    ):
        RequireProof(
            IsClose(Actual, Expected, rel_tol=KMetricRelative),
            Label,
        )
    Diameter = 2.0 * Radius
    for Actual, Expected, Scale in zip(
        Center, ExpectedCenter, (Diameter, Diameter, Height), strict=True
    ):
        RequireProof(
            IsClose(
                Actual,
                Expected,
                rel_tol=0.0,
                abs_tol=max(
                    KLengthFloorCm,
                    Scale * KMetricRelative,
                    8 * UnitInLast(Expected),
                ),
            ),
            "model center of mass",
        )
    MeasuredVolume, _, MeasuredMass, MeasuredDensity = Metrics
    RequireProof(
        abs(MeasuredDensity - Density) <= 8 * UnitInLast(Density),
        "model body density",
    )
    RequireProof(
        IsClose(
            MeasuredMass, MeasuredVolume * MeasuredDensity, rel_tol=KMetricRelative
        ),
        "body mass contradicts measured volume and density",
    )
