from convert.adapters.freecad.Format import KFormatId as KFreecadFormat
from interchange.document.Models.DocumentModel import CadDocument
from interchange.document.Models.DocumentWalk import WalkDocuments


# native sketch publication needs local member ownership even when neutral inspection retains unresolved links
def CheckProfLinks(Document: CadDocument, FormatId: str) -> None:
    if FormatId != KFreecadFormat:
        return
    for PartValue in WalkDocuments(Document):
        for SketchValue in PartValue.sketches:
            if not SketchValue.closed_profile_entity_ids:
                continue
            EntityIds = {EntityValue.id for EntityValue in SketchValue.entities}
            for Profile in SketchValue.closed_profile_entity_ids:
                for MemberId in Profile:
                    if MemberId not in EntityIds:
                        raise ValueError(
                            f"{PartValue.source.path}: profile member {MemberId!r} "
                            + f"is outside sketch {SketchValue.id!r}"
                        )
