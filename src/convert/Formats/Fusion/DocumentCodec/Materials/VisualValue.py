from convert.Formats.Fusion.DocumentCodec.Model.AuthorState import AuthorState
from convert.Formats.Fusion.MaterialCodec.Models.ColorValue import ColorValue


# visual value needs an explicit validity boundary so appearance references remain connected to their owning entities
def VisualValue(Author: AuthorState) -> list[dict[str, object]]:
    if Author.Materials is None:
        raise ValueError("Body appearance identity is absent")
    Identity = Author.Materials.Identity
    return MakeVisualValue(
        Author,
        Author.SpecValue.Material.Color,
        (Identity.AppearanceId, Identity.AppearanceDef),
    )


# a direct visual selection uses the same native body binding shape for either appearance owner
def MakeVisualValue(
    Author: AuthorState, Color: ColorValue, Target: tuple[str, str]
) -> list[dict[str, object]]:
    if Author.Materials is None:
        raise ValueError("Body appearance identity is absent")
    InstanceId, DefinitionId = Target
    return [
        Author.MakeGroup(
            "VisualMaterialValue",
            {
                "CustomizedColor": {
                    "red": Color.RedValue,
                    "green": Color.GreenValue,
                    "blue": Color.BlueValue,
                    "alpha": Color.AlphaValue,
                },
                "ProteinAssetManager": Author.Reference("protein"),
                "UseCustomizedColor": False,
                "assetReference": InstanceId,
                "libraryID": Author.Materials.Identity.LibraryId,
                "name": "",
                "proteinMaterialID": DefinitionId,
                "proteinMaterialRotation": 0.0,
                "proteinMaterialScale": 1.0,
            },
        )
    ]
