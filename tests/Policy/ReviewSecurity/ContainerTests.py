import json as JsonTools
import os as OsTools
import subprocess as ProcessTools
import sys as SysTools
from pathlib import Path
from typing import cast

import pytest as Pytest

# production arguments must be generated without running a model or loading account credentials
KArguments = "import json,sys; from Runtime.ModelArguments import ModelArguments; print(json.dumps(ModelArguments(json.loads(sys.argv[1]))))"


# the real container must prove writable mounts readonly system paths client startup and verified service tls
KProbe = """set -eu
test "$CODEX_CA_CERTIFICATE" = "$SSL_CERT_FILE"
test -s "$SSL_CERT_FILE"
touch "$HOME/Home" "$TMPDIR/Temp" /auth/Written
if touch /etc/KitProbe 2>/dev/null; then exit 3; fi
node -e 'const fs=require("node:fs");const req=require("node:https").get("https://chatgpt.com/",{ca:fs.readFileSync(process.env.SSL_CERT_FILE),rejectUnauthorized:true},res=>{res.resume();res.on("end",()=>process.exit(0))});req.on("error",()=>process.exit(1));req.setTimeout(30000,()=>req.destroy());'
codex --version > /output/Version.txt
"""


# image changes must preserve startup and tls under the exact production isolation arguments
@Pytest.mark.skipif(
    SysTools.platform != "linux",
    reason="the production account container requires native linux docker",
)
def CheckContainer(TmpPath: Path) -> None:
    RootPath = Path(__file__).resolve().parents[3]
    ReviewPath = RootPath / ".github/scripts/Review"
    Settings = cast(
        dict[str, object],
        JsonTools.loads(
            (
                RootPath / ".agents/skills/standard-pr-practice/ReviewBot.json"
            ).read_text()
        )["AccountReview"],
    )
    Runtime = {
        "model": Settings["Model"],
        "reasoning_effort": Settings["ReasoningEffort"],
        "service_tier": Settings["ServiceTier"],
        "bundle_sha256": "0" * 64,
    }
    for NameValue in (
        "ReviewAuth",
        "ReviewOutput",
        "ReviewCoverage",
        "ReviewInput/Bundle",
        ".github/scripts/Review",
    ):
        (TmpPath / NameValue).mkdir(parents=True)
    _ = (TmpPath / ".github/scripts/Review/ReviewSchema.json").write_bytes(
        (ReviewPath / "ReviewSchema.json").read_bytes()
    )
    _ = ProcessTools.run(
        ["docker", "build", "--tag", "kit-review-runtime", str(ReviewPath)],
        check=True,
        timeout=1200,
    )
    Config = JsonTools.loads(
        ProcessTools.run(
            [
                "docker",
                "image",
                "inspect",
                "--format",
                "{{json .Config}}",
                "kit-review-runtime",
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        ).stdout
    )
    assert Config["User"] == "node"
    assert "codex" in Config["Healthcheck"]["Test"]
    Arguments = cast(
        list[str],
        JsonTools.loads(
            ProcessTools.run(
                [SysTools.executable, "-c", KArguments, JsonTools.dumps(Runtime)],
                cwd=TmpPath,
                env={
                    **OsTools.environ,
                    "PYTHONPATH": str(ReviewPath),
                    "GITHUB_RUN_ID": "1",
                    "GITHUB_RUN_ATTEMPT": "1",
                },
                check=True,
                capture_output=True,
                text=True,
                timeout=30,
            ).stdout
        ),
    )
    Result = ProcessTools.run(
        [
            *Arguments[: Arguments.index("kit-review-runtime")],
            "kit-review-runtime",
            "sh",
            "-c",
            KProbe,
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=90,
    )
    assert Result.returncode == 0, Result.stderr
    assert (TmpPath / "ReviewAuth/Written").is_file()
    assert "codex-cli" in (TmpPath / "ReviewOutput/Version.txt").read_text()

    BundleProbe = ProcessTools.run(
        [
            "node",
            str(RootPath / "tests/Policy/ReviewBundle/RunContainer.cjs"),
            str(ReviewPath / "Bundle"),
        ],
        env={
            **OsTools.environ,
            "PATH": str(Path(SysTools.executable).parent)
            + OsTools.pathsep
            + OsTools.environ.get("PATH", ""),
        },
        capture_output=True,
        text=True,
        check=False,
        timeout=180,
    )
    assert BundleProbe.returncode == 0, BundleProbe.stdout + BundleProbe.stderr
