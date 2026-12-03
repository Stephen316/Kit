from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
from convert.Formats.Fusion.DocumentCodec.EmitParsed import EmitParsed
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument
from convert.Formats.Fusion.EntityCodec.Model.ValueSeries import ValueSeries
from convert.Formats.Fusion.EntityCodec.Model.ValueTypes import KEntityValue
from tests.Convert.Api.Fusion.Native.ChangeNative import ChangeField


# corrupting one reciprocal link in an emitted archive keeps all unrelated bytes under normal typed encoding
def BreakSpanOwner(Payload: bytes, CaseName: str) -> bytes:
    Model = ReadDocument(Payload)
    Graph = BuildGraph(Model)
    Feature = SelectExtrusion(Graph)
    if CaseName == "owner":
        Target = Feature.Along
        FieldName = "rrOwnerFeature"
        Value = Feature.Sketch.Fields["rDcNode"]
    elif CaseName == "result":
        Target = Feature.Extrude
        FieldName = "dcBodies"
        Value = ValueSeries[KEntityValue](())
    elif CaseName == "body_owner":
        Target = Feature.DcBody
        FieldName = "rOwnFeature"
        Value = Feature.Sketch.Fields["rDcNode"]
    else:
        Target = Graph.Resolve(Feature.Along.Fields["parameter"])
        FieldName = "dcParameter"
        Value = Feature.Extrude.Fields["rTaperAngle"]
    return EmitParsed(ChangeField(Model, Target.ObjectId, FieldName, Value))
