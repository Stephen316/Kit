# failed input preparation still needs trusted metadata for native reporting and reaction cleanup
def MakeContext(
    Evidence: dict[str, object],
    PullData: dict[str, object],
    Settings: dict[str, object],
    RequestId: int | None,
) -> dict[str, object]:
    return {
        "evidence": Evidence,
        "title": PullData["title"],
        "body": PullData["body"],
        "mention_comment": RequestId,
        **(
            {"review_target": Settings["ReviewTarget"]}
            if "ReviewTarget" in Settings
            else {}
        ),
        "review_runtime": {
            "model": Settings["Model"],
            "reasoning_effort": Settings["ReasoningEffort"],
            "budget_cents": Settings.get("ReviewBudgetCents", 25),
            "target_cents": Settings.get("ReviewTargetCents", 20),
            "execution_seconds": Settings.get("ExecutionSeconds", 300),
            **(
                {"service_tier": Settings["ServiceTier"]}
                if "ServiceTier" in Settings
                else {}
            ),
        },
        "policy_sha": Settings["PolicyRevision"],
        "input_complete": False,
        "changed_file_count": PullData["changed_files"],
        "files": [],
    }
