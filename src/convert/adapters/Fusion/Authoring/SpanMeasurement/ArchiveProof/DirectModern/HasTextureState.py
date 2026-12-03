from convert.adapters.Fusion.Native.Graph.GraphValues import MappingItems, NumberValue
from convert.adapters.Fusion.Native.Graph.NativeGraph import NativeGraph
from convert.adapters.Fusion.Native.Graph.NativeNode import NativeNode
from convert.Formats.Fusion.EntityCodec.Model.MatrixValue import MatrixValue
from convert.Formats.Fusion.EntityCodec.Model.ValueObject import ValueObject
from convert.Formats.Fusion.EntityCodec.Model.ValueStruct import ValueStruct
from convert.Formats.Fusion.EntityCodec.Model.ValueTypes import KEntityValue
from convert.Formats.Fusion.SegmentCodec.Features.Model.LocalRef import LocalRef

# the typed texture records in the measured texture free body start with identical base fields
KBaseFields = {
    "axis",
    "bakedTransformInGeometry",
    "textureMappingBoundingBox",
    "textureMappingTransform",
}


# a typed point must preserve unique finite xyz values including the sign of zero
def PointBits(Value: KEntityValue) -> tuple[str, ...]:
    if not isinstance(Value, ValueStruct) or tuple(
        Field.FieldName for Field in Value.Fields
    ) != ("x", "y", "z"):
        raise ValueError("Fusion direct texture mapping has an invalid point")
    return tuple(NumberValue(Field.Value).hex() for Field in Value.Fields)


# the three texture roles must share a well formed bounding cache in each saved state
def CheckBase(NodeValue: NativeNode, Extra: set[str]) -> tuple[tuple[str, ...], ...]:
    Fields = NodeValue.Fields
    if (
        set(Fields) != KBaseFields | Extra
        or sum(len(Group.Fields) for Group in NodeValue.Groups) != len(Fields)
        or any(Group.Opaque is not None for Group in NodeValue.Groups)
        or PointBits(Fields["axis"]) != ("0x0.0p+0",) * 3
        or Fields["bakedTransformInGeometry"] != MatrixValue(None)
        or Fields["textureMappingTransform"] != MatrixValue(None)
    ):
        raise ValueError("Fusion direct texture mapping has unsupported fields")
    Limits = Fields["textureMappingBoundingBox"]
    if not isinstance(Limits, ValueObject) or len(Limits.Groups) != 1:
        raise ValueError("Fusion direct texture mapping has an invalid bounds object")
    (GroupValue,) = Limits.Groups
    if (
        GroupValue.ClassGuid.upper() != "5A484388-9F39-4745-80CE-FACDA0029438"
        or GroupValue.Opaque is not None
        or tuple(Field.FieldName for Field in GroupValue.Fields) != ("max", "min")
    ):
        raise ValueError("Fusion direct texture mapping has unsupported bounds fields")
    Upper, Lower = (PointBits(Field.Value) for Field in GroupValue.Fields)
    if any(
        float.fromhex(Start) > float.fromhex(Finish)
        for Start, Finish in zip(Lower, Upper, strict=True)
    ):
        raise ValueError("Fusion direct texture mapping has reversed bounds")
    return Lower, Upper


# a saved body may own only the observed inactive assembly and wood mapping layers
def HasTextureState(Graph: NativeGraph, BodyValue: NativeNode) -> bool:
    RootRef = BodyValue.Fields["textureMapping"]
    Mappings = {
        Value.Identity
        for Value in Graph.Nodes.values()
        if Value.ClassName.endswith("TextureMapping")
    }
    if RootRef is None and not Mappings:
        return False
    if not isinstance(RootRef, LocalRef):
        raise ValueError("Fusion direct texture mapping has no local body owner")
    Layer = Graph.Resolve(RootRef, BodyValue.SegmentId)
    Fields = Layer.Fields
    if (
        Layer.ClassName != "LayeredTextureMapping"
        or type(Fields.get("activeLayer")) is not int
        or Fields["activeLayer"] != 0
    ):
        raise ValueError(
            "Fusion direct texture mapping has an unsupported active layer"
        )
    Links = MappingItems(Fields["layers"])
    if tuple(LayerLink.First for LayerLink in Links) != (2, 3) or any(
        type(LayerLink.First) is not int or not isinstance(LayerLink.Second, LocalRef)
        for LayerLink in Links
    ):
        raise ValueError("Fusion direct texture mapping has unsupported layer links")
    Assembly, WoodMapping = (
        Graph.Resolve(LayerLink.Second, Layer.SegmentId) for LayerLink in Links
    )
    if (
        Assembly.ClassName != "ASMTextureMapping"
        or WoodMapping.ClassName != "ProceduralWoodTextureMapping"
        or Mappings != {Layer.Identity, Assembly.Identity, WoodMapping.Identity}
    ):
        raise ValueError("Fusion direct texture mapping has an unsupported owner graph")
    Bounds = CheckBase(Layer, {"activeLayer", "layers"})
    if (
        CheckBase(Assembly, set()) != Bounds
        or CheckBase(WoodMapping, {"bordFaceAxis", "origin", "originInitilized"})
        != Bounds
        or PointBits(WoodMapping.Fields["bordFaceAxis"]) != ("0x0.0p+0",) * 3
        or type(WoodMapping.Fields["originInitilized"]) is not bool
        or len(PointBits(WoodMapping.Fields["origin"])) != 3
    ):
        raise ValueError("Fusion direct texture mapping has inconsistent layer state")
    return True
