import json as JsonTools
import time as TimeTools
from pathlib import Path

from Runtime.ModelArguments import ModelArguments
from Runtime.ResumeBudget import ResumeBudget
from Runtime.RunAttempt import RunAttempt
from Runtime.ReadMissing import ReadMissing
from Runtime.ContinuePrompt import ContinuePrompt
from Runtime.Scoped.RunScoped import RunScoped


# hosted failures need actionable categories without exposing account credentials or untrusted model output
def RunTurns(
    Runtime: dict[str, object], Prompt: str, Timeout: float, Counts: dict[str, int]
) -> None:
    if Runtime.get("review_mode") == "adaptive-diff":
        RunScoped(Runtime, Prompt, Timeout, Counts)
        return
    CurrentRuntime = {**Runtime}
    Deadline = TimeTools.monotonic() + Timeout
    Session = None
    ContextRetried = False
    Previous = None
    for Attempt in range(2):
        Current = ModelArguments(CurrentRuntime)
        ReportPath = Path(f"ReviewOutput/Report-{Attempt}.json")
        Current[Current.index("--output-last-message") + 1] = (
            f"/output/Report-{Attempt}.json"
        )
        Current[Current.index("--name") + 1] += f"-{Attempt}"
        if Session is not None:
            Current[-1:] = ["resume", Session, "-"]
        Session = RunAttempt(
            Current,
            Prompt,
            max(0.001, Deadline - TimeTools.monotonic()),
            Session,
            Counts,
        )
        Report = JsonTools.loads(ReportPath.read_text())
        if type(Report.get("complete")) is not bool:
            raise ValueError("Invalid review completion state")
        Missing = ReadMissing(Runtime, Deadline)
        CurrentRuntime["budget_units"] = ResumeBudget(
            Runtime, Missing, Report["complete"]
        )
        CanContinue = int(str(CurrentRuntime["budget_units"])) > 0
        if (
            Attempt == 1
            or not CanContinue
            or Missing == Previous
            or (not Missing and (Report["complete"] or ContextRetried))
        ):
            ReportPath.replace("ReviewOutput/Report.json")
            return
        Previous = Missing
        ContextRetried = not Missing
        Prompt = ContinuePrompt(Missing)
