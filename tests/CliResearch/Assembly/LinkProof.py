from json import loads as DecodeJson
from pathlib import Path as FilePath

from interchange.document.Models.DocumentModel import CadDocument
from tests.CliResearch.Assembly.LinkDigests import CheckLinkHash


# linked research sources must retain exact corpus identity without losing conversion guards
def CheckAsmProof(TargetPath: FilePath) -> None:
    Receipt = DecodeJson((TargetPath / "receipt.json").read_bytes())
    Document = CadDocument.from_json(
        (TargetPath / "document.json").read_text(encoding="utf-8")
    )
    assert Receipt["component_resolution"] == "pinned_components"
    SourcePins = {Entry["path"]: Entry for Entry in Receipt["assembly_sources"]}
    assert Document.assembly is not None and Document.assembly.documents
    Pending = [Document]
    while Pending:
        Current = Pending.pop()
        assert Current.metadata["kit.research_read_status"] == "unqualified"
        if Current.assembly is None:
            continue
        Linked = {Entry.id: Entry.document for Entry in Current.assembly.documents}
        for Definition in Current.assembly.definitions:
            if not Definition.document_id:
                continue
            Component = Linked[Definition.document_id]
            assert Component.source.path == Definition.source_path
            assert Component.source.sha256 == Definition.source_sha256
            assert (
                SourcePins[Component.source.path]["sha256"] == Component.source.sha256
            )
            assert Definition.attributes["source_resolved"] is True
        Pending.extend(Linked.values())
    assert Receipt["linked_sources"]
    assert Receipt["portable_complete"] is False
    CheckLinkHash(TargetPath)
