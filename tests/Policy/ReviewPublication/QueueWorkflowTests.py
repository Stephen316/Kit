from pathlib import Path
from re import DOTALL, MULTILINE, finditer


# normal workflow sections expose policy edges while actionlint and zizmor validate full yaml semantics
def CheckQueueFlow() -> None:
    RootPath = Path(__file__).resolve().parents[3]
    Workflow = (RootPath / ".github/workflows/AccountReview.yml").read_text()
    JobMaps = {
        MatchData[1]: MatchData[2]
        for MatchData in finditer(
            r"^  ([a-z]+):\n(.*?)(?=\n  [a-z]+:\n|\Z)", Workflow, DOTALL | MULTILINE
        )
    }
    assert "needs: admit" in JobMaps["acknowledge"]
    assert "concurrency:" not in JobMaps["acknowledge"]
    assert "CODEX_AUTH_JSON" not in JobMaps["acknowledge"]
    assert "secrets." not in JobMaps["admit"]
    assert "needs: [admit, budget]" in JobMaps["review"]
    assert "needs: [admit, acknowledge, budget, review]" in JobMaps["react"]
    assert "group: account-review-spending-ledger" in JobMaps["budget"]
    assert "needs.budget.outputs.allowed == 'true'" in JobMaps["review"]
    assert "environment: AccountReview" in JobMaps["review"]
    assert "group: ${{ needs.admit.outputs.group }}" in JobMaps["review"]
    assert "secrets.CODEX_AUTH_JSON_15" in JobMaps["review"]
    assert "secrets[" not in JobMaps["review"]
    assert "REVIEW_AUTH_SECRET: ${{ needs.admit.outputs.secret }}" in JobMaps["review"]
    assert (
        JobMaps["review"].index("run: python .github/scripts/Review/PollMentions.py")
        < JobMaps["review"].index("run: python .github/scripts/Review/Prepare.py")
        < JobMaps["review"].index("run: python .github/scripts/Review/RunModel.py")
    )
    assert "name: ReviewRequest" not in Workflow
