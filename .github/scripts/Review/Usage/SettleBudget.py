import json as JsonTools
import os as OsTools
from pathlib import Path

from ObjectMap import ObjectMap
from Usage.ReadLedger import ReadLedger
from Usage.WriteLedger import WriteLedger


# completed work returns unused reservations exactly once while unknown charges retain the full reserved cost
def SettleBudget() -> None:
    State = ReadLedger()
    Reservations = ObjectMap(State["reservations"])
    RunKey = (
        f"{OsTools.environ['GITHUB_RUN_ID']}:{OsTools.environ['GITHUB_RUN_ATTEMPT']}"
    )
    if RunKey not in Reservations:
        return
    Charge = int(str(Reservations.pop(RunKey)))
    UsagePath = Path("ReviewUsage/Usage.json")
    if UsagePath.exists():
        Usage = ObjectMap(JsonTools.loads(UsagePath.read_text()))
        if (
            str(Usage["run_id"]) != OsTools.environ["GITHUB_RUN_ID"]
            or str(Usage["run_attempt"]) != OsTools.environ["GITHUB_RUN_ATTEMPT"]
        ):
            raise ValueError("Budget settlement run mismatch")
        Reported = int(str(Usage.get("base_api_equivalent_nano_usd", 0)))
        if Reported < 0:
            raise ValueError("Invalid settled spending")
        Charge = (
            Reported if Usage.get("usage_complete") is True else max(Charge, Reported)
        )
    State["spent_nano_usd"] = int(str(State["spent_nano_usd"])) + Charge
    WriteLedger(State)


if __name__ == "__main__":
    SettleBudget()
