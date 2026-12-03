from convert.adapters.Fusion.Authoring.SpanMeasurement.CheckSpanCaps import (
    CheckSpanCaps,
)
from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
from convert.adapters.Fusion.Native.Graph.GraphValues import NumberValue
from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
from convert.Formats.Fusion.BrepCodec.Journal.JournalModel import JournalModel
from convert.Formats.Fusion.BrepCodec.Journal.Snapshot.GeometryState import (
    GeometryState,
)
from convert.Formats.Fusion.DocumentCodec.Model.DocumentModel import DocumentModel
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanRequest import (
    SpanRequest,
)


# raw preparation checks prevent a tolerant strict projection from hiding a shifted wire value
def CheckSpanWire(
    Model: DocumentModel, Request: SpanRequest, AlongCm: float, AgainstCm: float
) -> None:
    Graph = BuildGraph(Model)
    Context = SelectExtrusion(Graph)
    Drivers = (
        (Context.Along, Request.AlongExpression, AlongCm),
        (
            Graph.Resolve(Context.Extrude.Fields["rAgainstDistance"]),
            Request.AgainstExpression,
            AgainstCm,
        ),
        (Context.Taper, Request.TaperExpression, 0.0),
        (
            Graph.Resolve(Context.Extrude.Fields["side2TaperAngle"]),
            Request.SecondTaperExpression,
            0.0,
        ),
    )
    for Binding, LiteralText, Amount in Drivers:
        Parameter = Graph.Resolve(Binding.Fields["parameter"])
        if (
            Parameter.Fields["expression"] != LiteralText
            or NumberValue(Binding.Fields["value"]).hex() != Amount.hex()
            or NumberValue(Parameter.Fields["value"]).hex() != Amount.hex()
        ):
            raise ValueError(
                "Prepared Fusion span does not preserve exact native literal values"
            )
    History = Model.Bodies[0].History
    Snapshot = Model.Snapshots[0].Snapshot
    if not isinstance(History, JournalModel) or not isinstance(Snapshot, GeometryState):
        raise ValueError("Prepared Fusion span requires a typed history and snapshot")
    CheckSpanCaps(History.Entities, -AgainstCm, AlongCm, False)
    CheckSpanCaps(Snapshot.Entities, -AgainstCm, AlongCm, True)
