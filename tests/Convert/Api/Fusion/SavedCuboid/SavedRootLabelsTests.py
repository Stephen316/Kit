from pathlib import Path as FilePath
from typing import cast as CastValue

from pytest import mark as MarkTests

from convert import open_document as OpenDocument
from convert.adapters.Fusion.State.DecodeState import DecodeState
from convert.Formats.Fusion.DocumentCodec.EmitParsed import EmitParsed
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument
from interchange import CadDocument
from tests.Convert.Api.Fusion.SavedCuboid.RelabelSnap import RelabelSnap
from tests.Convert.Api.Fusion.SavedCuboid.SavedCase import SavedCase
from tests.Convert.Api.Fusion.SavedCuboid.SavedCases import KSavedCases
from tests.Convert.Api.Fusion.SavedCuboid.SavedSource import SavedSource


# whole archive readback preserves root roles when design consistently renames its passive labels
@MarkTests.parametrize("CaseValue", KSavedCases)
def TestRootLabels(TmpPath: FilePath, CaseValue: SavedCase) -> None:
    Source = SavedSource(CaseValue).read_bytes()
    Original = ReadDocument(Source)
    Changed = RelabelSnap(Original)
    assert Changed != Original and Changed.Snapshots == Original.Snapshots
    Payload = EmitParsed(Changed)
    assert ReadDocument(Payload) == Changed
    Before = OpenDocument(Source, source_format="f3d")
    Document = OpenDocument(Payload, source_format="f3d")
    assert Document.metadata["fusion.read_only"] is True
    assert not Document.diagnostics
    assert Document.bodies == Before.bodies
    assert Document.parameters == Before.parameters
    assert Document.sketches == Before.sketches
    assert Document.feature_timeline == Before.feature_timeline
    Target = TmpPath / "Relabeled.json"
    _ = Target.write_text(Document.to_json(), encoding="utf-8")
    Persisted = CadDocument.from_json(Target.read_text(encoding="utf-8"))
    assert Persisted == Document
    Contract = CastValue(dict[str, object], Persisted.metadata["fusion.native_state"])
    assert DecodeState(Contract["model"]) == Changed
