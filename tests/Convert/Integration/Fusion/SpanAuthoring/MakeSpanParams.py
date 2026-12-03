from interchange.Enums.EnumValues import ValueKind
from interchange.Records.RecordParameter import Expression, Parameter, ParameterValue

# these independently rounded values distinguish binary multiplication from plain division on both inputs
KAlongMm = 14.123000000000001

# the second driver keeps its own fractional expression and distinct cap station
KAgainstMm = 32.4125


# the test fixture supplies all four owned controls without reading or projecting a native archive
def MakeSpanParams(FeatureId: str) -> tuple[Parameter, ...]:
    Controls = (
        ("along", "d1", KAlongMm, ValueKind.KLength, "mm", "14.12300 mm"),
        ("taper", "d2", 0.0, ValueKind.KAngle, "rad", "0.0 deg"),
        ("against", "d3", KAgainstMm, ValueKind.KLength, "mm", "32.4125 mm"),
        ("second", "d4", 0.0, ValueKind.KAngle, "rad", "0.0 deg"),
    )
    return tuple(
        Parameter(
            Identity,
            NameText,
            ParameterValue(Amount, KindValue, UnitName),
            expression=Expression(Literal),
            owner_id=FeatureId,
        )
        for Identity, NameText, Amount, KindValue, UnitName, Literal in Controls
    )
