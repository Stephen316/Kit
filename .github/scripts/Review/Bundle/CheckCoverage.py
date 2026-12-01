import subprocess as ProcessTools
from pathlib import Path

from ObjectMap import ObjectMap


# model assertions cannot replace independently recorded access to the complete immutable required sources
def CheckCoverage(Context: dict[str, object]) -> None:
    BundleData = ObjectMap(Context["bundle"])
    ProcessTools.run(
        [
            "node",
            (
                str(Path(__file__).with_name("Scoped") / "CheckScope.cjs")
                if "review_scope" in Context
                else str(Path(__file__).with_name("Validate.cjs"))
            ),
            *(
                []
                if "review_scope" in Context
                else [
                    "ReviewInput/Bundle/Manifest.json",
                    "ReviewCoverage/Reads.jsonl",
                ]
            ),
            str(BundleData["sha256"]),
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=60,
    )
