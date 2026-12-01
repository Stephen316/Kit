import json as JsonTools
from pathlib import Path

from tools.Security.Codeql.Classify import Classify
from tools.Security.Codeql.ReadOwnership import ReadOwnership
from tools.Security.Codeql.ReadRule import ReadRule


# native sarif remains untouched while a separate receipt records every blocking and advisory result
def MainRun() -> int:
    RootPath = Path.cwd()
    Owners = ReadOwnership(RootPath)
    Paths = sorted((RootPath / "CodeqlResults").rglob("*.sarif"))
    if not Paths:
        raise ValueError("CodeQL produced no SARIF output")
    Records: list[dict[str, object]] = []
    for FilePath in Paths:
        for RunInfo in JsonTools.loads(FilePath.read_text()).get("runs", []):
            for Result in RunInfo.get("results", []):
                if any(
                    EntryInfo.get("kind") == "inSource"
                    for EntryInfo in Result.get("suppressions", [])
                ):
                    continue
                Package = Classify(
                    Result, ReadRule(Result, RunInfo.get("tool", {})), Owners
                )
                Records.append(
                    {
                        "classification": "advisory" if Package else "blocking",
                        "dependency": Package,
                        "result": Result,
                    }
                )
    Output = RootPath / "CodeqlClassification.json"
    _ = Output.write_text(JsonTools.dumps(Records, indent=2) + "\n")
    Counts = {
        FileName: sum(EntryInfo["classification"] == FileName for EntryInfo in Records)
        for FileName in ("blocking", "advisory")
    }
    print(JsonTools.dumps(Counts))
    _ = (RootPath / "CodeqlSummary.md").write_text(
        "CodeQL classification: "
        + JsonTools.dumps(Counts)
        + ". Full findings and locked dependency identities are retained in CodeqlClassification.json and original SARIF artifacts.\n"
    )
    return 1 if Counts["blocking"] else 0


if __name__ == "__main__":
    raise SystemExit(MainRun())
