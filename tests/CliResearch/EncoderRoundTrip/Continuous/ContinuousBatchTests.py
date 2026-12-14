from json import loads
from pathlib import Path
from subprocess import run
from sys import executable

from pytest import mark

from tests.CliResearch.EncoderRoundTrip.Continuous.StageDesktop import StageDesktop


# repeated batches must publish distinct sealed process results before reaching their requested bound
def CheckRepeated(TmpPath: Path) -> None:
    Checkout = StageDesktop(TmpPath)
    ScriptPath = Checkout / "re/automation/EncoderRoundTrip/DesktopProgramme.py"
    OutputPath = TmpPath / "Output"
    Reply = run(
        [
            executable,
            str(ScriptPath),
            "--directory",
            str(OutputPath),
            "--source",
            str(Checkout / "Source.sldprt"),
            "--template",
            str(Checkout / "Template.prtdot"),
            "--depth-mm",
            "12.31",
            "--batches",
            "2",
        ],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert Reply.returncode == 0, Reply.stderr
    assert loads(Reply.stdout)["passed_batches"] == 2
    assert len(list(OutputPath.glob("Batch*Receipt.json"))) == 2
    Resumed = run(
        [executable, str(ScriptPath), "--directory", str(OutputPath), "--resume"],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert Resumed.returncode == 0, Resumed.stderr
    assert loads(Resumed.stdout)["batches"] == 2
    Tampered = OutputPath / "Batch000001/BatchResult.json"
    _ = Tampered.write_text('{"status":"changed"}', encoding="utf-8")
    Refused = run(
        [executable, str(ScriptPath), "--directory", str(OutputPath), "--resume"],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert Refused.returncode == 1
    assert "evidence differs" in Refused.stderr


# transport success cannot hide failed batches or an offline correction awaiting native measurement
@mark.parametrize(
    "BatchArgs",
    (
        ("--contract-status", "failed"),
        ("--contract-correction",),
        ("--contract-correction", "--contract-accepted"),
    ),
)
def CheckBlockers(TmpPath: Path, BatchArgs: tuple[str, ...]) -> None:
    Checkout = StageDesktop(TmpPath)
    ScriptPath = Checkout / "re/automation/EncoderRoundTrip/DesktopProgramme.py"
    OutputPath = TmpPath / "Output"
    Reply = run(
        [
            executable,
            str(ScriptPath),
            "--directory",
            str(OutputPath),
            "--source",
            str(Checkout / "Source.sldprt"),
            "--template",
            str(Checkout / "Template.prtdot"),
            "--depth-mm",
            "12.31",
            "--batches",
            "2",
            *BatchArgs,
        ],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert Reply.returncode == 2, Reply.stderr
    assert loads(Reply.stdout)["status"] == "blocked"
    assert len(list(OutputPath.glob("Batch*Receipt.json"))) == 1
