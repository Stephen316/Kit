from convert.adapters.Fusion.Native.Circular.DualFrames.CheckFrameOwn import (
    CheckFrameOwn,
)
from convert.adapters.Fusion.Native.Circular.DualFrames.CheckFrameRef import (
    CheckFrameRef,
)
from convert.adapters.Fusion.Native.Circular.DualFrames.ReadDualFrame import (
    ReadDualFrame,
)
from convert.adapters.Fusion.Native.DatumPrism.ReadDatumFrame import (
    KYzMatrix,
    ReadDatumFrame,
)
from convert.adapters.Fusion.Native.Graph.ExtrudeContext import ExtrudeContext
from convert.adapters.Fusion.Native.Graph.GraphChecks import ResolveField
from convert.adapters.Fusion.Native.Graph.GraphValues import NumberValue, PointCoords
from convert.adapters.Fusion.Native.Graph.IntegerValue import IntegerValue
from convert.adapters.Fusion.Native.Graph.NativeGraph import NativeGraph
from interchange.geometry.Models.Transform import KTransformIdentity, Transform


# only explicit offset sources have evidence for rotating the previously planar span profile
def ReadSpanFrame(Graph: NativeGraph, Context: ExtrudeContext) -> tuple[Transform, str]:
    Saved = Context.Plane.Fields["transform"]
    if IntegerValue(Context.Extrude.Fields["profileLocaltionType"]) != 1 or PointCoords(
        Context.Extrude.Fields["profileNormal"]
    ) == (0.0, 0.0, 1.0):
        return KTransformIdentity, "XY"
    Against = ResolveField(
        Graph, Context.Extrude, "rAgainstDistance", "DcDoubleParameter"
    )
    if NumberValue(Against.Fields["value"]) == NumberValue(
        Context.Along.Fields["value"]
    ):
        raise ValueError("Native placed offset span requires unequal side distances")
    if Saved == KYzMatrix:
        Matrix, Reference, _ = CheckFrameRef(Graph, Context, ("YZ",))
        CheckFrameOwn(Graph, Context, Matrix, Reference)
        return ReadDatumFrame(Graph, Context), "YZ"
    Frame = ReadDualFrame(Graph, Context)
    if Frame == KTransformIdentity:
        raise ValueError("Native offset normal does not select an XZ or YZ datum")
    return Frame, "XZ"
