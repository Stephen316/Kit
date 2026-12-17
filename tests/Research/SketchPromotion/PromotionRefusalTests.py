import json as JsonCodec
import subprocess as Subprocess
import sys as System
import tempfile as TempFiles
from pathlib import Path as FilePath


# sealed input declarations must fail before any private file or decoder root is accessed
def CheckHeldout() -> None:
    RootPath = FilePath(__file__).resolve().parents[3]
    with TempFiles.TemporaryDirectory() as TempPath:
        LocalRoot = FilePath(TempPath)
        Manifest = LocalRoot / "Manifest.json"
        _ = Manifest.write_text(
            JsonCodec.dumps(
                {
                    "role": "discovery",
                    "split_receipt_sha256": "a" * 64,
                    "samples": [
                        {"role": "heldout", "path": "unavailable", "sha256": "b" * 64}
                    ],
                }
            ),
            encoding="utf-8",
        )
        OutputPath = LocalRoot / "Report.json"
        Result = Subprocess.run(
            [
                System.executable,
                str(RootPath / "re/automation/Acceptance/SketchPromotion/Run.py"),
                "--root",
                "unavailable",
                "--revision",
                "c" * 40,
                "--manifest",
                str(Manifest),
                "--output",
                str(OutputPath),
            ],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        assert Result.returncode == 1
        assert JsonCodec.loads(Result.stderr) == {"diagnostic_error": "ValueError"}
        assert not OutputPath.exists()
