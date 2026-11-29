import json as JsonTools
import shutil as CopyTools
from argparse import ArgumentParser
from pathlib import Path


# deployment must contain only reviewed webhook sources and the canonical public registry
def BuildProject() -> None:
    Parser = ArgumentParser()
    _ = Parser.add_argument("output", type=Path)
    Options = Parser.parse_args()
    ProjectRoot = Path(__file__).resolve().parent
    TargetRoot = Options.output.resolve()
    if TargetRoot.exists():
        raise ValueError("Deployment output must be a new directory")
    Registry = JsonTools.loads(
        (
            ProjectRoot.parents[1]
            / ".agents/skills/standard-pr-practice/ReviewBot.json"
        ).read_text()
    )
    Settings = Registry["AccountReview"]
    if Settings["RequestProtocol"] != 3 or not Settings["MentionCommands"]:
        raise ValueError("Deployment requires explicit mention admission")
    TargetRoot.mkdir(mode=0o700, parents=True)
    for FileName in ("pyproject.toml", "uv.lock", "package.json", "package-lock.json"):
        CopyTools.copyfile(ProjectRoot / FileName, TargetRoot / FileName)
    (TargetRoot / "Worker").mkdir()
    for SourcePath in sorted((ProjectRoot / "Worker").glob("*.py")):
        if SourcePath.is_symlink():
            raise ValueError("Worker sources must be regular reviewed files")
        CopyTools.copyfile(SourcePath, TargetRoot / "Worker" / SourcePath.name)
    Config = JsonTools.loads((ProjectRoot / "Wrangler.json").read_text())
    Config["vars"]["REVIEW_REGISTRY"] = JsonTools.dumps(Registry, separators=(",", ":"))
    Config["vars"]["REVIEW_INSTALLATION_ID"] = str(Settings["InstallationId"])
    (TargetRoot / "wrangler.jsonc").write_text(JsonTools.dumps(Config, indent=2) + "\n")
    print(str(TargetRoot))


if __name__ == "__main__":
    BuildProject()
