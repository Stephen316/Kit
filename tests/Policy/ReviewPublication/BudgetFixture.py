import datetime as DateTools
import json as JsonTools
from pathlib import Path


# real reservation processes share one server shaped ledger regardless of which worker starts them
def BudgetFixture(WorkPath: Path, CaseName: str) -> None:
    Reservations: dict[str, int] = (
        {f"{100 + Index}:1": 1000000000 for Index in range(100)}
        if CaseName == "sharedfull"
        else {}
    )
    State = {
        "day_utc": DateTools.datetime.now(DateTools.UTC).date().isoformat(),
        "spent_nano_usd": (
            -1
            if CaseName == "invalid"
            else (
                640000000
                if CaseName == "reconciled"
                else 98800000000 if CaseName == "lastslot" else 0
            )
        ),
        "reservations": Reservations,
    }
    _ = (WorkPath / "State.json").write_text(JsonTools.dumps(State))
    GhPath = WorkPath / "gh"
    _ = GhPath.write_text(
        "#!/usr/bin/env python3\nimport json,pathlib,sys\nroot=pathlib.Path(__file__).parent\nif '--method' in sys.argv:\n payload=json.load(sys.stdin)\n (root/'State.json').write_text(payload['value'])\nelse:\n print(json.dumps({'value':(root/'State.json').read_text()}))\n"
    )
    GhPath.chmod(0o700)
