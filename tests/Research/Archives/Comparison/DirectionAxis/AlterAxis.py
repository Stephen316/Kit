from dataclasses import replace as ChangeRecord

from interchange.document.Models.DocumentModel import CadDocument
from tests.Research.Archives.Comparison.DirectionAxis.ChangeNormal import ChangeNormal


# each isolated fault changes one direction ownership assertion in the decoded source
def AlterAxis(Document: CadDocument, FaultName: str) -> CadDocument:
    if FaultName == "normal":
        return ChangeNormal(Document)
    if FaultName == "operation-code":
        return ChangeRecord(
            Document,
            feature_timeline=tuple(
                (
                    ChangeRecord(
                        Value, attributes={**Value.attributes, "operation_code": 2}
                    )
                    if Value.operation is not None
                    else Value
                )
                for Value in Document.feature_timeline
            ),
        )
    (Selection,) = Document.selections
    Provenance = Selection.provenance
    assert Provenance is not None
    if FaultName == "path-owner":
        (Element,) = Selection.path
        Changed = ChangeRecord(
            Selection, path=(ChangeRecord(Element, entity_id="sldprt:sketch:2"),)
        )
    elif FaultName == "target-name":
        Changed = ChangeRecord(
            Selection,
            provenance=ChangeRecord(
                Provenance, attributes={"native_target_name": "Wrong"}
            ),
        )
    elif FaultName == "provenance":
        (SpanValue,) = Provenance.spans
        Changed = ChangeRecord(
            Selection,
            provenance=ChangeRecord(
                Provenance,
                spans=(ChangeRecord(SpanValue, offset=SpanValue.offset + 1),),
            ),
        )
    elif FaultName == "owner":
        Changed = ChangeRecord(
            Selection,
            query={**Selection.query, "native_owner_id": 2},
            provenance=ChangeRecord(Provenance, native_id="2:axis:N_Axis"),
        )
    else:
        assert FaultName == "target"
        Changed = ChangeRecord(
            Selection, query={**Selection.query, "native_target_id": 2}
        )
    return ChangeRecord(Document, selections=(Changed,))
