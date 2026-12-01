from dataclasses import replace as ReplaceValue
from hashlib import sha256 as HashData
from typing import Literal

from convert.adapters.Fusion.Authoring.MakeFusionDoc import MakeFusionDoc
from convert.Formats.Fusion.DocumentCodec.Model.DocumentSpec import DocumentSpec
from interchange.document.Models.DocumentModel import CadDocument
from interchange.Payloads.PayloadRecord import BrepPayload
from interchange.Payloads.PayloadRoles import PayloadRole


# a clean authored control isolates retained record filtering from native writer support
def BuildIntake(
    RoleValue: PayloadRole | None = None,
    HasData: bool = True,
    ProfileKind: Literal["rectangle", "cuboid"] = "rectangle",
) -> CadDocument:
    Document = MakeFusionDoc(
        DocumentSpec(
            "Retained control",
            "height",
            17.0,
            ProfileKind=ProfileKind,
            ConstrainRectangle=True,
        )
    )
    if RoleValue is None:
        return Document
    Content = b"unsupported retained native data"
    return ReplaceValue(
        Document,
        brep_payloads=(
            BrepPayload(
                "payload:retained",
                "fixture.native",
                "opaque",
                "native",
                HashData(Content).hexdigest(),
                Content if HasData else None,
                role=RoleValue,
            ),
        ),
    )
