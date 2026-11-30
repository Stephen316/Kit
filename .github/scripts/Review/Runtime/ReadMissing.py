import json as JsonTools
import subprocess as ProcessTools
import time as TimeTools


# trusted source receipts must identify unfinished work rather than relying on model assertions
def ReadMissing(Runtime: dict[str, object], Deadline: float) -> list[object]:
    Coverage = ProcessTools.run(
        [
            "node",
            ".github/scripts/Review/Bundle/Validate.cjs",
            "ReviewInput/Bundle/Manifest.json",
            "ReviewCoverage/Reads.jsonl",
            str(Runtime["bundle_sha256"]),
            "--missing",
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=max(0.001, Deadline - TimeTools.monotonic()),
    )
    Missing = JsonTools.loads(Coverage.stdout)["missing"]
    if not isinstance(Missing, list):
        raise ValueError("Invalid trusted coverage response")
    return Missing
