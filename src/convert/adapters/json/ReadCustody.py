from typing import Mapping as TypeMap
from typing import cast as CastValue

from interchange.Payloads.PayloadRoles import PayloadRole

# neutral inspection views need a durable marker for omitted native payload evidence
KJsonCustody = "kit.filtered_payload_roles"


# invalid persisted omission evidence must fail closed instead of qualifying a native write
def GetCustodyRoles(Metadata: TypeMap[str, object]) -> tuple[str, ...]:
    if KJsonCustody not in Metadata:
        return ()
    MarkerValue = Metadata[KJsonCustody]
    if not isinstance(MarkerValue, tuple):
        raise ValueError("Invalid JSON retained payload custody marker")
    StoredRoles = CastValue(tuple[object, ...], MarkerValue)
    ValidNames = {PayloadRole.KBrep.value, PayloadRole.KTessellation.value}
    Roles = tuple(
        RoleName
        for RoleName in StoredRoles
        if isinstance(RoleName, str) and RoleName in ValidNames
    )
    if not Roles or len(Roles) != len(StoredRoles) or len(set(Roles)) != len(Roles):
        raise ValueError("Invalid JSON retained payload custody marker")
    return Roles
