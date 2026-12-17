from math import isfinite as IsFinite


# endpoint subtraction explains cancellation without accepting arbitrary nearby cache values
def IsAxialCache(
    Cached: float,
    Metres: float,
    Points: tuple[float, ...],
    Vectors: tuple[float, ...],
) -> bool:
    if not all(IsFinite(Value) for Value in (Cached, Metres, *Points, *Vectors)):
        return False
    Active = [Index for Index in range(3) if Vectors[Index] != 0]
    if len(Active) != 1 or Metres <= 0:
        return False
    AxisIndex = Active[0]
    Normal = Vectors[AxisIndex]
    if abs(Normal) != 1 or any(
        Points[Index] != Points[Index + 3] for Index in range(3) if Index != AxisIndex
    ):
        return False
    Start = Points[AxisIndex]
    Endpoint = Points[AxisIndex + 3]
    Signed = Normal * Metres
    return (
        (Endpoint == Start + Signed or Start == Endpoint - Signed)
        and (Endpoint - Start) * Normal > 0
        and Cached == abs(Endpoint - Start)
    )
