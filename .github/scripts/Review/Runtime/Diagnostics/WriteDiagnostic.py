import json as JsonTools
from pathlib import Path

from Runtime.Diagnostics.ReadCoverage import ReadCoverage


# diagnostics explain execution boundaries without retaining model content or changing approval evidence
def WriteDiagnostic(Counts: dict[str, int], Outcome: str, Digest: str) -> None:
    OutputPath = Path("ReviewOutput")
    OutputPath.mkdir(exist_ok=True)
    Result = {
        "schema": 1,
        "process": Outcome,
        "events": Counts,
        "source_delivery": ReadCoverage(Digest),
        "report_available": (OutputPath / "Report.json").is_file(),
    }
    (OutputPath / "Diagnostics.json").write_text(JsonTools.dumps(Result) + "\n")
