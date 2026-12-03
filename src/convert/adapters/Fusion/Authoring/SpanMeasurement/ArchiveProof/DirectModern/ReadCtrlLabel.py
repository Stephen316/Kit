from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanShape import (
    CheckSpanShape,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.ReadSpanAsset import (
    AssetFields,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.ReadSpanProof import (
    ReadSpanProof,
)
from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
from convert.adapters.Fusion.Native.Graph.GraphValues import ObjectFields, TextValue
from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
from convert.adapters.Fusion.Native.Projection.ReadMaterial import ReadMaterial
from convert.adapters.Fusion.Native.Projection.ReadMaterial import RequireAsset
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanRequest import (
    SpanRequest,
)
from convert.Formats.Fusion.DocumentCodec.Reading.Materials.BindMaterials import (
    BindMaterials,
)
from convert.Formats.Fusion.SegmentCodec.Features.Model.LocalRef import LocalRef


# an empty control label can only use the typed ui name of the body selected physical asset
def ReadCtrlLabel(Payload: bytes, Digest: str, Request: SpanRequest) -> tuple[str, str]:
    Native = ReadSpanProof(Payload, Digest)
    Graph = BuildGraph(Native)
    Context = SelectExtrusion(Graph)
    Projected = ReadMaterial(Graph, Context, Native)
    Expected = Request.Material
    Color = Expected.Color
    CheckSpanShape(
        (
            Projected.name,
            Projected.Density,
            Projected.ColorValue,
        ),
        (
            Expected.NameValue,
            Expected.Density,
            (Color.RedValue, Color.GreenValue, Color.BlueValue, Color.AlphaValue),
        ),
        "saved independent control physical name density and effective color",
    )
    Physical = ObjectFields(Context.BodyNode.Fields["physicalMaterial"])
    Manager = Physical["ProteinAssetManager"]
    if not isinstance(Manager, LocalRef):
        raise ValueError("Fusion direct control has no local material manager")
    Package = BindMaterials(Native).get(Manager.ObjectId)
    if Package is None:
        raise ValueError("Fusion direct control has no body owned material package")
    Identity = TextValue(Physical["assetReference"])
    Asset = RequireAsset(Package, Identity)
    Properties = AssetFields(Asset.Properties)
    Definitions = AssetFields(Asset.Definitions)
    Label = Properties.get("physmat_Label")
    UiName = Definitions.get("UIName")
    if (
        Asset.AssetRole != "physicalmaterial"
        or Asset.InstanceId != Identity
        or not Asset.DefinitionId
        or Label is None
        or Label.Value != ""
        or UiName is None
        or UiName.Value != Expected.NameValue
    ):
        raise ValueError(
            "Fusion direct control label has no exact saved ui name witness"
        )
    return Asset.DefinitionId, Expected.NameValue
