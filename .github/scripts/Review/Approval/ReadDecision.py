from typing import cast

from ObjectMap import ObjectMap


# minor suggestions should remain visible without blocking an otherwise qualified approval
def ReadDecision(
    Report: dict[str, object], Context: dict[str, object]
) -> dict[str, object]:
    Settings = ObjectMap(Context["settings"])
    Priorities = cast(list[object], Settings["BlockingPriorities"])
    if Priorities != ["P1", "P2"]:
        raise ValueError("Unexpected blocking priority policy")
    HasBlocking = any(
        ObjectMap(Entry)["priority"] in Priorities
        for Entry in cast(list[object], Report["findings"])
    )
    IsEligible = bool(
        Report["complete"]
        and (
            (Context["input_complete"] and Report["scope_matches"])
            or (
                ObjectMap(Context["review_runtime"]).get("review_mode")
                == "adaptive-diff"
                and Report["score"] == 5
            )
        )
        and cast(int, Report["score"]) >= int(str(Settings["MinimumScore"]))
        and not HasBlocking
    )
    return {
        "eligible": IsEligible,
        "verdict": (
            "REQUEST_CHANGES"
            if HasBlocking
            else (
                "APPROVE"
                if IsEligible and ObjectMap(Context["approval_gate"])["passed"]
                else "COMMENT"
            )
        ),
    }
