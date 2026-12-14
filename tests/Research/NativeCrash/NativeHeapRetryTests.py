from os import environ as HostEnv
from pathlib import Path as FilePath
from subprocess import run as RunProcess
import sys as System

from pytest import mark as TestMark


# owned fatal exit handling must cross real windows process and cleanup boundaries
@TestMark.skipif(System.platform != "win32", reason="Windows owned process exit codes")
def CheckCrashRetry(TmpPath: FilePath) -> None:
    RootValue = FilePath(__file__).resolve().parents[3]
    Outcome = RunProcess(
        [
            System.executable,
            "-B",
            str(
                RootValue
                / "re/automation/Acceptance/NativeHeapFailure20261207/RunProof.py"
            ),
            str(TmpPath / "Proof"),
        ],
        cwd=RootValue,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert Outcome.returncode == 0, Outcome.stdout + Outcome.stderr


# explicit disk configuration must be checked through its process interface before native launch
def CheckDiskInput() -> None:
    RootValue = FilePath(__file__).resolve().parents[3]
    for Value, Expected in ((None, 0), ("not-bytes", 2), ("1", 2)):
        EnvValue = dict(HostEnv)
        _ = EnvValue.pop("KIT_DESKTOP_MIN_SYSTEM_FREE_BYTES", None)
        if Value is not None:
            EnvValue["KIT_DESKTOP_MIN_SYSTEM_FREE_BYTES"] = Value
        Outcome = RunProcess(
            [
                System.executable,
                "-I",
                "-B",
                str(RootValue / "re/automation/EncoderRoundTrip/DesktopDiskFloor.py"),
            ],
            env=EnvValue,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        assert Outcome.returncode == Expected, Outcome.stdout + Outcome.stderr
