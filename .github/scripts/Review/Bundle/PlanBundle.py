import json as JsonTools
import subprocess as ProcessTools

from ObjectMap import ObjectMap
from Planning.PlanCoverage import PlanCoverage
from Planning.ReadBlob import ReadBlob
from Planning.ViewOutputs import KViewOutputs


# immutable full inputs allow trusted reconstruction without substituting hashes for semantic review
def PlanBundle(
    Evidence: dict[str, object],
    Settings: dict[str, object],
    FileList: list[dict[str, object]],
) -> dict[str, object] | None:
    if not any(Entry["filename"] in KViewOutputs for Entry in FileList):
        return None
    SourceNames = ObjectMap(
        ObjectMap(
            JsonTools.loads(
                ReadBlob(
                    str(Settings["PolicyRevision"]),
                    "Documentation/Planning/Generated/Manifest.json",
                )
            )
        )["SourceHashes"]
    )
    Sources = []
    for Entry in FileList:
        FileName = str(Entry["filename"])
        Source: dict[str, object] = {"path": FileName, "status": Entry["status"]}
        if FileName in KViewOutputs:
            Source["omitted"] = (
                "Full generated source available through bundle pending trusted reconstruction"
            )
        elif FileName in SourceNames and Entry["status"] != "removed":
            try:
                Source["after"] = ReadBlob(str(Evidence["head_sha"]), FileName).decode(
                    "utf-8"
                )
            except (ValueError, UnicodeError, OSError, ProcessTools.SubprocessError):
                Source["omitted"] = (
                    "Planning verification unavailable while full immutable source remains accessible through the bundle"
                )
        Sources.append(Source)
    return PlanCoverage(Evidence, Settings, Sources)
