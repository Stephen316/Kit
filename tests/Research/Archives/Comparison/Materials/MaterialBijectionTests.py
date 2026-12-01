from dataclasses import replace as ReplaceData
from hashlib import sha256 as DigestBytes
from json import dumps as EncodeJson, loads as ParseJson
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe
from typing import cast as CastValue

from pytest import mark as TestMark

from interchange.document.Models.DocumentModel import CadDocument
from interchange.materials.MaterialRecord import MaterialRecord
from tests.Research.Archives.Comparison.SemanticComparisonTests import KRepoRoot
from tests.Research.Archives.Comparison.SemanticDocuments import MakeDocument


# independent identities and stable authored records exercise the local mapping without an identity spelling rule
def ProofDocument(Identity: str, ArchiveHash: str) -> CadDocument:
    Document = MakeDocument()
    return ReplaceData(
        Document,
        source=ReplaceData(Document.source, format_id="fusion.f3d", sha256=ArchiveHash),
        bodies=(ReplaceData(Document.bodies[0], material_id=Identity),),
        materials=(
            MaterialRecord(Identity, "Observed material", 1000.0, (0.8, 0.8, 0.8, 1.0)),
        ),
        metadata={"fusion.read_only": True},
    )


# native stage fixtures exercise exact archive custody and measured body values at the public process boundary
def ProofStage(Reopen: bool, Variant: str) -> bytes:
    ObservedBody = {
        "name": "solid first",
        "solid": True,
        "material": {"id": "native-material", "name": "Observed material"},
        "appearance": {"id": "native-appearance", "name": "Observed appearance"},
        "density_kg_per_cm3": 0.001,
        "appearance_rgba": [204, 204, 204, 255],
    }
    if Reopen and Variant == "density":
        ObservedBody["density_kg_per_cm3"] = 0.002
    if Reopen and Variant == "appearance":
        ObservedBody["appearance_rgba"] = [203, 204, 204, 255]
    InputHash = "b" * 64 if Reopen else "a" * 64
    if Reopen and Variant == "measurement_pin":
        InputHash = "c" * 64
    Phases = ("opened", "rebuilt") if Reopen else ("opened", "rebuilt", "restored")
    return EncodeJson(
        {
            "stage": "ProbeReopenRestored" if Reopen else "ProbeCandidate",
            "case": "Material contrast",
            "application_build": (
                "contradicted-build"
                if Reopen and Variant == "stage_build"
                else "fixture-build"
            ),
            "status": "passed",
            "pid": 101 if Reopen else 100,
            "input_sha256": InputHash,
            "archives": {} if Reopen else {"Restored.f3d": "b" * 64},
            "observations": {Phase: {"bodies": [ObservedBody]} for Phase in Phases},
        }
    ).encode()


# changed owner edges and extra authored fields cannot hide behind an apparently identical material record
def ChangeProof(Document: CadDocument, Variant: str) -> CadDocument:
    BodyValue = Document.bodies[0]
    Material = Document.materials[0]
    if Variant == "duplicate":
        return ReplaceData(Document, materials=(Material, Material))
    if Variant == "misdirected":
        return ReplaceData(
            Document, bodies=(ReplaceData(BodyValue, material_id="unknown-material"),)
        )
    if Variant == "typed_material":
        return ReplaceData(Document, materials=(ReplaceData(Material, Density=1100.0),))
    if Variant == "extra_reference":
        Attributes = {**BodyValue.attributes, "unclassified": Material.id}
        return ReplaceData(
            Document, bodies=(ReplaceData(BodyValue, attributes=Attributes),)
        )
    if Variant == "source_metadata":
        return ReplaceData(
            Document,
            source=ReplaceData(Document.source, attributes={"unclassified": "changed"}),
        )
    if Variant == "source_version":
        return ReplaceData(
            Document, source=ReplaceData(Document.source, application_version="changed")
        )
    if Variant == "source_format":
        return ReplaceData(
            Document, source=ReplaceData(Document.source, format_id="interchange.json")
        )
    if Variant == "geometry":
        Topology = ReplaceData(BodyValue.topology, volume=1.0)
        return ReplaceData(
            Document, bodies=(ReplaceData(BodyValue, topology=Topology),)
        )
    return Document


# signed zero must stay visible even when the ordinary graph matches an unchanged driver magnitude
def ZeroDriver(Document: CadDocument, Magnitude: float) -> CadDocument:
    Driver = Document.parameters[0]
    Changed = ReplaceData(Driver, value=ReplaceData(Driver.value, value=Magnitude))
    return ReplaceData(Document, parameters=(Changed, *Document.parameters[1:]))


# the shared unknown field keeps the wire delta unchanged while exposing an extra identity occurrence
def ProofPair(Variant: str) -> tuple[CadDocument, CadDocument]:
    First = ProofDocument("material-alpha", "a" * 64)
    Second = ChangeProof(ProofDocument("restored-material-beta", "b" * 64), Variant)
    if Variant == "signed_zero":
        return ZeroDriver(First, 0.0), ZeroDriver(Second, -0.0)
    if Variant == "stale_shared_identity":
        Shared = {**First.metadata, "unclassified": First.materials[0].id}
        return ReplaceData(First, metadata=Shared), ReplaceData(Second, metadata=Shared)
    return First, Second


# refused proofs must keep the original driver difference visible to report consumers
def VerifyRefusal(Report: dict[str, object], Variant: str) -> None:
    assert Report["status"] == "refused" and Report["reason"]
    if Variant == "signed_zero":
        Differences = CastValue(list[dict[str, str]], Report["typed_differences"])
        assert {
            "path": "/parameters/$tuple/0/value/value",
            "reason": "changed_value",
        } in Differences


# the reusable proof must preserve graph uncertainty while verifying only the sealed local correspondence
@TestMark.parametrize(
    "Variant",
    (
        "original",
        "duplicate",
        "misdirected",
        "typed_material",
        "extra_reference",
        "stale_shared_identity",
        "source_metadata",
        "source_version",
        "source_format",
        "geometry",
        "signed_zero",
        "density",
        "appearance",
        "measurement_pin",
        "stage_build",
        "declared_pair",
    ),
)
def CheckBijection(TmpPath: FilePath, Variant: str) -> None:
    First, Second = ProofPair(Variant)
    Inputs = (
        ("first", First.to_json().encode()),
        ("second", Second.to_json().encode()),
        ("candidate-stage", ProofStage(False, Variant)),
        ("reopen-stage", ProofStage(True, Variant)),
    )
    Arguments = [PythonExe, "-B", str(KRepoRoot / "re/automation/MaterialBijection.py")]
    for KeyName, Content in Inputs:
        ReportPath = TmpPath / (KeyName + ".json")
        assert ReportPath.write_bytes(Content) == len(Content)
        Arguments.extend(
            (
                "--" + KeyName,
                str(ReportPath),
                "--" + KeyName + "-sha256",
                DigestBytes(Content).hexdigest(),
            )
        )
    Declared = (
        "wrong-material" if Variant == "declared_pair" else Second.materials[0].id
    )
    Arguments.extend(
        ("--first-material-id", First.materials[0].id, "--second-material-id", Declared)
    )
    Result = RunProcess(
        Arguments,
        cwd=KRepoRoot,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    for KeyName, Content in Inputs:
        assert (TmpPath / (KeyName + ".json")).read_bytes() == Content
    if Variant in ("duplicate", "misdirected") and Result.returncode == 1:
        assert "material proof refused:" in Result.stderr
        return
    assert Result.returncode == (0 if Variant == "original" else 2), (
        Result.stdout + Result.stderr
    )
    Report = ParseJson(Result.stdout)
    assert Report["exact_graph_equal"] is False
    assert Report["semantic_qualification"] == "unverified"
    assert Report["native_acceptance"] == "not_established"
    assert Report["raw_semantic_comparison"]["sources"]["left"]["unresolved"]
    if Variant != "original":
        VerifyRefusal(Report, Variant)
        return
    assert Report["status"] == "observed_local_bijection"
    assert Report["binding"] == {
        "body_id": First.bodies[0].id,
        "first_material_id": First.materials[0].id,
        "second_material_id": Second.materials[0].id,
    }
    assert {Entry["path"] for Entry in Report["typed_differences"]} == {
        "/source/sha256",
        "/materials/$tuple/0/id",
        "/bodies/$tuple/0/material_id",
    }
