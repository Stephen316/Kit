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
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.EvaluatePlainMm import (
    EvaluatePlainMm,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SymSpanRequest import (
    SymSpanRequest,
)
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument


# strict projection alone cannot establish equal bits in reciprocal drivers and physical cap carriers
def CheckSymWire(Payload: bytes, Request: SymSpanRequest) -> None:
    Model = ReadDocument(Payload)
    Graph = BuildGraph(Model)
    Context = SelectExtrusion(Graph)
    Amount = EvaluatePlainMm(Request.AlongExpression)
    Bindings = (
        (Context.Along, Request.AlongExpression, Amount),
        (Context.Taper, Request.TaperExpression, 0.0),
    )
    for Binding, LiteralText, Value in Bindings:
        Parameter = Graph.Resolve(Binding.Fields["parameter"])
        if (
            Parameter.Fields["expression"] != LiteralText
            or NumberValue(Binding.Fields["value"]).hex() != Value.hex()
            or NumberValue(Parameter.Fields["value"]).hex() != Value.hex()
        ):
            raise ValueError(
                "Prepared symmetric span does not preserve exact literal wire values"
            )
    History = Model.Bodies[0].History
    Snapshot = Model.Snapshots[0].Snapshot
    if not isinstance(History, JournalModel) or not isinstance(Snapshot, GeometryState):
        raise ValueError("Prepared symmetric span requires typed history and snapshot")
    Station = Amount / 2 if Request.SideMode == "symmetric_full" else Amount
    CheckSpanCaps(History.Entities, -Station, Station, False)
    CheckSpanCaps(Snapshot.Entities, -Station, Station, True)
