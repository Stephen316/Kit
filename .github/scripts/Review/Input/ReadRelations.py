import json as JsonTools
import re as RegexTools
import subprocess as ProcessTools
from pathlib import PurePosixPath

from Input.ReadSource import ReadSource
from Input.FindReferences import FindReferences


# surrounding callers reveal compatibility defects that changed source alone can conceal
def ReadRelations(
    Sources: list[dict[str, object]], Evidence: dict[str, object], Budget: int
) -> dict[str, object]:
    ChangedPaths = {str(Source["path"]) for Source in Sources}
    Names = sorted(
        {
            PurePosixPath(FileName).stem
            for FileName in ChangedPaths
            if PurePosixPath(FileName).suffix in (".py", ".ts", ".tsx", ".js", ".cjs")
            and RegexTools.fullmatch(
                r"[A-Za-z][A-Za-z0-9_]{3,64}", PurePosixPath(FileName).stem
            )
        }
    )[:8]
    Result: dict[str, object] = {
        "strategy": "Bounded tracked caller references at the proposed head",
        "exhaustive": False,
        "sources": [],
    }
    if not Names or Budget < 1024:
        return Result
    try:
        Related: list[dict[str, str]] = []
        for FileName in FindReferences(Names, str(Evidence["head_sha"])):
            if not FileName or FileName in ChangedPaths:
                continue
            try:
                Content = ReadSource(str(Evidence["head_sha"]), FileName)
            except (ValueError, UnicodeError, ProcessTools.CalledProcessError):
                continue
            Entry = {"path": FileName, "source": Content}
            if len(Content.encode()) > 40000:
                continue
            if len(JsonTools.dumps([*Related, Entry]).encode()) > Budget:
                break
            Related.append(Entry)
            if len(Related) == 6:
                break
        Result["sources"] = Related
    except (ProcessTools.TimeoutExpired, UnicodeError):
        return Result
    return Result
