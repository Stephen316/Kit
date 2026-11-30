import json as JsonTools
import os as OsTools
from pathlib import Path


# a verified skipped model step must release its reservation without treating an interrupted call as free
def RecordIdle() -> None:
    UsagePath = Path("ReviewUsage/Usage.json")
    if OsTools.environ["REVIEW_MODEL_STATUS"] != "skipped" or UsagePath.exists():
        return
    UsagePath.parent.mkdir(mode=0o700, exist_ok=True)
    UsagePath.write_text(
        JsonTools.dumps(
            {
                "run_id": OsTools.environ["GITHUB_RUN_ID"],
                "run_attempt": OsTools.environ["GITHUB_RUN_ATTEMPT"],
                "status": "model_not_started",
                "usage_complete": True,
                "base_api_equivalent_nano_usd": 0,
                "attempts": [],
            },
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    RecordIdle()
