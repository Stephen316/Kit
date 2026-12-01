import json as JsonTools
import os as OsTools
import subprocess as ProcessTools
import sys as SysTools
import tempfile as TempTools
from pathlib import Path
from typing import cast

import pytest as Pytest

from tests.Policy.ReviewPublication.BudgetFixture import BudgetFixture


# a single daily ledger must charge reservations across all slots and reject invalid shared state
@Pytest.mark.parametrize(
    "CaseName", ("empty", "sharedfull", "reconciled", "invalid", "lastslot")
)
def CheckBudgetFlow(CaseName: str) -> None:
    RootPath = Path(__file__).resolve().parents[3]
    with TempTools.TemporaryDirectory() as TempName:
        WorkPath = Path(TempName)
        BudgetFixture(WorkPath, CaseName)
        ConfigPath = WorkPath / ".agents/skills/standard-pr-practice"
        ConfigPath.mkdir(parents=True)
        _ = (ConfigPath / "ReviewBot.json").write_text(
            (
                RootPath / ".agents/skills/standard-pr-practice/ReviewBot.json"
            ).read_text()
        )
        Result = ProcessTools.run(
            [SysTools.executable, "-m", "Usage.ReserveBudget"],
            cwd=WorkPath,
            env={
                **OsTools.environ,
                "PATH": str(WorkPath) + OsTools.pathsep + OsTools.environ["PATH"],
                "PYTHONPATH": str(RootPath / ".github/scripts/Review"),
                "GITHUB_REPOSITORY": "TryUniCAD/Kit",
                "GITHUB_REF_NAME": "main",
                "GITHUB_RUN_ID": "9999",
                "GITHUB_RUN_ATTEMPT": "1",
                "GITHUB_OUTPUT": str(WorkPath / "Output"),
                "GITHUB_STEP_SUMMARY": str(WorkPath / "Summary"),
            },
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
        )
        if CaseName == "invalid":
            assert Result.returncode != 0
            return
        assert Result.returncode == 0, Result.stderr
        Report = cast(
            dict[str, object],
            JsonTools.loads((WorkPath / "ReviewBudget/Budget.json").read_text()),
        )
        State = cast(
            dict[str, object], JsonTools.loads((WorkPath / "State.json").read_text())
        )
        if CaseName in ("empty", "reconciled", "lastslot"):
            assert cast(dict[str, int], State["reservations"])["9999:1"] == 1200000000
    assert Report["allowed"] is (CaseName in ("empty", "reconciled", "lastslot"))
    assert Report["daily_budget_cents"] == 10000
    assert Report["review_budget_cents"] == 120
    assert Report["observed_and_reserved_nano_usd"] == (
        0
        if CaseName == "empty"
        else (
            640000000
            if CaseName == "reconciled"
            else 98800000000 if CaseName == "lastslot" else 100000000000
        )
    )


# independent worker processes must share admission and settle a reservation only once
def CheckSettlement() -> None:
    RootPath = Path(__file__).resolve().parents[3]
    with TempTools.TemporaryDirectory() as TempName:
        WorkPath = Path(TempName)
        BudgetFixture(WorkPath, "lastslot")
        ConfigPath = WorkPath / ".agents/skills/standard-pr-practice"
        ConfigPath.mkdir(parents=True)
        _ = (ConfigPath / "ReviewBot.json").write_text(
            (
                RootPath / ".agents/skills/standard-pr-practice/ReviewBot.json"
            ).read_text()
        )
        Environ = {
            **OsTools.environ,
            "PATH": str(WorkPath) + OsTools.pathsep + OsTools.environ["PATH"],
            "PYTHONPATH": str(RootPath / ".github/scripts/Review"),
            "GITHUB_REPOSITORY": "TryUniCAD/Kit",
            "GITHUB_REF_NAME": "main",
            "GITHUB_RUN_ATTEMPT": "1",
            "GITHUB_OUTPUT": str(WorkPath / "Output"),
            "GITHUB_STEP_SUMMARY": str(WorkPath / "Summary"),
        }
        for RunText, IsAllowed in (("9999", True), ("10000", False)):
            Result = ProcessTools.run(
                [SysTools.executable, "-m", "Usage.ReserveBudget"],
                cwd=WorkPath,
                env={**Environ, "GITHUB_RUN_ID": RunText},
                capture_output=True,
                text=True,
                check=False,
                timeout=120,
            )
            assert Result.returncode == 0, Result.stderr
            assert (
                JsonTools.loads((WorkPath / "ReviewBudget/Budget.json").read_text())[
                    "allowed"
                ]
                is IsAllowed
            )
            (WorkPath / "ReviewBudget/Budget.json").unlink()
            (WorkPath / "ReviewBudget").rmdir()
        (WorkPath / "ReviewUsage").mkdir()
        _ = (WorkPath / "ReviewUsage/Usage.json").write_text(
            JsonTools.dumps(
                {
                    "run_id": "9999",
                    "run_attempt": "1",
                    "usage_complete": True,
                    "base_api_equivalent_nano_usd": 100000000,
                }
            )
        )
        for _ in range(2):
            Result = ProcessTools.run(
                [SysTools.executable, "-m", "Usage.SettleBudget"],
                cwd=WorkPath,
                env={**Environ, "GITHUB_RUN_ID": "9999"},
                capture_output=True,
                text=True,
                check=False,
                timeout=120,
            )
            assert Result.returncode == 0, Result.stderr
            State = JsonTools.loads((WorkPath / "State.json").read_text())
            assert State["spent_nano_usd"] == 98900000000
            assert State["reservations"] == {}
