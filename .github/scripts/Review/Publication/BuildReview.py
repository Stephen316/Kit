import json as JsonTools
import sys as SysTools
from typing import cast

from Approval.ReadDecision import ReadDecision
from ObjectMap import ObjectMap
from Publication.BuildComments import BuildComments
from Publication.HasBudgetMut import HasBudgetMut
from ReviewBody import ReviewBody
from Validate import ValidateReport
from Security.ResolveInput import ResolveInput


# publication and offline inspection must use the same native payload and trusted decision rules
def BuildReview(
    Context: dict[str, object],
    Report: dict[str, object],
    ChangedFiles: list[dict[str, object]],
) -> dict[str, object]:
    if "review_deadline" in Context:
        _ = HasBudgetMut(Context)
    Decision = ReadDecision(Report, Context)
    Verdict = str(Decision["verdict"])
    return {
        "eligible": Decision["eligible"],
        "review": {
            "commit_id": Report["head"],
            "event": Verdict,
            "body": ReviewBody(Report, Context, Verdict),
            "comments": BuildComments(Report, ChangedFiles),
        },
    }


if __name__ == "__main__":

    # offline previews need the same validation boundary without any credential or network access
    KContext = ObjectMap(JsonTools.loads(ResolveInput(SysTools.argv[1]).read_text()))
    print(
        JsonTools.dumps(
            BuildReview(
                KContext,
                ValidateReport(
                    JsonTools.loads(ResolveInput(SysTools.argv[2]).read_text()),
                    KContext,
                ),
                cast(
                    list[dict[str, object]],
                    JsonTools.loads(ResolveInput(SysTools.argv[3]).read_text()),
                ),
            )
        )
    )
