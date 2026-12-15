import json as JsonCodec
from pathlib import Path as FilePath
from subprocess import run as RunChild
from sys import executable as PythonExe


# the research command must refuse unbound input before any provider can execute
def CheckOwnerScope(TmpPath: FilePath) -> None:
    RootPath = FilePath(__file__).resolve().parents[2]
    HostPath = RootPath / "re" / "automation" / "OwnerTrace" / "Host.py"
    ConfigPath = TmpPath / "Missing.json"
    Result = RunChild(
        [
            PythonExe,
            str(HostPath),
            "--config",
            str(ConfigPath),
            "--config-sha256",
            "0" * 64,
        ],
        input=b'{"op":"loader_follow","handle":"0x1234","relation":"shell"}',
        capture_output=True,
        timeout=30,
        check=False,
    )
    assert Result.returncode == 2
    assert JsonCodec.loads(Result.stdout) == {
        "status": "refused",
        "reason": "local_scope_identity_or_budget_check_failed",
    }
    assert Result.stderr == b""
    assert list(TmpPath.iterdir()) == []
