import json as JsonTools
import os as OsTools
import subprocess as ProcessTools
import sys as SysTools
from pathlib import Path
from tempfile import TemporaryDirectory


# the deploy command must stage a self contained public webhook without exposing account credentials
def CheckDeployCli() -> None:
    RepoRoot = Path(__file__).resolve().parents[3]
    with TemporaryDirectory() as TempName:
        TargetRoot = Path(TempName) / "WebhookDeploy"
        Result = ProcessTools.run(
            [
                SysTools.executable,
                str(RepoRoot / "tools/ReviewCloudflare/BuildProject.py"),
                str(TargetRoot),
            ],
            cwd=RepoRoot,
            env={
                "PATH": OsTools.environ.get("PATH", OsTools.defpath),
                **(
                    {"SYSTEMROOT": OsTools.environ["SYSTEMROOT"]}
                    if "SYSTEMROOT" in OsTools.environ
                    else {}
                ),
            },
            capture_output=True,
            text=True,
            check=True,
            timeout=20,
        )
        assert Result.stdout.strip() == str(TargetRoot.resolve())
        assert {Entry.name for Entry in TargetRoot.iterdir()} == {
            "pyproject.toml",
            "uv.lock",
            "package.json",
            "package-lock.json",
            "Worker",
            "wrangler.jsonc",
        }
        Config = JsonTools.loads((TargetRoot / "wrangler.jsonc").read_text())
        Registry = JsonTools.loads(Config["vars"]["REVIEW_REGISTRY"])
        assert Registry == JsonTools.loads(
            (
                RepoRoot / ".agents/skills/standard-pr-practice/ReviewBot.json"
            ).read_text()
        )
        assert Registry["AccountReview"]["ServiceTier"] == "priority"
        assert Registry["AccountReview"]["DeadlineSeconds"] == 300
        assert "containers" not in Config
        assert "durable_objects" not in Config
        assert Config["main"].startswith("Worker/")
        assert (TargetRoot / Config["main"]).is_file()
        assert all(
            FilePath.suffix == ".py" and not FilePath.is_symlink()
            for FilePath in (TargetRoot / "Worker").rglob("*")
            if FilePath.is_file()
        )
        assert not any(
            FilePath.name in ("auth.json", ".env", ".dev.vars")
            for FilePath in TargetRoot.rglob("*")
        )


# repeated staging must preserve an existing deployment rather than overwrite reviewed files
def CheckFreshRun() -> None:
    RepoRoot = Path(__file__).resolve().parents[3]
    with TemporaryDirectory() as TempName:
        TargetRoot = Path(TempName) / "ExistingDeploy"
        TargetRoot.mkdir()
        MarkerPath = TargetRoot / "Existing.txt"
        WriteCount = MarkerPath.write_text("preserve this deployment")
        assert WriteCount > 0
        Result = ProcessTools.run(
            [
                SysTools.executable,
                str(RepoRoot / "tools/ReviewCloudflare/BuildProject.py"),
                str(TargetRoot),
            ],
            cwd=RepoRoot,
            capture_output=True,
            text=True,
            check=False,
            timeout=20,
        )
        assert Result.returncode != 0
        assert MarkerPath.read_text() == "preserve this deployment"
        assert {Entry.name for Entry in TargetRoot.iterdir()} == {"Existing.txt"}
