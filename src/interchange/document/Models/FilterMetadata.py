from interchange.Core.Common import FreezeMapping
from typing import Mapping as TypeMap

from interchange.document.Models.DocumentModel import CadDocument
from interchange.Features.Offsets.FaceOffset import FaceOffset


# filtered offset views record intentional geometry omission only after their complete graph validates
def FilterMetadata(
    Document: CadDocument, IncludeBrep: bool, IncludeMesh: bool
) -> TypeMap[str, object]:
    Metadata = Document.metadata
    if not IncludeMesh and "assembly_mesh_count" in Metadata:
        Metadata = FreezeMapping({**Metadata, "assembly_mesh_count": 0})
    if (
        not IncludeBrep
        and Document.brep is not None
        and any(
            isinstance(Feature.definition, FaceOffset)
            for Feature in Document.feature_timeline
        )
    ):
        Document.assert_valid()
        return FreezeMapping({**Metadata, "kit.omitted_brep": True})
    return Metadata
