import datetime as DateTools
import json as JsonTools
import os as OsTools
import re as RegexTools

from ApiCall import ApiCall
from ObjectMap import ObjectMap


# one protected server side ledger must remain authoritative across every runner and utc rollover
def ReadLedger() -> dict[str, object]:
    Variable = ObjectMap(
        ApiCall(
            f"repos/{OsTools.environ['GITHUB_REPOSITORY']}/environments/AccountReview/variables/ACCOUNT_REVIEW_SPENDING_LEDGER"
        )
    )
    State = ObjectMap(JsonTools.loads(str(Variable["value"])))
    DayText = DateTools.datetime.now(DateTools.UTC).date().isoformat()
    if DateTools.date.fromisoformat(
        str(State["day_utc"])
    ) > DateTools.date.fromisoformat(DayText):
        raise ValueError("Budget ledger is from the future")
    SpentNano = State["spent_nano_usd"]
    if type(SpentNano) is not int or SpentNano < 0:
        raise ValueError("Invalid shared spending")
    for RecordKey, Amount in ObjectMap(State["reservations"]).items():
        if (
            not RegexTools.fullmatch(r"[1-9][0-9]*:[1-9][0-9]*", RecordKey)
            or type(Amount) is not int
            or Amount <= 0
        ):
            raise ValueError("Invalid shared reservation")
    if State["day_utc"] != DayText:
        State["day_utc"] = DayText
        State["spent_nano_usd"] = 0
    return State
