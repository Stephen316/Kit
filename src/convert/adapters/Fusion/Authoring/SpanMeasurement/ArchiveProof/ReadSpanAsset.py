from convert.Formats.Fusion.MaterialCodec.Models.MaterialAsset import MaterialAsset
from convert.Formats.Fusion.MaterialCodec.Models.PropertyValue import PropertyValue


# typed fields must remain unique before their saved order can be disregarded
def AssetFields(Fields: tuple[PropertyValue, ...]) -> dict[str, PropertyValue]:
    Result = {Field.FieldName: Field for Field in Fields}
    if len(Result) != len(Fields):
        raise ValueError("Fusion span material has duplicated typed fields")
    return Result


# reference lookup must select a unique asset before comparing its content
def RequireAsset(
    Assets: dict[str, MaterialAsset], Identity: str, RoleName: str
) -> MaterialAsset:
    Asset = Assets.get(Identity)
    if Asset is None or Asset.AssetRole != RoleName:
        raise ValueError("Fusion span material reference has an incompatible role")
    return Asset


# the structural and intrinsic assets must originate in the selected physical material
def ReadSpanAspect(
    Physical: MaterialAsset, Assets: dict[str, MaterialAsset]
) -> tuple[MaterialAsset, MaterialAsset]:
    Field = AssetFields(Physical.Properties).get("physmat_aspects")
    Links = Field.Connections if Field is not None else None
    if (
        Field is None
        or Field.Value is not None
        or Links is None
        or Links.Enabled is not True
    ):
        raise ValueError("Fusion span physical material has no enabled aspects")
    if len(Links.Targets) != 2 or len(set(Links.Targets)) != 2:
        raise ValueError("Fusion span material requires two unique owned aspects")
    Structural, Intrinsic = Links.Targets
    return (
        RequireAsset(Assets, Structural, "Structural"),
        RequireAsset(Assets, Intrinsic, "materialappearance"),
    )
