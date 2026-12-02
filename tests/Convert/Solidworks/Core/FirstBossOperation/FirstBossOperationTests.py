from json import dumps as DumpJson, loads as LoadJson
from pathlib import Path as FilePath
from typing import cast as CastValue

from convert.api import open_document as OpenDocument
from interchange.document.Models.DocumentModel import CadDocument
from interchange.Enums.EnumFeatures import BooleanOp, FeatureKind
from interchange.Features.FeatureExtrude import ExtrudeFeature
from tests.Convert.Api.ApiTestPaths import KRootPath
from tests.Convert.Commands.CliProcess import CliProcess

# the independent depth edit preserves the saved typed boss identity and provenance
KDepthEdit = (
    KRootPath
    / "re/automation/PairedCaptures/P03/solidworks-db1390476325/P03-solidworks-edit-depth_mm-12.SLDPRT"
)

# the independently authored right plane sketch separates the two saved datum owners
KRightSketch = (
    KRootPath
    / "re/automation/PairedCaptures/P03/solidworks-db1390476325/P03-solidworks-plane-yz.SLDPRT"
)


# the scoped cut keeps its own target and exercises the nonterminal example
KScopedCut = (
    KRootPath
    / "re/automation/PairedCaptures/P04/solidworks-c1986308375a/P04-solidworks-baseline-a.SLDPRT"
)


# saved body folder evidence must identify the same body in every public projection
def AssertBodyInfo(Document: CadDocument) -> None:
    (BodyItem,) = Document.bodies
    assert BodyItem.name == "BlindBoss"
    assert BodyItem.attributes["native_body_atom_id"] == 101
    assert BodyItem.attributes["solidworks.body_visible"] is True
    Source = BodyItem.provenance
    assert Source is not None and Source.native_id == "101"
    assert Source.adapter == "solidworks.sldprt"
    assert tuple(
        (SpanItem.stream, SpanItem.record_kind, SpanItem.offset, SpanItem.length)
        for SpanItem in Source.spans
    ) == (
        ("SwDocContentMgr/SwDocContentMgrInfo", "body-folder-name", 287, 26),
        ("SwDocContentMgr/SwDocContentMgrInfo", "body-folder-visibility", 343, 8),
    )


# the neutral base operation must describe the body creator while preserving its raw representation
def AssertBaseBoss(Document: CadDocument) -> None:
    assert (
        Document.source.sha256
        == "fbb7e64901270cb4e7e9e6906590d94cba12d0d94c13fbe3c25426513ae1df43"
    )
    (BossStep,) = (
        StepItem
        for StepItem in Document.feature_timeline
        if StepItem.operation is not None
    )
    assert (
        BossStep.kind == FeatureKind.KExtrusion
        and BossStep.operation == BooleanOp.KCreate
    )
    assert (BossStep.id, BossStep.sketch_id) == (
        "sldprt:feature:34",
        "sldprt:sketch:26",
    )
    assert BossStep.input_feature_ids == ("sldprt:feature:26",)
    assert BossStep.attributes["operation_code"] == 0
    assert BossStep.attributes["family_code"] == 320
    assert BossStep.attributes["schema_code"] == 192
    assert isinstance(BossStep.definition, ExtrudeFeature)
    (Depth,) = (
        Value for Value in Document.parameters if Value.id in BossStep.parameter_ids
    )
    assert (Depth.value.value, Depth.value.unit, Depth.owner_id) == (
        12.0,
        "mm",
        BossStep.id,
    )
    (BodyItem,) = Document.bodies
    assert BodyItem.final_feature_id == BossStep.id
    assert BossStep.provenance is not None and BossStep.provenance.native_id == "34"
    assert tuple(
        (SpanItem.record_kind, SpanItem.offset, SpanItem.length)
        for SpanItem in BossStep.provenance.spans
    ) == (
        ("feature-record", 12224, 3037),
        ("operation-profile-reference", 12295, 2),
        ("extrusion-end-spec", 13280, 41),
        ("extrusion-depth-scalar", 14094, 8),
    )


# public sdk modes and the installed cli must agree on the measured base boss meaning
def TestDepthEdit(TmpPath: FilePath) -> None:
    FullRead = OpenDocument(KDepthEdit, strict=True)
    Design = OpenDocument(KDepthEdit, strict=True, include_brep=False)
    assert FullRead.brep is not None and Design.brep is None
    AssertBaseBoss(FullRead)
    AssertBaseBoss(Design)
    AssertBodyInfo(FullRead)
    AssertBodyInfo(Design)
    Result = CliProcess(TmpPath, "decode", str(KDepthEdit.resolve()))
    assert Result.returncode == 0 and not Result.stderr, Result.stderr
    Payload = CastValue(dict[str, object], LoadJson(Result.stdout))
    assert Payload["kind"] == "kit.decode" and Payload["partial"] is False
    CliDoc = CadDocument.from_json(DumpJson(Payload["document"]))
    AssertBaseBoss(CliDoc)
    AssertBodyInfo(CliDoc)


# a boss that is followed by a scoped cut must retain the existing selection path and operations
def TestScopedCut() -> None:
    Document = OpenDocument(KScopedCut, strict=True)
    assert (
        Document.source.sha256
        == "c1986308375aaf68ebac6f8de61e70a47b9b33535c94271bab2e4bd00504c59d"
    )
    BossStep, CutStep = (
        StepItem
        for StepItem in Document.feature_timeline
        if StepItem.operation is not None
    )
    assert (BossStep.operation, CutStep.operation) == (
        BooleanOp.KJoin,
        BooleanOp.KCutOperation,
    )
    assert (
        BossStep.attributes["operation_code"],
        CutStep.attributes["operation_code"],
    ) == (
        0,
        2,
    )
    assert CutStep.input_feature_ids == (BossStep.id, "sldprt:feature:35")
    assert CutStep.attributes["native_selection_references"] == ((34, 101),)
    (BodyItem,) = Document.bodies
    assert BodyItem.final_feature_id == CutStep.id
    assert BodyItem.name == "Body 1" and BodyItem.provenance is None


# the system origin and the authored sketch use independent saved datum references
def TestRightSketch() -> None:
    FullRead = OpenDocument(KRightSketch, strict=True)
    Design = OpenDocument(KRightSketch, strict=True, include_brep=False)
    assert Design.source.sha256 == (
        "ef0140048ad24a48cb35749083548625513064840a9b38829a3f94f1415af4c5"
    )
    assert FullRead.feature_timeline == Design.feature_timeline
    (Origin,) = (
        StepItem for StepItem in Design.feature_timeline if StepItem.name == "Origin"
    )
    (Sketch,) = Design.sketches
    assert Origin.input_feature_ids == ("sldprt:feature:2",)
    assert Sketch.support_plane_id == "sldprt:plane:4"
    assert Origin.provenance is not None
    SpanItem = Origin.provenance.spans[-2]
    assert (
        SpanItem.stream,
        SpanItem.record_kind,
        SpanItem.offset,
        SpanItem.length,
    ) == ("Contents/Config-0-ResolvedFeatures", "origin-support-reference", 5476, 4)


# two independently saved identical designs retain their different native state words
def TestOriginState() -> None:
    for Label, State, FileDigest in (
        ("a", 102, "db1390476325f5817e6f80fb4067a3c6df5cc063315604c133ccbeaafdeac357"),
        ("b", 103, "21624e4c194c8c7efd93df680fde35819e605fd9d26a710384accea24b62f5a5"),
    ):
        StockPart = KRightSketch.with_name(f"P03-solidworks-baseline-{Label}.SLDPRT")
        for IncludeBrep in (True, False):
            Document = OpenDocument(StockPart, strict=True, include_brep=IncludeBrep)
            assert Document.source.sha256 == FileDigest
            (Origin,) = (
                StepItem
                for StepItem in Document.feature_timeline
                if StepItem.name == "Origin"
            )
            assert Origin.provenance is not None
            assert Origin.provenance.attributes["native_profile_state"] == State
            assert (
                Origin.provenance.attributes["native_profile_state_meaning"]
                == "unclassified"
            )
            SpanItem = Origin.provenance.spans[-1]
            assert (
                SpanItem.stream,
                SpanItem.record_kind,
                SpanItem.offset,
                SpanItem.length,
            ) == ("Contents/Config-0-ResolvedFeatures", "origin-profile-state", 5538, 4)
