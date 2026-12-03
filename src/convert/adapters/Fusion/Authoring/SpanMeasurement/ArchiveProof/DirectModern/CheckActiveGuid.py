from uuid import UUID as ParseUuid

from convert.Formats.Fusion.MaterialCodec.Models.PropertyValue import PropertyValue


# canonical native version identifiers retain their original spelling while role links remain separate
def CheckActiveGuid(
    Original: PropertyValue | None, Saved: PropertyValue | None, DefinitionId: str
) -> None:
    if Original is None or Original.Value != DefinitionId:
        raise ValueError(
            "Fusion direct finish candidate version disagrees with its definition"
        )
    for Version in (Original, Saved):
        if (
            Version is None
            or not isinstance(Version.Value, str)
            or Version.Connections is not None
        ):
            raise ValueError("Fusion direct finish has invalid active version metadata")
        try:
            Parsed = ParseUuid(Version.Value)
        except ValueError as Error:
            raise ValueError(
                "Fusion direct finish active version is not a UUID"
            ) from Error
        if not Parsed.int or str(Parsed) != Version.Value.lower():
            raise ValueError(
                "Fusion direct finish active version is not a canonical nonzero UUID"
            )
