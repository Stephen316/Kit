import json as JsonTools
import os as OsTools
import subprocess as ProcessTools
import sys as SysTools
from collections.abc import Callable
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from typing import cast

import pytest as Pytest

# the smoke must exercise the production review image directory rather than a test copy
KReviewPath = Path(__file__).resolve().parents[3] / ".github/scripts/Review"

# the probe proves that the exported bundle alone verifies the account service certificate chain
KProbePath = Path(__file__).resolve().parent / "CheckTrust.cjs"

# commands run inside the real isolation boundary so each runtime assumption fails at its own step
KScript = """set -eu
id -u > /output/User
touch "$HOME/Home" "$TMPDIR/Temp"
if touch /tmp/Probe 2>/dev/null; then exit 3; fi
test "$CODEX_CA_CERTIFICATE" = "$SSL_CERT_FILE"
test "$(grep -c 'BEGIN CERTIFICATE' "$SSL_CERT_FILE")" -gt 100
node /probe/CheckTrust.cjs
codex --version > /output/Version.txt
touch /auth/Written
"""


# the container smoke must call the same argument builder as the production runner
def LoadArguments() -> tuple[Callable[[Path, Path, Path, str], list[str]], str]:
    ModuleSpec = spec_from_file_location(
        "DockerFlags", KReviewPath / "Runtime/DockerFlags.py"
    )
    assert ModuleSpec is not None and ModuleSpec.loader is not None
    Module = module_from_spec(ModuleSpec)
    ModuleSpec.loader.exec_module(Module)
    return (
        cast(
            Callable[[Path, Path, Path, str], list[str]],
            getattr(Module, "DockerFlags"),
        ),
        cast(str, getattr(Module, "KImageName")),
    )


# scanner repairs must keep the built image usable under the exact readonly unprivileged runner flags
@Pytest.mark.skipif(
    SysTools.platform != "linux",
    reason="the production account container requires native linux docker",
)
def CheckContainer(TmpPath: Path) -> None:
    DockerFlags, ImageName = LoadArguments()
    _ = ProcessTools.run(
        ["docker", "build", "--tag", ImageName, str(KReviewPath)],
        check=True,
        timeout=1200,
    )
    ConfigText = ProcessTools.run(
        ["docker", "image", "inspect", "--format", "{{json .Config}}", ImageName],
        check=True,
        capture_output=True,
        text=True,
        timeout=60,
    ).stdout
    Config = cast(dict[str, object], JsonTools.loads(ConfigText))
    assert Config["User"] == "node"
    assert "codex" in cast(
        list[str], cast(dict[str, object], Config["Healthcheck"])["Test"]
    )
    AuthPath = TmpPath / "Auth"
    OutputPath = TmpPath / "Output"
    AuthPath.mkdir()
    OutputPath.mkdir()
    Result = ProcessTools.run(
        [
            *DockerFlags(
                AuthPath,
                OutputPath,
                KReviewPath / "ReviewSchema.json",
                f"{OsTools.getuid()}:{OsTools.getgid()}",
            ),
            "--mount",
            f"type=bind,src={KProbePath},dst=/probe/CheckTrust.cjs,readonly",
            ImageName,
            "sh",
            "-c",
            KScript,
        ],
        input="",
        check=False,
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert Result.returncode == 0, Result.stderr
    assert (OutputPath / "User").read_text().strip() == str(OsTools.getuid())
    assert "0.171.0" in (OutputPath / "Version.txt").read_text()
    assert (AuthPath / "Written").is_file()
