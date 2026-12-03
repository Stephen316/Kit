from convert.adapters.Fusion.Native.Graph.GraphChecks import (
    EmptyFields,
    RequireFields,
    SameNumbers,
)
from convert.adapters.Fusion.Native.Graph.GraphValues import (
    NumberValue,
    ObjectFields,
    PointCoords,
)
from convert.adapters.Fusion.Native.Graph.NativeGraph import NativeGraph
from convert.adapters.Fusion.Native.Graph.NativeNode import NativeNode
from convert.adapters.Fusion.Native.Policy.CheckClasses import CheckClasses
from convert.adapters.Fusion.Native.Policy.CheckAssembly import CheckAssembly
from convert.adapters.Fusion.Native.Policy.CheckContainers import CheckContainers
from convert.adapters.Fusion.Native.Policy.CheckExtrusion import CheckExtrusion
from convert.adapters.Fusion.Native.Policy.CheckFeature import CheckFeature
from convert.adapters.Fusion.Native.Policy.CheckPlacement import CheckPlacement
from convert.adapters.Fusion.Native.Graph.ExtrudeContext import ExtrudeContext
from convert.adapters.Fusion.Native.Graph.SketchContexts import KSketchContexts
from convert.adapters.Fusion.Native.Rectangle.RectGeometry import RectGeometry
from convert.adapters.Fusion.Native.Rectangle.RectSketchProof import RectSketchProof
from convert.Formats.Fusion.BrepCodec.Prism.Models.PrismHistory import PrismHistory
from interchange.geometry.Models.Transform import Transform


# invalid base input must fail here so public document claims remain grounded in native records
def CheckBase(
    Graph: NativeGraph,
    Context: KSketchContexts,
    Dimension: NativeNode | None = None,
    Rectangle: RectSketchProof | None = None,
    YzDatum: bool = False,
    Additional: tuple[str, ...] = (),
    FrameValue: Transform | None = None,
) -> None:
    CheckClasses(Graph, Dimension, Rectangle, Additional)
    CheckAssembly(Graph, Context)
    CheckContainers(Graph, Context)
    CheckPlacement(Graph, Context, Dimension, Rectangle, YzDatum, FrameValue=FrameValue)
    CheckFeature(Graph, Context.SketchFeature)
    Overrides = ObjectFields(Context.Component.Fields["massProperties"])
    if any(Value != -1.0 for Value in Overrides.values()):
        raise ValueError("Native component mass-property overrides are not qualified")


# invalid graph input must fail here so public document claims remain grounded in native records
def CheckGraph(
    Graph: NativeGraph,
    Context: ExtrudeContext,
    Rectangle: RectSketchProof | None = None,
    YzDatum: bool = False,
    StyleOwner: NativeNode | None = None,
    FrameValue: Transform | None = None,
    *,
    AllowOffset: bool = False,
) -> None:
    Additional = ("VMBrepRef", "ASMRecipe") if StyleOwner is not None else ()
    CheckBase(
        Graph,
        Context,
        Rectangle=Rectangle,
        YzDatum=YzDatum,
        Additional=Additional,
        FrameValue=FrameValue,
    )
    CheckFeature(Graph, Context.Extrude)
    CheckExtrusion(
        Graph, Context, YzDatum, FrameValue=FrameValue, AllowOffset=AllowOffset
    )
    Overrides = ObjectFields(Context.BodyNode.Fields["massProperties"])
    if any(Value != -1.0 for Value in Overrides.values()):
        raise ValueError("Native body mass-property overrides are not qualified")
    if StyleOwner is None:
        EmptyFields(Context.BodyNode, ("faceVisualMaterialByAttrTagID",))
    RequireFields(Context.DcBody, {"isEliminated": False})


# invalid shape input must fail here so public document claims remain grounded in native records
def CheckShape(
    Context: ExtrudeContext, Shape: RectGeometry, History: PrismHistory
) -> None:
    Height = NumberValue(Context.Along.Fields["value"]) * 10
    Model = History.Model
    SameNumbers(
        (Model.Width, Model.Depth, Model.Height, *Model.BasePoint),
        (Shape.Width, Shape.Depth, Height, *Shape.BasePoint),
    )
    Cache = ObjectFields(Context.BodyNode.Fields["cache"])
    Volume = Shape.Width * Shape.Depth * Height / 1000
    AreaValue = (
        2 * (Shape.Width * Shape.Depth + (Shape.Width + Shape.Depth) * Height) / 100
    )
    SameNumbers(
        (NumberValue(Cache["volume"]), NumberValue(Cache["area"])), (Volume, AreaValue)
    )
    SameNumbers(
        PointCoords(Cache["cog"]),
        (
            (Shape.BasePoint[0] + Shape.Width / 2) / 10,
            (Shape.BasePoint[1] + Shape.Depth / 2) / 10,
            (Shape.BasePoint[2] + Height / 2) / 10,
        ),
    )
