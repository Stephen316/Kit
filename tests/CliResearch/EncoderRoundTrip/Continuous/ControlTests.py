from json import loads
from pathlib import Path
from subprocess import Popen, run
from sys import executable
from time import monotonic, sleep

from tests.CliResearch.EncoderRoundTrip.Continuous.StageDesktop import StageDesktop


# draining controls must leave the active child intact and exclude the following batch
def CheckDraining(TmpPath: Path) -> None:
    Checkout = StageDesktop(TmpPath)
    ScriptPath = Checkout / "re/automation/EncoderRoundTrip/DesktopProgramme.py"
    OutputPath = TmpPath / "Output"
    BaseArgs = [executable, str(ScriptPath), "--directory", str(OutputPath)]
    with Popen(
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
            "--contract-delay",
            "3",
        ],
        stdout=-1,
        stderr=-1,
        text=True,
    ) as Owner:
        Deadline = monotonic() + 30
        while not (OutputPath / "Batch000001/Started.json").exists():
            assert Owner.poll() is None
            assert monotonic() < Deadline
            sleep(0.05)
        Control = run(
            [*BaseArgs, "--pause"],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        assert Control.returncode == 0, Control.stderr
        OwnerOut, OwnerErr = Owner.communicate(timeout=30)
        assert Owner.returncode == 0, OwnerErr
    assert loads(OwnerOut)["status"] == "paused"
    assert (OutputPath / "Batch000001/BatchResult.json").exists()
    assert not (OutputPath / "Batch000002").exists()
    _ = (Checkout / "Source.sldprt").write_bytes(b"changed")
    Refused = run(
        [*BaseArgs, "--resume"], capture_output=True, text=True, timeout=30, check=False
    )
    assert Refused.returncode == 1
    assert "differs from saved plan" in Refused.stderr
    Stopped = run(
        [*BaseArgs, "--stop"], capture_output=True, text=True, timeout=30, check=False
    )
    assert Stopped.returncode == 0, Stopped.stderr
