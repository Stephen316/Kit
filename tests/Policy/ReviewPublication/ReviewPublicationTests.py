import tempfile as TempTools
from pathlib import Path
from typing import cast

import pytest as Pytest

from tests.Policy.ReviewPublication.CreateInput import CreateInput
from tests.Policy.ReviewPublication.MakeFixture import MakeFixture
from tests.Policy.ReviewPublication.RunPreview import RunPreview


# native payload previews must preserve real diff locations advisory verdicts and canonical request receipts together
@Pytest.mark.parametrize(
    "CaseName",
    (
        "clean",
        "P1",
        "P2",
        "P3",
        "partial",
        "scope",
        "score",
        "pending",
        "expired",
        "expired-blocking",
        "added",
        "removed",
        "renamed",
        "outside",
        "missing",
        "truncated",
    ),
)
def CheckPublisher(CaseName: str) -> None:
    RootPath = Path(__file__).resolve().parents[3]
    Context, Report = CreateInput(RootPath, CaseName)
    with TempTools.TemporaryDirectory() as TempName:
        TempPath = Path(TempName)
        Result = RunPreview(
            RootPath, TempPath, Context, Report, MakeFixture(TempPath, CaseName)
        )
    ReviewData = cast(dict[str, object], Result["review"])
    Expected = (
        "REQUEST_CHANGES"
        if CaseName in ("P1", "P2", "expired-blocking")
        else (
            "COMMENT"
            if CaseName in ("partial", "scope", "score", "pending", "expired")
            else "APPROVE"
        )
    )
    assert ReviewData["event"] == Expected
    assert Result["eligible"] is (
        CaseName not in ("P1", "P2", "partial", "scope", "score", "expired-blocking")
    )
    assert ReviewData["commit_id"] == Report["head"]
    assert str(ReviewData["body"]).endswith(
        "\n\nMention comment: 123\n\nReview snapshot: review:process-fixture"
    )
    Comments = cast(list[dict[str, object]], ReviewData["comments"])
    assert len(Comments) == (
        0 if CaseName in ("clean", "outside", "missing", "truncated") else 1
    )
    if not Comments:
        return
    assert Comments[0]["path"] == "Source.py"
    assert Comments[0]["line"] == 2
    assert Comments[0]["side"] == ("LEFT" if CaseName == "removed" else "RIGHT")
    assert "@example" not in str(Comments[0]["body"])
    assert "<markup>" not in str(Comments[0]["body"])
    assert ("advisory" in str(Comments[0]["body"])) is (
        CaseName not in ("P1", "P2", "expired-blocking")
    )
    if CaseName in ("expired", "expired-blocking"):
        assert "deadline expired" in str(ReviewData["body"])
