from json import dumps as DumpJson, loads as LoadJson
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe, platform as Platform

from pytest import mark as TestMark

from tests.CliResearch.CatalogueReplay.RepairTests import BuildCheckout, RepairEnv
from tests.CliResearch.ResearchRoot import ResearchRoot
from tests.Research.Inference.Authoring.Pipeline.RunPipeline import RunPipeline


# provider latency and failure must not hold an independent native child behind the repair gate
@TestMark.skipif(Platform == "win32", reason="uses posix executable protocol peers")
@TestMark.parametrize(
    ("SeedSaved", "PauseRun", "ReaderFailure", "LegacyStart", "UnknownFailure"),
    (
        (False, False, False, False, False),
        (True, False, False, False, False),
        (False, True, False, False, False),
        (True, True, False, False, False),
        (False, False, True, False, False),
        (False, False, True, True, False),
        (False, False, True, False, True),
    ),
)
def CheckOverlap(
    TmpPath: FilePath,
    SeedSaved: bool,
    PauseRun: bool,
    ReaderFailure: bool,
    LegacyStart: bool,
    UnknownFailure: bool,
) -> None:
    Command, EnvValue = MakeOverlap(
        TmpPath, SeedSaved, PauseRun, ReaderFailure, UnknownFailure
    )
    StartArgs = [
        "--catalogue",
        "fixture",
        "--solidworks-host",
        str(TmpPath / "Host.json"),
    ]
    OriginalReceipt = None
    if LegacyStart:
        Legacy = RunProcess(
            [Entry for Entry in Command if Entry != "--capture-priority"] + StartArgs,
            cwd=TmpPath,
            env=EnvValue,
            check=False,
            capture_output=True,
            encoding="utf-8",
            timeout=180,
        )
        assert Legacy.returncode == 1, Legacy.stdout + Legacy.stderr
        OriginalReceipt = (
            TmpPath / "Programme/CatalogueChunk000001Receipt.json"
        ).read_bytes()
    for Extra in (
        (["--resume"], ["--resume"]) if LegacyStart else (StartArgs, ["--resume"])
    ):
        Reply = RunProcess(
            [*Command, *Extra],
            cwd=TmpPath,
            env=EnvValue,
            check=False,
            capture_output=True,
            encoding="utf-8",
            timeout=180,
        )
        ExpectedCode = (
            0 if PauseRun and "--resume" not in Extra else 1 if ReaderFailure else 2
        )
        assert Reply.returncode == ExpectedCode, Reply.stdout + Reply.stderr
        Outcome = LoadJson(Reply.stdout)
        assert Outcome["capture_priority"] is True
        assert Outcome["repairs"]["repair_blocked"] is True
        if UnknownFailure:
            assert not (TmpPath / "Programme/CatalogueChunk000002Receipt.json").exists()
        else:
            assert (TmpPath / "Programme/CatalogueChunk000002Receipt.json").is_file()
    VerifyTrace(TmpPath, UnknownFailure, PauseRun, OriginalReceipt, SeedSaved)


# capture and repair receipts must retain the expected overlap and recovery history
def VerifyTrace(
    TmpPath: FilePath,
    UnknownFailure: bool,
    PauseRun: bool,
    OriginalReceipt: bytes | None,
    SeedSaved: bool,
) -> None:
    Trace = (TmpPath / "Calls.log").read_text(encoding="utf-8").splitlines()
    assert Trace.count("catalogue-child") == (
        1 if UnknownFailure else 3 if PauseRun else 2
    )
    assert Trace.count("codex") == 1
    assert Trace.count("native-repair-overlap") == (0 if UnknownFailure else 1)
    assert "native-stalled-on-repair" not in Trace
    if OriginalReceipt is not None:
        assert (
            TmpPath / "Programme/CatalogueChunk000001Receipt.json"
        ).read_bytes() == OriginalReceipt
        assert (TmpPath / "Programme/RecoveredCaptureChunk000001Receipt.json").is_file()
    if SeedSaved:
        assert len(list((TmpPath / "SharedRepairState").rglob("Request.json"))) == 1


# independent capture must retain its profile and isolated provider settings
def MakeOverlap(
    TmpPath: FilePath,
    SeedSaved: bool,
    PauseRun: bool,
    ReaderFailure: bool,
    UnknownFailure: bool,
) -> tuple[list[str], dict[str, str]]:
    RootPath = ResearchRoot()
    Capture = TmpPath / "Capture"
    _ = RunPipeline(
        RootPath / "re/solidworks/CatalogueEvidence/OfflineReplayFixture.py",
        Capture,
        "fresh_process",
        "--grouped",
    )
    Checkout = BuildCheckout(TmpPath, RootPath, CapturePriority=True)
    Profile = TmpPath / "Profile.json"
    _ = Profile.write_text(
        DumpJson(
            {
                "image": "sha256:" + "a" * 64,
                "modules": [
                    "src/convert/adapters/solidworks/Core/Extrusion/ReadEndMode.py"
                ],
                "guidance": "Preserve the evidenced decoder rule and collect distinguishing native controls",
                "max_calls": 1,
            }
        ),
        encoding="utf-8",
    )
    EnvValue = {
        **RepairEnv(TmpPath, UseDocker=False),
        "KIT_CAPTURE_PRIORITY": "1",
        "PYTHONPATH": str(RootPath / "re/automation"),
    }
    _ = EnvValue.pop("KIT_SOLIDWORKS_REPAIR_PROFILE", None)
    if PauseRun:
        EnvValue["KIT_CAPTURE_PRIORITY_PAUSE"] = "1"
    if ReaderFailure:
        EnvValue["KIT_CAPTURE_PRIORITY_READER_FAILURE"] = "1"
    if UnknownFailure:
        EnvValue["KIT_CAPTURE_PRIORITY_UNKNOWN_FAILURE"] = "1"
        EnvValue["KIT_CAPTURE_PRIORITY_FAIL_NOW"] = "1"
    Command = [
        PythonExe,
        "-m",
        "KitCli",
        "run",
        "--root",
        str(Checkout),
        "solidworks",
        "--capture-priority",
        "--directory",
        str(TmpPath / "Programme"),
    ]
    if SeedSaved:
        SharedState = TmpPath / "SharedRepairState"
        SharedState.mkdir()
        Command.extend(("--repair-state", str(SharedState)))
        ProfileValue = LoadJson(Profile.read_bytes())
        ProfileValue["saved_catalogue"] = str(Capture / "CatalogueResult.json")
        Standing = TmpPath / ".kit/desktop/SolidWorksRepair.json"
        Standing.parent.mkdir(parents=True)
        _ = Standing.write_text(DumpJson(ProfileValue), encoding="utf-8")
        EnvValue["KIT_SOLIDWORKS_REPAIR_PROFILE"] = str(Standing)
    else:
        Command.extend(("--codex-repair", str(Profile)))
    return Command, EnvValue
