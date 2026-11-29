import json as JsonTools
import sys as SysTools

from ReviewSources import ReviewSources
from Budget.FitContextMut import FitContextMut
from Input.MakeContext import MakeContext
from Input.ReadSource import ReadSource
from Input.ReadRelations import ReadRelations
from Security.ResolveInput import ResolveInput


# bounded source coverage must remain explicit so incomplete input can never receive automatic approval
def BuildContext(
    Evidence: dict[str, object],
    PullData: dict[str, object],
    FileList: list[dict[str, object]],
    Settings: dict[str, object],
    RequestId: int | None = None,
) -> str:
    Context = MakeContext(Evidence, PullData, Settings, RequestId)
    Context["related_context"] = ReadRelations([], Evidence, 0)
    Context["policy"] = {
        FileName: ReadSource(str(Settings["PolicyRevision"]), FileName)
        for FileName in (
            "AGENTS.md",
            "Roadmap.md",
            ".agents/skills/standard-pr-practice/SKILL.md",
            "Documentation/Planning/Generated/Tasks.md",
            "Documentation/Planning/Generated/Deliveries.md",
            "Documentation/Reference/Operations/CadSuccessCriteria.md",
        )
    }
    Sources = ReviewSources(FileList, Evidence)
    return FitContextMut(Context, Evidence, Settings, Sources)


if __name__ == "__main__":
    print(BuildContext(**JsonTools.loads(ResolveInput(SysTools.argv[1]).read_text())))
