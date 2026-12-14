from collections import Counter

from convert.adapters.solidworks.Core.Dimensions.Move.ReadMoveLength import (
    ReadMoveLength,
)
from convert.adapters.solidworks.Core.Inch.IndexInch import IndexInch
from convert.adapters.solidworks.Core.LinearDisplay import LinearDisplay
from convert.adapters.solidworks.Core.NativeDimension import NativeDimension
from convert.adapters.solidworks.Core.NativeScalar import NativeScalar


# duplicate coordinate identities must retain ambiguity instead of selecting a convenient scalar
def ReadMoveDims(
    Dimensions: tuple[NativeDimension, ...],
    Scalars: tuple[NativeScalar, ...],
    Display: LinearDisplay | None,
    Stream: str,
    MatchesOwner: bool,
) -> tuple[NativeDimension, ...]:
    if not MatchesOwner:
        return Dimensions
    Occurrences = Counter(Dimension.name for Dimension in Dimensions)
    ByName = IndexInch(Scalars)
    return tuple(
        (
            ReadMoveLength(Dimension, ByName.get(Dimension.name, ()), Display, Stream)
            if Occurrences[Dimension.name] == 1
            else Dimension
        )
        for Dimension in Dimensions
    )
