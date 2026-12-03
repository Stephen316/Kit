from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    ProofFloat,
    ProofList,
    ProofMap,
    RequireProof,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanRequest import (
    SpanRequest,
)


# tasks and raw native states share the exact four owned parameter bindings
def CheckParameters(
    Values: object, Request: SpanRequest, Along: float, Against: float
) -> None:
    Drivers = (
        ("d1", "AlongDistance", "mm", Request.AlongExpression, Along),
        ("d2", "TaperAngle", "deg", Request.TaperExpression, 0.0),
        ("d3", "AgainstDistance", "mm", Request.AgainstExpression, Against),
        ("d4", "Side2TaperAngle", "deg", Request.SecondTaperExpression, 0.0),
    )
    Parameters = ProofList(Values, 4, "native parameters")
    for Value, (NameValue, RoleName, UnitName, Literal, Number) in zip(
        Parameters, Drivers, strict=True
    ):
        RowValue = ProofMap(
            Value, {"name", "role", "unit", "expression", "value"}, NameValue
        )
        RequireProof(
            (
                RowValue["name"],
                RowValue["role"],
                RowValue["unit"],
                RowValue["expression"],
            )
            == (NameValue, RoleName, UnitName, Literal)
            and ProofFloat(RowValue["value"], NameValue).hex() == Number.hex(),
            f"native {NameValue} driver",
        )
