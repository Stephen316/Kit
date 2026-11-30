from convert.adapters.Fusion.Native.FixedPrism.ReadSnapCaches import ReadSnapCaches
from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
from convert.adapters.Fusion.Native.Graph.GraphChecks import ResolveField
from convert.adapters.Fusion.Native.Graph.GraphValues import SeriesItems
from convert.adapters.Fusion.Native.Graph.IntegerValue import IntegerValue
from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
from convert.Formats.Fusion.DocumentCodec.Model.DocumentModel import DocumentModel
from convert.Formats.Fusion.EntityCodec.Model.ValueSeries import ValueSeries
from tests.Convert.Api.Fusion.Native.ChangeNative import ChangeField


# coordinated labels distinguish design passive identities from unchanged snapshot record addresses
def RelabelSnap(Model: DocumentModel) -> DocumentModel:
    Graph = BuildGraph(Model)
    Context = SelectExtrusion(Graph)
    Serializer = Graph.OneClass("BRepSerializer")
    Generator = ResolveField(
        Graph, Serializer, "topEntityPIDGenerator", "PassiveIdGenerator"
    )
    ToolNode, Region = ReadSnapCaches(Graph, Context, Model.Asset.AssetId)
    Highest = max(
        IntegerValue(Value) for Value in SeriesItems(Generator.Fields["scanOrderIndex"])
    )
    Labels = (Highest + 11, Highest + 23, Highest + 37)
    for NodeValue, FieldName, LabelValue in (
        (ToolNode, "cachedEntityId", Labels[0]),
        (Region, "cachedEntityId", Labels[1]),
        (Context.Sketch, "bodyId", Labels[2]),
    ):
        Model = ChangeField(Model, NodeValue.ObjectId, FieldName, LabelValue)
    Model = ChangeField(
        Model, Generator.ObjectId, "scanOrderIndex", ValueSeries(Labels)
    )
    return ChangeField(Model, Generator.ObjectId, "nextId", max(Labels) + 1)
