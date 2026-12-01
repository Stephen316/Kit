import json as JsonTools
import os as OsTools
from pathlib import Path

from ObjectMap import ObjectMap
from Security.ResolveChannel import ResolveChannel
from Usage.ReadLedger import ReadLedger
from Usage.WriteLedger import WriteLedger


# serialized durable reservations prevent parallel reviews from all spending the same remaining daily allowance
def ReserveBudget() -> None:
    Config = ObjectMap(
        ObjectMap(
            JsonTools.loads(
                Path(".agents/skills/standard-pr-practice/ReviewBot.json").read_text()
            )
        )["AccountReview"]
    )
    RunCents = int(str(Config["ReviewBudgetCents"]))
    DailyCents = int(str(Config["DailyBudgetCents"]))
    if not 1 <= RunCents <= DailyCents <= 10000:
        raise ValueError("Invalid review spending limits")
    State = ReadLedger()
    DayText = str(State["day_utc"])
    Reservations = ObjectMap(State["reservations"])
    SpentNano = int(str(State["spent_nano_usd"])) + sum(
        int(str(Amount)) for Amount in Reservations.values()
    )
    RunKey = (
        f"{OsTools.environ['GITHUB_RUN_ID']}:{OsTools.environ['GITHUB_RUN_ATTEMPT']}"
    )
    IsAllowed = (
        int(str(Reservations.get(RunKey, 0))) > 0
        or SpentNano + RunCents * 10000000 <= DailyCents * 10000000
    )
    if IsAllowed:
        Reservations[RunKey] = RunCents * 10000000
        WriteLedger(State)
    Path("ReviewBudget").mkdir(mode=0o700)
    Path("ReviewBudget/Budget.json").write_text(
        JsonTools.dumps(
            {
                "run_id": OsTools.environ["GITHUB_RUN_ID"],
                "run_attempt": OsTools.environ["GITHUB_RUN_ATTEMPT"],
                "day_utc": DayText,
                "reserved_nano_usd": RunCents * 10000000 if IsAllowed else 0,
                "observed_and_reserved_nano_usd": SpentNano,
                "daily_budget_cents": DailyCents,
                "review_budget_cents": RunCents,
                "allowed": IsAllowed,
            },
            indent=2,
        )
        + "\n"
    )
    with ResolveChannel(OsTools.environ["GITHUB_OUTPUT"]).open("a") as OutputFile:
        OutputFile.write(
            f"allowed={'true' if IsAllowed else 'false'}\nreview_cents={RunCents}\n"
        )
    with ResolveChannel(OsTools.environ["GITHUB_STEP_SUMMARY"]).open(
        "a"
    ) as SummaryFile:
        SummaryFile.write(
            f"Review budget: ${RunCents / 100:.2f}; daily API-equivalent budget: ${DailyCents / 100:.2f}; observed/reserved: ${SpentNano / 1000000000:.4f}. {'Daily pool fully reserved' if IsAllowed and SpentNano + RunCents * 10000000 >= DailyCents * 10000000 else 'Reserved' if IsAllowed else 'Paused for daily budget'}\n"
        )


if __name__ == "__main__":
    ReserveBudget()
