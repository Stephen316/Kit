import subprocess as ProcessTools

from Planning.BuildProof import BuildProof
from Planning.ViewOutputs import KViewOutputs


# exact derivation proof must replace omissions only for supported outputs on the current trusted base
def PlanCoverage(
    Evidence: dict[str, object],
    Settings: dict[str, object],
    Sources: list[dict[str, object]],
) -> dict[str, object] | None:
    Revision = str(Settings["PolicyRevision"])
    if any(
        len(CommitSha) != 40
        or any(Letter not in "0123456789abcdef" for Letter in CommitSha)
        for CommitSha in (Revision, str(Evidence["head_sha"]))
    ):
        return None
    if Evidence["base_sha"] != Revision or Evidence["merge_base_sha"] != Revision:
        return None
    FileNames = [
        str(Source["path"])
        for Source in Sources
        if Source["path"] in KViewOutputs
        and Source["status"] == "modified"
        and "omitted" in Source
    ]
    if not FileNames:
        return None
    try:
        ProofData = BuildProof(Revision, str(Evidence["head_sha"]), Sources, FileNames)
    except (ValueError, OSError, ProcessTools.SubprocessError):
        return None
    return ProofData
