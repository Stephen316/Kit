import hashlib as Hashlib
import json as JsonCodec
import subprocess as Subprocess
import sys as System
import tempfile as TempFiles
from pathlib import Path as FilePath


# actual cli and controller boundaries must admit only the pinned discovery inventory job
def CheckIdentity() -> None:
    RootPath = FilePath(__file__).resolve().parents[3]
    Revision = Subprocess.check_output(
        ["git", "-C", str(RootPath), "rev-parse", "HEAD"], text=True
    ).strip()
    AssetPath = RootPath / "re/solidworks/examples/.SLDPRT/example.SLDPRT"
    with TempFiles.TemporaryDirectory() as TempPath:
        LocalRoot = FilePath(TempPath)
        InputPath = LocalRoot / "Discovery.json"
        Request = {
            "role": "discovery",
            "split_receipt_sha256": "a" * 64,
            "samples": [
                {
                    "role": "discovery",
                    "recipe": "P03",
                    "path": str(AssetPath),
                    "sha256": Hashlib.sha256(AssetPath.read_bytes()).hexdigest(),
                }
            ],
        }
        _ = InputPath.write_text(JsonCodec.dumps(Request), encoding="utf-8")
        ToolPath = RootPath / "re/automation/Acceptance/SketchIdentity/Prepare.py"
        OutputPath = LocalRoot / "Prepared"
        Command = [
            System.executable,
            "-B",
            str(ToolPath),
            "--manifest",
            str(InputPath),
            "--revision",
            Revision,
            "--resource",
            "application:solidworks:catalogue",
            "--output",
            str(OutputPath),
        ]
        Result = Subprocess.run(Command, capture_output=True, text=True, timeout=90)
        assert Result.returncode == 0, Result.stderr
        JobValue = JsonCodec.loads((OutputPath / "Job.json").read_bytes())
        assert JobValue["kind"] == "capture.sketch-identity.solidworks"
        assert JobValue["max_attempts"] == 1
        assert JobValue["tool_version"] == Revision
        assert JobValue["resources"] == ["application:solidworks:catalogue"]
        VerifyConfig(
            LocalRoot, AssetPath, ToolPath, Revision, JobValue["kind"], OutputPath
        )
        VerifyIntake(RootPath, LocalRoot, OutputPath, InputPath, Command)


# configuration must keep the registered worker inside its single native pool
def VerifyConfig(
    LocalRoot: FilePath,
    AssetPath: FilePath,
    ToolPath: FilePath,
    Revision: str,
    JobKind: str,
    OutputPath: FilePath,
) -> None:
    HostPath = LocalRoot / "Host.json"
    _ = HostPath.write_text(
        JsonCodec.dumps(
            {
                "interop_assembly": str(AssetPath),
                "executable": str(AssetPath),
                "verification_mode": "fresh_process",
                "native_environment": {},
            }
        ),
        encoding="utf-8",
    )
    ConfigPath = LocalRoot / "Run"
    Result = Subprocess.run(
        [
            System.executable,
            "-B",
            str(ToolPath.with_name("Configure.py")),
            "--host",
            str(HostPath),
            "--revision",
            Revision,
            "--output",
            str(ConfigPath),
        ],
        capture_output=True,
        text=True,
        timeout=90,
    )
    assert Result.returncode == 0, Result.stderr
    ConfigValue = JsonCodec.loads((ConfigPath / "Supervisor.json").read_bytes())
    Registry = JsonCodec.loads((ConfigPath / "Registry.json").read_bytes())
    assert ConfigValue["pools"]["authoring-solidworks"]["max_sessions"] == 1
    assert Registry["runners"][JobKind]["pool"] == "authoring-solidworks"
    assert JsonCodec.loads(Result.stdout)["native_executed"] is False
    assert (
        JsonCodec.loads((OutputPath / "SourceReceipt.json").read_bytes())[
            "native_executed"
        ]
        is False
    )


# controller admission must reject reused output and heldout inputs
def VerifyIntake(
    RootPath: FilePath,
    LocalRoot: FilePath,
    OutputPath: FilePath,
    InputPath: FilePath,
    Command: list[str],
) -> None:
    Controller = [
        System.executable,
        "-B",
        str(RootPath / "re/automation/Controller.py"),
        "--store",
        str(LocalRoot / "Store"),
    ]
    for Arguments in (
        ["init", "--max-running", "1"],
        ["bind-batch", str(OutputPath / "Bindings.json")],
        ["submit", str(OutputPath / "Job.json")],
    ):
        Result = Subprocess.run(
            [*Controller, *Arguments], capture_output=True, text=True, timeout=30
        )
        assert Result.returncode == 0, Result.stderr
    Result = Subprocess.run(Command, capture_output=True, text=True, timeout=30)
    assert Result.returncode == 1
    assert not (OutputPath / "SketchIdentity.json").exists()
    Request = JsonCodec.loads(InputPath.read_text(encoding="utf-8"))
    Request["samples"][0]["role"] = "holdout"
    Request["samples"][0]["path"] = "unavailable"
    _ = InputPath.write_text(JsonCodec.dumps(Request), encoding="utf-8")
    RefusedCommand = [*Command[:-1], str(LocalRoot / "Refused")]
    Result = Subprocess.run(RefusedCommand, capture_output=True, text=True, timeout=30)
    assert Result.returncode == 1
    assert JsonCodec.loads(Result.stderr) == {"error_class": "ValueError"}
    assert not (LocalRoot / "Refused").exists()
