import json as JsonTools
import time as TimeTools
from pathlib import Path

from Runtime.ModelArguments import ModelArguments
from Runtime.RunAttempt import RunAttempt
from Runtime.ReadMissing import ReadMissing
from Runtime.ContinuePrompt import ContinuePrompt


# hosted failures need actionable categories without exposing account credentials or untrusted model output
def RunProcess(Runtime: dict[str, object], Prompt: str, Timeout: float) -> None:
    Arguments = ModelArguments(Runtime)
    Deadline = TimeTools.monotonic() + Timeout
    Session = None
    ContextRetried = False
    Previous = None
    for Attempt in range(64):
        Current = Arguments.copy()
        ReportPath = Path(f"ReviewOutput/Report-{Attempt}.json")
        Current[Current.index("--output-last-message") + 1] = (
            f"/output/Report-{Attempt}.json"
        )
        Current[Current.index("--name") + 1] += f"-{Attempt}"
        if Session is not None:
            Current[-1:] = ["resume", Session, "-"]
        Session = RunAttempt(
            Current, Prompt, max(0.001, Deadline - TimeTools.monotonic()), Session
        )
        Report = JsonTools.loads(ReportPath.read_text())
        if type(Report.get("complete")) is not bool:
            raise ValueError("Invalid review completion state")
        Missing = ReadMissing(Runtime, Deadline)
        if (
            Attempt == 63
            or Missing == Previous
            or (not Missing and (Report["complete"] or ContextRetried))
        ):
            ReportPath.replace("ReviewOutput/Report.json")
            return
        Previous = Missing
        ContextRetried = not Missing
        Prompt = ContinuePrompt(Missing)
