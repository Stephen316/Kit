from argparse import ArgumentParser
from hashlib import sha256 as CalcSha
from math import isclose as IsClose
from pathlib import Path as FilePath

from convert import open_document as OpenDocument
from interchange.document.Models.DocumentModel import CadDocument
from interchange.Enums.EnumValues import ParameterRole
from tests.Convert.Solidworks.SavedPartMvp.BoundSavedPath import BoundSavedPath

# the disclosed independent native source remains in the pinned a12b replay
KSourceSha = "c979ed48249f02a254578bc31ab04365fca5bc61264325af7673406f0b12f246"

# this generation was measured independently and binds the expected sdk write
KOutputSha = "995888f08384f1afa9b525daea4fe4aeb465abf513b0f0229de51cda71474186"


# the committed cut shares the front datum but exceeds the single boss model
KUnsupported = FilePath(__file__).resolve().parents[4] / (
    "re/automation/PairedCaptures/P04/solidworks-c1986308375a/P04-solidworks-baseline-a.SLDPRT"
)

# the independent control must remain the actual cut capture
KUnsupportedSha = "c1986308375aaf68ebac6f8de61e70a47b9b33535c94271bab2e4bd00504c59d"


# both public reads must expose the same live driver and ordered closed profile
def ReadDesign(DocValue: CadDocument) -> tuple[object, ...]:
    (Sketch,) = DocValue.sketches
    (Contour,) = Sketch.closed_profile_entity_ids
    (Depth,) = DocValue.parameters
    assert len(Contour) == len(Sketch.entities) == 5
    assert Depth.name == "D1" and Depth.value.unit == "mm"
    assert Depth.role == ParameterRole.KDriving
    assert IsClose(float(Depth.value.value), 13.371, abs_tol=1e-10)
    (BossValue,) = tuple(
        Feature
        for Feature in DocValue.feature_timeline
        if Depth.id in Feature.parameter_ids
    )
    assert Depth.owner_id == BossValue.id
    return (
        Sketch.support_plane_id,
        Contour,
        tuple((ItemValue.id, ItemValue.geometry) for ItemValue in Sketch.entities),
        Depth.id,
        Depth.owner_id,
        Depth.role,
        BossValue.name,
        BossValue.kind,
        BossValue.sketch_id,
        BossValue.input_feature_ids,
        BossValue.operation,
    )


# full strict read must attach the independently measured solid to the retained design body
def CheckSolid(DocValue: CadDocument) -> None:
    assert DocValue.brep is not None
    (BodyValue,) = DocValue.bodies
    (Solid,) = DocValue.brep.bodies
    assert Solid.design_body_id == BodyValue.id
    Topology = BodyValue.topology
    assert (
        Topology.solid_count,
        Topology.shell_count,
        Topology.face_count,
        Topology.edge_count,
        Topology.vertex_count,
    ) == (1, 1, 7, 15, 10)
    assert Topology.volume is not None
    assert IsClose(Topology.volume, 9673.9185, abs_tol=1e-7)


# reopening captures both public modes through the installed format registry
def CheckPublicRead(Source: FilePath, Target: FilePath) -> None:
    Before = OpenDocument(Source, strict=True)
    After = OpenDocument(Target, strict=True)
    CheckSolid(Before)
    CheckSolid(After)
    assert ReadDesign(After) == ReadDesign(Before)
    Design = OpenDocument(Target, strict=True, include_brep=False)
    assert Design.brep is None and not Design.brep_payloads
    assert ReadDesign(Design) == ReadDesign(After)
    assert Before.brep_payloads and not After.brep_payloads


# acceptance binds the isolated sdk process to the exact source and measured native output
def CheckSavedPart(Source: FilePath, Target: FilePath) -> None:
    from convert.adapters.solidworks import ReencodeSavedPart

    assert not Target.exists()
    assert CalcSha(Source.read_bytes()).hexdigest() == KSourceSha
    Result = ReencodeSavedPart(Source, Target)
    assert Result == KOutputSha == CalcSha(Target.read_bytes()).hexdigest()
    assert CalcSha(Source.read_bytes()).hexdigest() == KSourceSha
    CheckPublicRead(Source, Target)


# the saved part sdk must preserve an occupied output and refuse a real additional feature
def CheckRefusals(Source: FilePath, Target: FilePath, Unsupported: FilePath) -> None:
    from convert.adapters.solidworks import ReencodeSavedPart

    try:
        _ = ReencodeSavedPart(Source, Target)
    except FileExistsError:
        assert CalcSha(Target.read_bytes()).hexdigest() == KOutputSha
    else:
        raise AssertionError("the saved part writer overwrote an occupied target")
    assert CalcSha(Unsupported.read_bytes()).hexdigest() == KUnsupportedSha
    RefusedPath = Target.with_name("Unsupported.sldprt")
    assert not RefusedPath.exists()
    try:
        _ = ReencodeSavedPart(Unsupported, RefusedPath)
    except ValueError:
        assert not RefusedPath.exists()
    else:
        raise AssertionError("the saved part writer published a source with a cut")


# the private disclosed fixture is supplied by the existing replay custodian
def MainEntry() -> None:
    Parser = ArgumentParser()
    _ = Parser.add_argument("--source", type=FilePath, required=True)
    _ = Parser.add_argument("--target", type=FilePath, required=True)
    _ = Parser.add_argument("--unsupported-part", type=FilePath, default=KUnsupported)
    ArgsValue = Parser.parse_args()
    Source = BoundSavedPath(ArgsValue.source)
    Target = BoundSavedPath(ArgsValue.target, Output=True)
    Unsupported = BoundSavedPath(ArgsValue.unsupported_part)
    CheckSavedPart(Source, Target)
    CheckRefusals(Source, Target, Unsupported)
    print(KOutputSha)


if __name__ == "__main__":
    MainEntry()
