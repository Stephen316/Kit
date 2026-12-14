from hashlib import sha256
from json import loads
from pathlib import Path
from subprocess import run
from sys import executable

from tests.CliResearch.EncoderRoundTrip.Continuous.AcceptedPacket import AcceptedPacket
from tests.CliResearch.EncoderRoundTrip.Continuous.StageDesktop import StageDesktop


# later verified acceptance must append a handoff without replacing sealed failure evidence or rerunning the failed batch
def CheckLaterProof(TmpPath: Path) -> None:
    Checkout = StageDesktop(TmpPath)
    ScriptPath = Checkout / "re/automation/EncoderRoundTrip/DesktopProgramme.py"
    OutputPath = TmpPath / "Output"
    BaseArgs = [executable, str(ScriptPath), "--directory", str(OutputPath)]
    Reply = run(
        [
            *BaseArgs,
            "--source",
            str(Checkout / "Source.sldprt"),
            "--template",
            str(Checkout / "Template.prtdot"),
            "--depth-mm",
            "12.31",
            "--batches",
            "2",
            "--contract-fail-first",
        ],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert Reply.returncode == 2, Reply.stderr
    ReceiptPath = OutputPath / "Batch000001Receipt.json"
    OriginalHash = sha256(ReceiptPath.read_bytes()).hexdigest()
    AcceptedPath = AcceptedPacket(Checkout, OutputPath, TmpPath / "Accepted")
    Resumed = run(
        [*BaseArgs, "--resume", "--accept-correction", str(AcceptedPath)],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert Resumed.returncode == 0, Resumed.stderr
    Summary = loads(Resumed.stdout)
    assert Summary["status"] == "completed"
    assert Summary["passed_batches"] == 1
    assert sha256(ReceiptPath.read_bytes()).hexdigest() == OriginalHash
    assert (
        loads((OutputPath / "Batch000001/BatchResult.json").read_bytes())["status"]
        == "failed"
    )
    assert (OutputPath / "Batch000001Handoff.json").exists()
    Again = run(
        [*BaseArgs, "--resume"], capture_output=True, text=True, timeout=60, check=False
    )
    assert Again.returncode == 0, Again.stderr
    assert loads(Again.stdout)["passed_batches"] == 1
