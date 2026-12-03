from math import isfinite as IsFinite

from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanShape import (
    CheckSpanShape,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.EvaluatePlainMm import (
    EvaluatePlainMm,
)
from interchange.Enums.EnumValues import ValueKind
from interchange.Records.RecordParameter import Expression, Parameter, ParameterValue


# literal source and evaluated amount must agree without changing editable roles
def ReadSpanDriver(
    ParameterValueIn: Parameter,
    OwnerId: str,
    RoleName: str,
    NativeName: str,
    Angular: bool,
    Native: bool,
) -> tuple[str, float]:
    DriverExpr = ParameterValueIn.expression
    if DriverExpr is None or DriverExpr.language not in (
        ("fusion",) if Native else ("kit", "fusion")
    ):
        raise ValueError("Fusion span requires explicit literal driving expressions")
    SourceText = DriverExpr.source
    if Angular:
        if SourceText != "0.0 deg":
            raise ValueError("Fusion span requires two exact zero taper expressions")
        Amount = 0.0
    else:
        Amount = EvaluatePlainMm(SourceText) * 10
        if not IsFinite(Amount) or Amount <= 0:
            raise ValueError("Fusion span requires two positive distance expressions")
    Expected = Parameter(
        ParameterValueIn.id,
        RoleName,
        ParameterValue(
            Amount,
            ValueKind.KAngle if Angular else ValueKind.KLength,
            "rad" if Angular else "mm",
        ),
        expression=Expression(SourceText, language=DriverExpr.language),
        owner_id=OwnerId,
        attributes={"comment": "", "native_name": NativeName} if Native else {},
    )
    CheckSpanShape(ParameterValueIn, Expected, f"owned {RoleName} driver")
    return SourceText, Amount


# the model and strict projection use the same four separate feature inputs
def ReadSpanParams(
    Parameters: tuple[Parameter, ...], OwnerId: str, Native: bool
) -> tuple[tuple[str, float], tuple[str, float], tuple[str, float], tuple[str, float]]:
    Along, Taper, Against, Second = Parameters
    AlongValue = ReadSpanDriver(Along, OwnerId, "d1", "AlongDistance", False, Native)
    TaperValue = ReadSpanDriver(Taper, OwnerId, "d2", "TaperAngle", True, Native)
    AgainstValue = ReadSpanDriver(
        Against, OwnerId, "d3", "AgainstDistance", False, Native
    )
    SecondValue = ReadSpanDriver(Second, OwnerId, "d4", "Side2TaperAngle", True, Native)
    if AlongValue[1] == AgainstValue[1]:
        raise ValueError("Fusion span requires unequal positive distances")
    return AlongValue, TaperValue, AgainstValue, SecondValue
