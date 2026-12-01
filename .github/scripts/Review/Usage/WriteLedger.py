import json as JsonTools
import os as OsTools
import subprocess as ProcessTools

from ApiCall import ApiCall
from ObjectMap import ObjectMap
from Security.CheckRoute import CheckRoute


# the common reservation lock cannot release until github reads back the exact committed allowance
def WriteLedger(State: dict[str, object]) -> None:
    StateText = JsonTools.dumps(State, separators=(",", ":"))
    if len(StateText.encode()) > 48000:
        raise ValueError("Budget ledger exceeds variable capacity")
    RouteName = CheckRoute(
        f"repos/{OsTools.environ['GITHUB_REPOSITORY']}/environments/AccountReview/variables/ACCOUNT_REVIEW_SPENDING_LEDGER"
    )
    ProcessTools.run(
        [
            "gh",
            "api",
            RouteName,
            "--hostname",
            "github.com",
            "--method",
            "PATCH",
            "--input",
            "-",
        ],
        input=JsonTools.dumps(
            {"name": "ACCOUNT_REVIEW_SPENDING_LEDGER", "value": StateText}
        ),
        text=True,
        capture_output=True,
        check=True,
        timeout=30,
    )
    Accepted = ObjectMap(ApiCall(RouteName))
    if Accepted["value"] != StateText:
        raise ValueError("Shared budget persistence was not verified")
