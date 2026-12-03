from convert.adapters.Fusion.Native.Graph.GraphValues import (
    MappingItems,
    ObjectFields,
    SeriesItems,
    TextValue,
)
from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
from convert.Formats.Fusion.DocumentCodec.Model.DocumentModel import DocumentModel
from convert.Formats.Fusion.DocumentCodec.Reading.Materials.BindMaterials import (
    BindMaterials,
)
from convert.Formats.Fusion.EntityCodec.Model.ValueObject import ValueObject
from convert.Formats.Fusion.EntityCodec.Model.ValueTypes import KEntityValue
from convert.Formats.Fusion.MaterialCodec.Package.Model.MaterialPackage import (
    MaterialPackage,
)
from convert.Formats.Fusion.SegmentCodec.Features.Model.LocalRef import LocalRef


# reference counts prevent materials outside the body binding from supplying appearance evidence
def CheckMatRefs(Fields: dict[str, KEntityValue], Prefix: str, Identity: str) -> None:
    RefValues = SeriesItems(Fields[Prefix + "AssetReferences"])
    Counts = SeriesItems(Fields[Prefix + "RefCountVector"])
    if (
        RefValues != (Identity,)
        or len(Counts) != 1
        or type(Counts[0]) is not int
        or Counts[0] != 1
    ):
        raise ValueError(
            "Fusion span material manager has additional or ambiguous references"
        )


# find the active body material through its real local manager and reject other owners
def FindSpanMat(
    Native: DocumentModel,
) -> tuple[MaterialPackage, dict[str, KEntityValue], dict[str, KEntityValue]]:
    Graph = BuildGraph(Native)
    Context = SelectExtrusion(Graph)
    BodyValue = Context.BodyNode
    Physical = ReadMatFields(BodyValue.Fields["physicalMaterial"])
    Visual = ReadMatFields(BodyValue.Fields["visualMaterial"])
    ManagerRef = Physical["ProteinAssetManager"]
    if (
        not isinstance(ManagerRef, LocalRef)
        or Visual["ProteinAssetManager"] != ManagerRef
        or Visual["UseCustomizedColor"] is not False
        or MappingItems(BodyValue.Fields["faceVisualMaterialByAttrTagID"])
        or ObjectFields(Context.Component.Fields["defaultPhysicalMaterial"])[
            "assetReference"
        ]
        != ""
    ):
        raise ValueError(
            "Fusion span has an unsupported body material override or owner"
        )
    Managers = BindMaterials(Native)
    if set(Managers) != {ManagerRef.ObjectId}:
        raise ValueError("Fusion span needs exactly one body material package")
    Manager = Graph.Resolve(ManagerRef)
    for RoleName, Bound in (("PhysicalMaterial", Physical), ("VisualMaterial", Visual)):
        CheckMatRefs(Manager.Fields, RoleName, TextValue(Bound["assetReference"]))
    return Managers[ManagerRef.ObjectId], Physical, Visual


# flattened reference names may only be compared after validating a complete typed group
def ReadMatFields(Source: KEntityValue) -> dict[str, KEntityValue]:
    if not isinstance(Source, ValueObject) or len(Source.Groups) != 1:
        raise ValueError("Fusion span body material needs one typed field group")
    Group = Source.Groups[0]
    Fields = ObjectFields(Source)
    if Group.Opaque is not None or len(Group.Fields) != len(Fields):
        raise ValueError("Fusion span body material group is incomplete or ambiguous")
    return Fields
