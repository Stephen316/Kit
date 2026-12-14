from dataclasses import replace as Replace

from convert.adapters.solidworks.Core.Dimensions.Move.IsMoveRounding import (
    IsMoveRounding,
)
from convert.adapters.solidworks.Core.LinearDisplay import LinearDisplay
from convert.adapters.solidworks.Core.NativeDimension import NativeDimension
from convert.adapters.solidworks.Core.NativeScalar import NativeScalar


# unique owned translation scalars preserve coordinates lost by metric display rounding
def ReadMoveLength(
    Dimension: NativeDimension,
    Scalars: tuple[NativeScalar, ...],
    Display: LinearDisplay | None,
    Stream: str,
) -> NativeDimension:
    if (
        Dimension.native_offset is not None
        or Dimension.kind != "length"
        or Dimension.name not in {"D1", "D2", "D3"}
        or Display is None
        or Display.UnitName != "mm"
        or Display.Decimals is None
        or len(Scalars) != 1
    ):
        return Dimension
    Scalar = Scalars[0]
    if (
        Scalar.name != Dimension.name
        or Scalar.object_id is None
        or Scalar.role not in {"native", "driving"}
        or not IsMoveRounding(Dimension.source_text, Scalar.value, Display.Decimals)
    ):
        return Dimension
    return Replace(
        Dimension,
        value_mm=Scalar.value * 1000,
        native_value=Scalar.value,
        native_offset=Scalar.value_offset,
        native_role=Scalar.role,
        native_stream=Stream,
        operands=Scalar.operands,
    )
