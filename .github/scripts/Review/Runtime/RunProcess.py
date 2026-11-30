from Runtime.RunTurns import RunTurns
from Runtime.Diagnostics.EventCounts import EventCounts
from Runtime.Diagnostics.WriteDiagnostic import WriteDiagnostic


# hosted failures need actionable categories without exposing account credentials or untrusted model output
def RunProcess(Runtime: dict[str, object], Prompt: str, Timeout: float) -> None:
    Counts = EventCounts()
    Outcome = "failure"
    try:
        RunTurns(Runtime, Prompt, Timeout, Counts)
        Outcome = "success"
    except TimeoutError:
        Outcome = "timeout"
        raise
    finally:
        WriteDiagnostic(Counts, Outcome, str(Runtime["bundle_sha256"]))
