from convert.adapters.base.AdapterProtocols import CadWriterAdapter
from convert.adapters.json.ReadCustody import GetCustodyRoles
from interchange.document.Models.DocumentModel import CadDocument
from interchange.document.Models.DocumentWalk import WalkDocuments


# native publication must not treat a lightweight json view as complete source evidence
def CheckCustody(
    Document: CadDocument, Adapter: CadWriterAdapter | None = None
) -> None:
    from convert.adapters.json.Adapter import JsonAdapter

    if type(Adapter) is JsonAdapter:
        return
    Roles = {
        RoleName
        for PartValue in WalkDocuments(Document)
        for RoleName in GetCustodyRoles(PartValue.metadata)
    }
    if Roles:
        RolesText = ", ".join(sorted(Roles))
        raise ValueError(
            f"RetainedPayload records excluded by JSON read filters ({RolesText}). "
            + "Reopen the original source with those geometry filters enabled"
        )
