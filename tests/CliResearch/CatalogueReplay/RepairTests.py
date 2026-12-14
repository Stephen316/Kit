from hashlib import sha256 as HashBytes
from json import dumps as DumpJson, loads as LoadJson
from os import environ as ProcessEnvironment, pathsep as PathSeparator
from pathlib import Path as FilePath
from shutil import copyfile as CopyFile
from subprocess import CompletedProcess, run as RunProcess
from sys import executable as PythonExe, platform as Platform

from pytest import mark as TestMark

from tests.CliResearch.ResearchRoot import ResearchRoot
from tests.Research.Inference.Authoring.Pipeline.RunPipeline import RunPipeline


# the candidate must stay inside the research path and be compared against sealed sources
@TestMark.skipif(Platform == "win32", reason="uses a posix executable protocol peer")
def CheckGroup(TmpPath: FilePath) -> None:
    RootPath = ResearchRoot()
    Catalogue = TmpPath / "Capture" / "CatalogueResult.json"
    Setup = LoadJson(
        RunPipeline(
            RootPath / "re/solidworks/CatalogueEvidence/OfflineReplayFixture.py",
            Catalogue.parent,
            "fresh_process",
            "--grouped",
        )
    )
    Originals = Catalogue.read_bytes()
    Trace = TmpPath / "Calls.log"
    Image = ProcessEnvironment.get("KIT_GAP_REPAIR_TEST_IMAGE")
    EnvValue = RepairEnv(TmpPath, UseDocker=Image is not None)
    Profile = TmpPath / "Profile.json"
    _ = Profile.write_text(
        DumpJson(
            {
                "image": Image or "sha256:" + "a" * 64,
                "modules": [
                    "src/convert/adapters/solidworks/Core/Extrusion/ReadEndMode.py"
                ],
                "guidance": "Investigate the unresolved rule from the grouped evidence.",
                "max_calls": 1,
                "share_failure_evidence": True,
            }
        ),
        encoding="utf-8",
    )
    Output = TmpPath / "Repair"
    Result = RunRepair(TmpPath, RootPath, Catalogue, Output, Profile, EnvValue)
    assert Result.returncode in (0, 2), Result.stdout + Result.stderr
    InspectCache(
        TmpPath, RootPath, Catalogue, Output, Profile, EnvValue, Result.returncode
    )
    InspectOutcome(Output, {Entry["member"]["sha256"] for Entry in Setup})
    InspectSources(Catalogue, Originals, [FilePath(Entry["bundle"]) for Entry in Setup])
    Calls = Trace.read_text(encoding="utf-8").splitlines()
    assert Calls[0] == "codex" and Calls.count("codex") == 1
    if Image is None:
        assert Calls == ["codex", "saved-file-probe"]


# the independent receipt must record early refutation and the precise tested source
def InspectOutcome(Output: FilePath, SourceHashes: set[str]) -> None:
    Receipts = list(Output.rglob("Offline-*.json"))
    assert len(Receipts) == 1
    Offline = LoadJson(Receipts[0].read_bytes())
    assert Offline["status"] == "refuted"
    assert len(Offline["archives"]) == 1
    assert Offline["planned_archives"] == 2
    assert Offline["coverage_complete"] is False
    assert Offline["archives"][0]["source_sha256"] in SourceHashes
    assert all(Entry["target_before"] > 0 for Entry in Offline["archives"])
    assert all(Entry["target_after"] > 0 for Entry in Offline["archives"])
    assert all(Entry["comparisons"] for Entry in Offline["archives"])
    assert all(
        Comparison["path"]
        == Comparison["before"]["path"]
        == Comparison["after"]["path"]
        and Comparison["before"]["expected"] == Comparison["after"]["expected"]
        and Comparison["before"]["actual"] == Comparison["after"]["actual"]
        for Entry in Offline["archives"]
        for Comparison in Entry["comparisons"]
    )
    assert Offline["portable_complete"] is False
    assert Offline["native_acceptance"] == "not_established"


# a resumed process must reuse the validated baseline records without changing their bytes
def InspectCache(
    TmpPath: FilePath,
    RootPath: FilePath,
    Catalogue: FilePath,
    Output: FilePath,
    Profile: FilePath,
    EnvValue: dict[str, str],
    ExpectedCode: int,
) -> None:
    Cached = {
        Baseline: Baseline.stat().st_mtime_ns
        for Baseline in (Output / "Baseline").rglob("*.json")
    }
    assert len(Cached) >= 2
    Repeated = RunRepair(
        TmpPath, RootPath, Catalogue, Output, Profile, EnvValue, "--resume"
    )
    assert Repeated.returncode == ExpectedCode, Repeated.stdout + Repeated.stderr
    assert all(
        Baseline.stat().st_mtime_ns == Timestamp
        for Baseline, Timestamp in Cached.items()
    )


# offline qualification must leave both the programme report and stored captures intact
def InspectSources(
    Catalogue: FilePath, Originals: bytes, Bundles: list[FilePath]
) -> None:
    assert Catalogue.read_bytes() == Originals
    for Bundle in Bundles:
        assert HashBytes(Bundle.read_bytes()).hexdigest() == Bundle.name


# the cli must preserve its normal downstream dispatch and require a pinned saved report
def RunRepair(
    WorkPath: FilePath,
    RootPath: FilePath,
    Catalogue: FilePath,
    Output: FilePath,
    Profile: FilePath,
    EnvValue: dict[str, str],
    *Extra: str,
) -> CompletedProcess[str]:
    return RunProcess(
        [
            str(FilePath(PythonExe).with_name("kit")),
            "run",
            "--root",
            str(RootPath),
            "solidworks",
            "--repair-saved",
            str(Catalogue),
            "--codex-repair",
            str(Profile),
            "--directory",
            str(Output),
            *Extra,
        ],
        cwd=WorkPath,
        env=EnvValue,
        check=False,
        capture_output=True,
        encoding="utf-8",
        timeout=300,
    )


# the provider is deterministic and the optional real container uses the same pinned fixture
def RepairEnv(TmpPath: FilePath, *, UseDocker: bool) -> dict[str, str]:
    BinPath = TmpPath / "Bin"
    BinPath.mkdir()
    Source = FilePath(__file__).with_name("RepairPeer.py").read_text(encoding="utf-8")
    for PeerName in ("codex",) if UseDocker else ("codex", "docker"):
        PeerPath = BinPath / PeerName
        _ = PeerPath.write_text(f"#!{PythonExe}\n" + Source, encoding="utf-8")
        PeerPath.chmod(0o700)
    return {
        **ProcessEnvironment,
        "PATH": str(BinPath) + PathSeparator + ProcessEnvironment.get("PATH", ""),
    }


# the public command must use the authorized desktop profile and resume its saved authorization
@TestMark.skipif(Platform == "win32", reason="uses a posix executable protocol peer")
@TestMark.parametrize(
    "AdoptSaved,Concurrent", ((False, False), (True, False), (True, True))
)
def CheckResume(TmpPath: FilePath, AdoptSaved: bool, Concurrent: bool) -> None:
    RootPath = ResearchRoot()
    Capture = TmpPath / "Capture"
    _ = RunPipeline(
        RootPath / "re/solidworks/CatalogueEvidence/OfflineReplayFixture.py",
        Capture,
        "fresh_process",
        "--grouped",
    )
    Checkout = BuildCheckout(TmpPath, RootPath)
    Trace = TmpPath / "Calls.log"
    EnvValue = {
        **RepairEnv(TmpPath, UseDocker=False),
        "KIT_GAP_REPAIR_FAIL_PROVIDER": "1",
        "HOME": str(TmpPath),
        "USERPROFILE": str(TmpPath),
        "PYTHONPATH": str(RootPath / "re/automation"),
    }
    if Concurrent:
        EnvValue["KIT_GAP_REPAIR_WAIT_FOR_PAIR"] = "1"
    _ = EnvValue.pop("KIT_SOLIDWORKS_REPAIR_PROFILE", None)
    Profile = TmpPath / ".kit/desktop/SolidWorksRepair.json"
    Profile.parent.mkdir(parents=True)
    _ = Profile.write_text(
        DumpJson(
            {
                "image": "sha256:" + "a" * 64,
                "modules": [
                    "src/convert/adapters/solidworks/Core/Extrusion/ReadEndMode.py"
                ],
                "guidance": "Investigate the unresolved rule from the grouped evidence.",
                "max_calls": 2 if Concurrent else 1,
                **(
                    {"saved_catalogue": str(Capture / "CatalogueResult.json")}
                    if AdoptSaved
                    else {}
                ),
            }
        ),
        encoding="utf-8",
    )
    RunPath = TmpPath / "Programme"
    Command = (
        PythonExe,
        "-m",
        "KitCli",
        "run",
        "--root",
        str(Checkout),
        "solidworks",
        "--directory",
        str(RunPath),
    )
    for Extra in (
        ("--catalogue", "fixture", "--solidworks-host", str(TmpPath / "Host.json")),
        ("--resume",),
    ):
        Reply = RunProcess(
            (*Command, *Extra),
            cwd=TmpPath,
            env=EnvValue,
            check=False,
            capture_output=True,
            encoding="utf-8",
            timeout=300,
        )
        assert Reply.returncode == 2, Reply.stdout + Reply.stderr
        assert LoadJson(Reply.stdout)["status"] == "blocked"
        assert (
            RunPath / "CatalogueChunk000001Receipt.json"
        ).is_file() is not AdoptSaved
        assert not (RunPath / "CatalogueChunk000002.log").exists()
        if Concurrent and "--resume" not in Extra:
            Requests = list((TmpPath / "SavedCatalogueRepairs").rglob("Request.json"))
            assert len(Requests) == 2
            Requests[0].with_name("Proposal.json").unlink()
        Profile.unlink(missing_ok=True)
    InspectTrace(Trace, Concurrent, AdoptSaved)


# provider overlap and native admission are verified through the durable process trace
def InspectTrace(Trace: FilePath, Concurrent: bool, AdoptSaved: bool) -> None:
    if Concurrent:
        assert sorted(Trace.read_text(encoding="utf-8").splitlines()) == [
            "codex",
            "codex",
            "provider-overlap",
            "provider-overlap",
        ]
        return
    Expected = ["codex"] if AdoptSaved else ["catalogue-child", "codex"]
    assert Trace.read_text(encoding="utf-8").splitlines() == Expected


# a separate pinned checkout lets the real scheduler control a deterministic child process
def BuildCheckout(
    TmpPath: FilePath, RootPath: FilePath, CapturePriority: bool = False
) -> FilePath:
    Checkout = TmpPath / "Checkout"
    Script = FilePath("re/automation/EncoderRoundTrip/Programme.py")
    (Checkout / Script.parent).mkdir(parents=True)
    _ = CopyFile(RootPath / Script, Checkout / Script)
    Child = Checkout / "re/automation/InferenceGrid/RunFeatureCatalogue.py"
    Child.parent.mkdir(parents=True)
    PeerName = (
        "ContinuousCataloguePeer.py" if CapturePriority else "RepairCataloguePeer.py"
    )
    _ = CopyFile(FilePath(__file__).with_name(PeerName), Child)
    Module = Checkout / "src/convert/adapters/solidworks/Core/Extrusion/ReadEndMode.py"
    Module.parent.mkdir(parents=True)
    _ = Module.write_text("MODE = 1\n", encoding="utf-8")
    Commands = (
        ("init", "-q", "-b", "fixture"),
        ("add", "."),
        (
            "-c",
            "user.name=Catalogue process fixture",
            "-c",
            "user.email=catalogue@example.invalid",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-qm",
            "Pin catalogue fixture",
        ),
    )
    for Command in Commands:
        _ = RunProcess(["git", "-C", str(Checkout), *Command], check=True, timeout=30)
    return Checkout
