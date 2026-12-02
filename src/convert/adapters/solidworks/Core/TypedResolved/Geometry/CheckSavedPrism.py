from math import dist as Distance

from convert.adapters.solidworks.Core.Partition.PartMassRings import ReadMassRings
from convert.adapters.solidworks.Core.Partition.PartTopology import LinearPartBox
from interchange.brep.Topology.BrepModel import BrepModel
from interchange.geometry.Models.Transform import KTransformIdentity
from interchange.geometry.Models.VectorSpace import SpaceVector


# the typed source and the selected partition must agree on each directed face ring
def IsSameRing(First: tuple[SpaceVector, ...], Second: tuple[SpaceVector, ...]) -> bool:
    return len(First) == len(Second) and any(
        all(
            Distance(
                (LeftPoint.x, LeftPoint.y, LeftPoint.z),
                (RightPoint.x, RightPoint.y, RightPoint.z),
            )
            <= 1e-7
            for LeftPoint, RightPoint in zip(
                First, Second[Index:] + Second[:Index], strict=True
            )
        )
        for Index in range(len(Second))
    )


# agreement on dimensions alone cannot qualify stale or differently oriented cached geometry
def CheckSavedPrism(Actual: BrepModel, Expected: BrepModel) -> None:
    if (
        len(Actual.bodies) != 1
        or Actual.bodies[0].transform != KTransformIdentity
        or Actual.bodies[0].wire_ids
        or Actual.bodies[0].vertex_ids
        or Actual.wires
        or len(Actual.regions) != 1
        or Actual.bodies[0].region_ids != (Actual.regions[0].id,)
        or len(Actual.edges) != len(Expected.edges)
        or len(Actual.vertices) != len(Expected.vertices)
        or any(len(FaceValue.loop_ids) != 1 for FaceValue in Actual.faces)
        or LinearPartBox(Actual) is None
        or Actual.validate(frozenset())
    ):
        raise ValueError("selected partition is not a complete ordinary planar prism")
    Rings = ReadMassRings(Expected)
    ActualRings = ReadMassRings(Actual)
    Matches = tuple(
        tuple(
            Index for Index, Other in enumerate(Rings) if IsSameRing(RingValue, Other)
        )
        for RingValue in ActualRings
    )
    if (
        len(Matches) != len(Rings)
        or any(len(Match) != 1 for Match in Matches)
        or len(set(Matches)) != len(Rings)
    ):
        raise ValueError("selected partition does not match the typed blind prism")
