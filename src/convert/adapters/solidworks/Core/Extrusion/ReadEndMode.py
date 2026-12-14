from interchange.Features.FeatureExtrude import ExtrudeEnd
from convert.adapters.solidworks.Core.Topology import (
    KBlindEnd,
    KEndConditionCodes,
    KMidPlaneEnd,
)


# known termination intent must survive decoding without disguising unsupported native modes
def ReadEndMode(CodeValue: int | None) -> ExtrudeEnd | str:
    if CodeValue == KEndConditionCodes[KBlindEnd]:
        return ExtrudeEnd.BLIND
    if CodeValue == KEndConditionCodes[KMidPlaneEnd]:
        return ExtrudeEnd.MID_PLANE
    return f"native:{CodeValue}"
