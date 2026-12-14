from interchange.Features.FeatureExtrude import ExtrudeEnd

from convert.adapters.solidworks.Core.Extrusion.ReadEndMode import ReadEndMode


# chamfer distances do not establish extrusion ends while other undecoded termination contexts must remain visible
def ReadLengthAttrs(
    KindValue: str,
    LengthMm: float | None,
    CodeValue: int | None,
    IsReversed: bool,
) -> dict[str, object]:
    if LengthMm is None:
        return {}
    Result: dict[str, object] = {
        "length_mm": LengthMm,
        "direction_multiplier": (
            -1 if KindValue in {"cut", "revolve_cut", "hole"} or IsReversed else 1
        ),
    }
    if CodeValue is not None or KindValue != "chamfer":
        EndValue = ReadEndMode(CodeValue)
        Result["end_condition"] = (
            EndValue.value if isinstance(EndValue, ExtrudeEnd) else EndValue
        )
    return Result
