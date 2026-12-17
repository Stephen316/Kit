import hashlib as Hashlib
import json as JsonCodec
import subprocess as Subprocess
import sys as System
import tempfile as TempFiles
from pathlib import Path as FilePath


# real native input must retain refusal evidence across independent decoder processes without qualifying semantics
def CheckPromotion() -> None:
    RootPath = FilePath(__file__).resolve().parents[3]
    Revision = Subprocess.check_output(
        ["git", "-C", str(RootPath), "rev-parse", "HEAD"], text=True
    ).strip()
    AssetPath = RootPath / "re/solidworks/examples/.SLDPRT/example.SLDPRT"
    RawDigest = Hashlib.sha256(AssetPath.read_bytes()).hexdigest()
    with TempFiles.TemporaryDirectory() as TempPath:
        LocalRoot = FilePath(TempPath)
        Manifest = LocalRoot / "Manifest.json"
        _ = Manifest.write_text(
            JsonCodec.dumps(
                {
                    "role": "discovery",
                    "split_receipt_sha256": RawDigest,
                    "samples": [
                        {
                            "role": "discovery",
                            "path": str(AssetPath),
                            "sha256": RawDigest,
                        }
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
                str(RootPath),
                "--revision",
                Revision,
                "--manifest",
                str(Manifest),
                "--output",
                str(OutputPath),
            ],
            capture_output=True,
            text=True,
            timeout=360,
            check=False,
        )
        assert Result.returncode == 0, Result.stderr
        Report = JsonCodec.loads(OutputPath.read_text(encoding="utf-8"))
        assert Report["repeat_processes"] == 2
        assert Report["portable_complete"] is False
        assert Report["native_acceptance"] == "not_established"
        assert Report["results"][0]["raw_sha256"] == RawDigest
        assert Report["results"][0]["source"]["revision"] == Revision
        assert len(Report["results"][0]["neutral_sha256"]) == 64
        assert Hashlib.sha256(AssetPath.read_bytes()).hexdigest() == RawDigest
        assert str(RootPath) not in OutputPath.read_text(encoding="utf-8")
