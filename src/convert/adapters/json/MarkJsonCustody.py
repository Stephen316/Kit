from dataclasses import replace as ReplaceValue

from convert.adapters.base.ReadOptions import ReadOptions
from convert.adapters.json.ReadCustody import GetCustodyRoles, KJsonCustody
from interchange.Core.Common import FreezeMapping
from interchange.document.Models.DocumentModel import CadDocument, ComponentDoc
from interchange.document.Validation.DocumentBoundary import GetDocument
from interchange.Payloads.PayloadRoles import PayloadRole


# every omitted record must remain visible to the writer after the json reader applies its filters
def MarkJsonCustody(Document: CadDocument, Settings: ReadOptions) -> CadDocument:
    if Settings.include_brep and Settings.include_tessellation:
        return Document
    ExcludedRoles: set[PayloadRole] = set()
    if not Settings.include_brep:
        ExcludedRoles.add(PayloadRole.KBrep)
    if not Settings.include_tessellation:
        ExcludedRoles.add(PayloadRole.KTessellation)
    Roles = {
        Payload.role.value
        for Payload in Document.brep_payloads
        if Payload.role in ExcludedRoles
    }
    if Roles:
        PriorRoles = GetCustodyRoles(Document.metadata)
        MarkerValue = tuple(sorted(Roles.union(PriorRoles)))
        Document = ReplaceValue(
            Document,
            metadata=FreezeMapping({**Document.metadata, KJsonCustody: MarkerValue}),
        )
    Assembly = Document.assembly
    if Assembly is None:
        return Document
    Children = tuple(MarkJsonChild(Child, Settings) for Child in Assembly.documents)
    return ReplaceValue(Document, assembly=ReplaceValue(Assembly, documents=Children))


# an extracted embedded document must retain its own omission evidence outside the assembly
def MarkJsonChild(Child: ComponentDoc, Settings: ReadOptions) -> ComponentDoc:
    Document = GetDocument(Child.document)
    if Document is None:
        return Child
    return ReplaceValue(Child, document=MarkJsonCustody(Document, Settings))
