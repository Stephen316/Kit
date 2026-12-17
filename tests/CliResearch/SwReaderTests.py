from pathlib import Path as FilePath
from json import dumps as EncodeJson, loads as DecodeJson

from pytest import mark as TestMark

from interchange.document.Models.DocumentModel import CadDocument

from tests.CliResearch.CheckReceipt import CheckReceipt
from tests.CliResearch.DirectReader import DirectReader
from tests.CliResearch.ResearchAssets import KSwAsset
from tests.CliResearch.ResearchClient import ResearchCli
from tests.CliResearch.ResearchRoot import ResearchRoot
from tests.CliResearch.Assembly.LinkProof import CheckAsmProof
from tests.Convert.Commands.CliProcess import CliProcess

# the reserved part exercises pinned batch paths with embedded spaces
KHoldoutAsset = (
    "re/solidworks/examples/Single Turbo Dual Overhead Cam V8 - KDP - 2024/"
    "CUBIERTA.SLDPRT"
)


# solidworks dispatch must preserve reader receipts and refuse overwriting existing artifacts
def CheckSwReceipts(TmpPath: FilePath) -> None:
    Direct = TmpPath / "Direct"
    Bridged = TmpPath / "Bridged"
    Arguments = ("--asset", KSwAsset)
    Reference = DirectReader(
        TmpPath, "SolidworksReader.py", *Arguments, "--output", str(Direct)
    )
    Result = ResearchCli(TmpPath, "solidworks", *Arguments, "--output", str(Bridged))
    assert Reference.returncode == 0 and Result.returncode == 4, (
        Reference.stderr,
        Result.stderr,
    )
    assert {Value.name for Value in Direct.iterdir()} == {
        "document.json",
        "receipt.json",
    }
    assert {Value.name for Value in Bridged.iterdir()} == {
        "document.json",
        "receipt.json",
        "NativeVerification.json",
    }
    NativeReport = DecodeJson((Bridged / "NativeVerification.json").read_bytes())
    assert NativeReport["status"] == "api_unavailable"
    assert NativeReport["action"]
    assert NativeReport["portable_complete"] is False
    assert NativeReport["conversion_qualified"] is False
    assert NativeReport["full_semantics_verified"] is False
    assert "constraint_operands" in NativeReport["semantic_gaps"]
    for FileName in ("document.json", "receipt.json"):
        assert (Direct / FileName).read_bytes() == (Bridged / FileName).read_bytes()
    CheckReceipt(Bridged)
    Before = {Value.name: Value.read_bytes() for Value in Bridged.iterdir()}
    Repeated = ResearchCli(TmpPath, "solidworks", *Arguments, "--output", str(Bridged))
    assert Repeated.returncode == 1
    assert {Value.name: Value.read_bytes() for Value in Bridged.iterdir()} == Before


# callers need ordered batch evidence with the same bytes as singleton decoding
def CheckSwBatch(TmpPath: FilePath) -> None:
    Batch = TmpPath / "Batch"
    Arguments = ("--batch", "--asset", KHoldoutAsset, "--asset", KSwAsset)
    Result = ResearchCli(TmpPath, "solidworks", *Arguments, "--output", str(Batch))
    assert Result.returncode == 4, Result.stderr
    Summary = DecodeJson((Batch / "summary.json").read_bytes())
    assert DecodeJson(Result.stdout)["assets"] == Summary["assets"]
    assert [Entry["path"] for Entry in Summary["assets"]] == [KHoldoutAsset, KSwAsset]
    assert DecodeJson((Batch / "NativeVerification.json").read_bytes())["status"] == (
        "api_unavailable"
    )
    for Index, Entry in enumerate(Summary["assets"]):
        Single = TmpPath / f"Single{Index}"
        Reply = DirectReader(
            TmpPath,
            "SolidworksReader.py",
            "--asset",
            Entry["path"],
            "--output",
            str(Single),
        )
        assert Reply.returncode == 0, Reply.stderr
        assert DecodeJson(Reply.stdout)["fingerprint"] == Entry["fingerprint"]
        for FileName in ("document.json", "receipt.json"):
            assert (Batch / Entry["directory"] / FileName).read_bytes() == (
                Single / FileName
            ).read_bytes()


# a failed second pin must never expose the first staged document
def CheckSwBatchPin(TmpPath: FilePath) -> None:
    Manifest = DecodeJson((ResearchRoot() / "re/automation/Corpus.json").read_bytes())
    for Asset in Manifest["assets"]:
        if Asset["path"] == KSwAsset:
            Asset["sha256"] = "0" * 64
    ManifestPath = TmpPath / "Manifest.json"
    _ = ManifestPath.write_text(EncodeJson(Manifest), encoding="utf-8")
    Batch = TmpPath / "Batch"
    Result = ResearchCli(
        TmpPath,
        "solidworks",
        "--batch",
        "--asset",
        KHoldoutAsset,
        "--asset",
        KSwAsset,
        "--manifest",
        str(ManifestPath),
        "--output",
        str(Batch),
    )
    assert Result.returncode == 1, Result.stderr
    assert "asset bytes differ from the pinned digest/prefix" in Result.stderr
    assert not Batch.exists()
    assert not list(TmpPath.glob(".reader-*"))


# separate private staging roots must preserve assembly evidence across reader invocations
@TestMark.parametrize(
    "FileName,MateCount",
    (
        ("ENSAMBLAJE DE SEGURO DE ARBOL DE LEVAS.SLDASM", 3),
        ("Cylinder Head Assy 1.SLDASM", 240),
    ),
)
def CheckAssembly(TmpPath: FilePath, FileName: str, MateCount: int) -> None:
    Asset = (
        "re/solidworks/examples/Single Turbo Dual Overhead Cam V8 - KDP - 2024/"
        + FileName
    )
    First = TmpPath / "First"
    Second = TmpPath / "Second"
    for Target in (First, Second):
        Result = DirectReader(
            TmpPath, "SolidworksReader.py", "--asset", Asset, "--output", str(Target)
        )
        assert Result.returncode == 0, Result.stderr
    for FileName in ("document.json", "receipt.json"):
        assert (First / FileName).read_bytes() == (Second / FileName).read_bytes()
    Receipt = DecodeJson((First / "receipt.json").read_bytes())
    assert Receipt["assembly_counts"]["mates"] == MateCount
    CheckAsmProof(First)
    Target = TmpPath / "Blocked.json"
    Rejected = CliProcess(
        TmpPath, "convert", str(First / "document.json"), str(Target), "--json"
    )
    assert Rejected.returncode == 1 and not Target.exists()
    assert "UnqualifiedResearch" in Rejected.stderr


# corrupt component pins must fail before an otherwise readable assembly becomes visible
@TestMark.parametrize("FieldName,FieldValue", (("sha256", "0" * 64), ("size_bytes", 1)))
def CheckLinkPins(TmpPath: FilePath, FieldName: str, FieldValue: str | int) -> None:
    Manifest = DecodeJson((ResearchRoot() / "re/automation/Corpus.json").read_bytes())
    Asset = (
        "re/solidworks/examples/Single Turbo Dual Overhead Cam V8 - KDP - 2024/"
        "ENSAMBLAJE DE SEGURO DE ARBOL DE LEVAS.SLDASM"
    )
    for Entry in Manifest["assets"]:
        if Entry["path"].endswith("/CUBIERTA DE SOPORTE DE ARBOL DE LEVAS.SLDPRT"):
            Entry[FieldName] = FieldValue
    ManifestPath = TmpPath / "Manifest.json"
    _ = ManifestPath.write_text(EncodeJson(Manifest), encoding="utf-8")
    Target = TmpPath / "Rejected"
    Result = DirectReader(
        TmpPath,
        "SolidworksReader.py",
        "--asset",
        Asset,
        "--manifest",
        str(ManifestPath),
        "--output",
        str(Target),
    )
    assert Result.returncode == 1 and not Target.exists()
    assert not list(TmpPath.glob(".reader-*"))


# cached meshes must not turn a missing pinned component into a resolved source
def CheckLostLink(TmpPath: FilePath) -> None:
    Manifest = DecodeJson((ResearchRoot() / "re/automation/Corpus.json").read_bytes())
    Manifest["assets"] = [
        Entry
        for Entry in Manifest["assets"]
        if not Entry["path"].endswith("/CUBIERTA DE SOPORTE DE ARBOL DE LEVAS.SLDPRT")
    ]
    ManifestPath = TmpPath / "Manifest.json"
    _ = ManifestPath.write_text(EncodeJson(Manifest), encoding="utf-8")
    Asset = (
        "re/solidworks/examples/Single Turbo Dual Overhead Cam V8 - KDP - 2024/"
        "ENSAMBLAJE DE SEGURO DE ARBOL DE LEVAS.SLDASM"
    )
    Target = TmpPath / "Missing"
    Result = DirectReader(
        TmpPath,
        "SolidworksReader.py",
        "--asset",
        Asset,
        "--manifest",
        str(ManifestPath),
        "--output",
        str(Target),
    )
    assert Result.returncode == 0, Result.stderr
    Document = CadDocument.from_json(
        (Target / "document.json").read_text(encoding="utf-8")
    )
    assert Document.assembly is not None
    Missing = next(
        Entry
        for Entry in Document.assembly.definitions
        if Entry.name == "CUBIERTA DE SOPORTE DE ARBOL DE LEVAS"
    )
    assert Missing.attributes["source_resolved"] is False
    assert not Missing.document_id and Missing.mesh_ids
    CheckAsmProof(Target)


# real nested assemblies must expose pinned part links while retaining unresolved native scope
def CheckNestedLink(TmpPath: FilePath) -> None:
    Asset = (
        "re/solidworks/examples/Single Turbo Dual Overhead Cam V8 - KDP - 2024/"
        "Engine Assy KF EDIT 2.SLDASM"
    )
    Target = TmpPath / "Nested"
    Result = DirectReader(
        TmpPath, "SolidworksReader.py", "--asset", Asset, "--output", str(Target)
    )
    assert Result.returncode == 0, Result.stderr
    Receipt = DecodeJson((Target / "receipt.json").read_bytes())
    assert Receipt["assembly_counts"]["documents"] == 45
    assert Receipt["assembly_counts"]["mates"] == 772
    Linked = Receipt["linked_sources"]
    assert (
        sum(Entry["source"]["format_id"] == "solidworks.sldasm" for Entry in Linked)
        == 4
    )
    assert (
        sum(Entry["source"]["format_id"] == "solidworks.sldprt" for Entry in Linked)
        == 41
    )
    assert Receipt["portable_complete"] is False
