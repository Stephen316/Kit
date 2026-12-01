from dataclasses import replace as ReplaceData
from pathlib import Path as FilePath

import pytest as PytestLib

from convert import open_document as OpenDocument
from convert.adapters.solidworks.Container.Container import BuildSldprt
from interchange.document.Models.DocumentModel import CadDocument


# the public reader must preserve valid mesh references through embedded and linked assembly paths
@PytestLib.mark.parametrize("UseLinked", (False, True))
def TestEmbedMesh(UseLinked: bool) -> None:
    Original = OpenDocument(
        FilePath(__file__).resolve().parents[4]
        / "re/solidworks/examples/Single Turbo Dual Overhead Cam V8 - KDP - 2024"
        / (
            "ENSAMBLE 3_IZQUIERDO.SLDASM"
            if UseLinked
            else "ENSAMBLAJE DE SEGURO DE ARBOL DE LEVAS.SLDASM"
        ),
        source_format="solidworks.sldasm",
        include_brep=False,
    )
    Payload = BuildSldprt({"Kit/Interchange": Original.to_json().encode("utf-8")})
    Default = OpenDocument(
        Payload, source_format="solidworks.sldasm", include_brep=False
    )
    Filtered = OpenDocument(
        Payload,
        source_format="solidworks.sldasm",
        include_brep=False,
        include_tessellation=False,
    )
    assert Default.meshes
    assert Filtered.validate() == ()
    Pending: list[tuple[CadDocument, CadDocument]] = [(Default, Filtered)]
    AsmCount = 0
    while Pending:
        Before, After = Pending.pop()
        assert After.meshes == ()
        assert Before.metadata["assembly_mesh_count"] == len(Before.meshes)
        assert After.metadata["assembly_mesh_count"] == 0
        assert Before.assembly is not None and After.assembly is not None
        assert After.assembly.definitions == tuple(
            ReplaceData(Definition, mesh_ids=())
            for Definition in Before.assembly.definitions
        )
        assert After.assembly.instances == Before.assembly.instances
        assert len(After.assembly.documents) == len(Before.assembly.documents)
        AsmCount += 1
        for First, Second in zip(
            Before.assembly.documents, After.assembly.documents, strict=True
        ):
            assert Second.document.meshes == ()
            if First.document.assembly is not None:
                Pending.append((First.document, Second.document))
    assert AsmCount >= (2 if UseLinked else 1)
