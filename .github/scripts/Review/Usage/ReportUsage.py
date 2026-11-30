import json as JsonTools
import os as OsTools
from pathlib import Path

from ObjectMap import ObjectMap
from Security.ResolveChannel import ResolveChannel


# contributors need visible cache and budget reports without raw model output or account secrets
def ReportUsage() -> None:
    UsagePath = Path("ReviewUsage/Usage.json")
    if not UsagePath.exists():
        return
    Usage = ObjectMap(JsonTools.loads(UsagePath.read_text()))
    SpentNano = int(str(Usage.get("base_api_equivalent_nano_usd", 0)))
    TargetCents = int(str(Usage.get("review_target_cents", 20)))
    BudgetCents = int(str(Usage.get("review_budget_cents", 25)))
    Status = (
        "limit reached"
        if Usage.get("status") == "budget_exhausted"
        or SpentNano >= BudgetCents * 10000000
        else (
            "target reached" if SpentNano >= TargetCents * 10000000 else "within budget"
        )
    )
    if Usage.get("usage_complete") is not True and Status != "limit reached":
        Status = "usage unverified; paused"
    Counters = (
        "complete"
        if Usage.get("usage_complete") is True
        else "partial or unavailable; reservation retained"
    )
    with ResolveChannel(OsTools.environ["GITHUB_STEP_SUMMARY"]).open(
        "a"
    ) as SummaryFile:
        SummaryFile.write(
            f"Review usage: {Status}. Base API-equivalent estimate ${SpentNano / 1000000000:.6f}; target ${TargetCents / 100:.2f}; limit ${BudgetCents / 100:.2f}. Counters: {Counters}. Input tokens: {Usage.get('reported_input_tokens', 'unknown')}; cached subset: {Usage.get('reported_cached_input_tokens', 'unknown')}; output: {Usage.get('reported_output_tokens', 'unknown')}. These are not actual API charges or a percentage of Pro allowance.\n"
        )


if __name__ == "__main__":
    ReportUsage()
