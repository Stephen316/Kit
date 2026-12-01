import json as JsonTools
from pathlib import Path
from typing import cast

from ObjectMap import ObjectMap


# continuations must carry only verified remaining allowance without resetting the review guard
def ResumeBudget(
    Runtime: dict[str, object], Missing: list[object], IsComplete: bool
) -> int:
    UsageData = ObjectMap(JsonTools.loads(Path("ReviewUsage/Usage.json").read_text()))
    UsageLast = ObjectMap(cast(list[object], UsageData["attempts"])[-1])
    Remaining = (
        int(str(Runtime.get("budget_cents", 25))) * 10000000
        - int(str(UsageData["base_api_equivalent_nano_usd"]))
    ) // 1000
    CanContinue = UsageLast["usage_complete"] is True and Remaining > 0
    if not CanContinue and (
        UsageLast["usage_complete"] is not True or Missing or not IsComplete
    ):
        UsageData["status"] = (
            "budget_exhausted"
            if UsageLast["usage_complete"] is True
            else "usage_unavailable"
        )
        Path("ReviewUsage/Usage.json").write_text(
            JsonTools.dumps(UsageData, indent=2) + "\n"
        )
        raise RuntimeError(
            "Review paused because its spending allowance or verified usage is unavailable"
        )
    return Remaining if CanContinue else 0
