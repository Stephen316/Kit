import os as OsTools

import subprocess as ProcessTools

import sys as SysTools

import tempfile as TempTools

from pathlib import Path

import pytest as Pytest


# the real admission process must select every independent stream and reject invalid capacity
@Pytest.mark.parametrize("Capacity", ("", "1", "2", "15", "0", "16", "invalid"))
def CheckSlotFlow(Capacity: str) -> None:
    RootPath = Path(__file__).resolve().parents[3]
    with TempTools.TemporaryDirectory() as TempName:
        WorkPath = Path(TempName)
        Outputs: list[str] = []
        for RunNumber in range(1, 31):
            OutputPath = WorkPath / f"Output{RunNumber}"
            Result = ProcessTools.run(
                [
                    SysTools.executable,
                    str(RootPath / ".github/scripts/Review/SelectSlot.py"),
                ],
                cwd=WorkPath,
                env={
                    **OsTools.environ,
                    "GITHUB_OUTPUT": str(OutputPath),
                    "GITHUB_RUN_NUMBER": str(RunNumber),
                    "REVIEW_CAPACITY": Capacity,
                },
                capture_output=True,
                text=True,
                timeout=20,
                check=False,
            )
            if Capacity in ("0", "16", "invalid"):
                assert Result.returncode != 0
                assert not OutputPath.exists()
                continue
            assert Result.returncode == 0, Result.stderr
            Outputs.append(OutputPath.read_text())
        if Outputs:
            assert len(set(Outputs)) == int(Capacity or "1")
            assert Outputs[0] == (
                "secret=CODEX_AUTH_JSON"
                + ("_01" if Capacity in ("2", "15") else "")
                + "\ngroup=account-review-auth\n"
            )
            if Capacity == "15":
                assert (
                    Outputs[14]
                    == "secret=CODEX_AUTH_JSON_15\ngroup=account-review-auth-15\n"
                )
