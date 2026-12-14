import hashlib as Hashlib
import json as JsonCodec
import subprocess as Subprocess
import sys as System
import tempfile as TempFiles
from pathlib import Path as FilePath


# the independent verifier process must reject forged lifetime and control receipts before accepting inventory
def CheckReceipts() -> None:
    RootPath = FilePath(__file__).resolve().parents[3]
    with TempFiles.TemporaryDirectory() as TempPath:
        OutputPath = FilePath(TempPath)
        Manifest = OutputPath / "Manifest.json"
        _ = Manifest.write_text("{}", encoding="utf-8")
        Report = {
            "schema": "kit-sketch-identity-observation/1",
            "manifest_sha256": Hashlib.sha256(Manifest.read_bytes()).hexdigest(),
            "process_id": 7,
            "native_to_archive_bijection": False,
            "native_acceptance": "not_established",
        }
        _ = (OutputPath / "SketchIdentity.json").write_text(
            JsonCodec.dumps(Report), encoding="utf-8"
        )
        _ = (OutputPath / "sketch-identity-owner.json").write_text(
            JsonCodec.dumps(
                {
                    "pid": 7,
                    "owned_process_exit_observed": True,
                    "forced_owned_cleanup": True,
                    "unrelated_processes_preserved": True,
                }
            ),
            encoding="utf-8",
        )
        _ = (OutputPath / "sketch-identity-native.json").write_text(
            JsonCodec.dumps(
                {
                    "pid": 7,
                    "initial_documents": 0,
                    "background_control": True,
                    "normal_exit_requested": True,
                    "cleanup_errors": [],
                }
            ),
            encoding="utf-8",
        )
        Result = Subprocess.run(
            [
                System.executable,
                "-B",
                str(RootPath / "re/automation/Acceptance/SketchIdentity/Verify.py"),
                "--output",
                str(OutputPath),
                "--manifest",
                str(Manifest),
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert Result.returncode == 1
        assert JsonCodec.loads(Result.stderr) == {"error_class": "ValueError"}
        assert Result.stdout == ""


# startup refusal and shutdown codes must be checked across real process boundaries before native dispatch
def CheckLifecycle(TmpPath: FilePath) -> None:
    RootPath = FilePath(__file__).resolve().parents[3]
    Result = Subprocess.run(
        [
            System.executable,
            "-B",
            str(
                RootPath
                / "re/automation/Acceptance/SketchIdentity/LifecycleProcessSmoke.py"
            ),
            "--directory",
            str(TmpPath),
        ],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert Result.returncode == 0, Result.stderr
    assert JsonCodec.loads(Result.stdout)["status"] == "passed"
