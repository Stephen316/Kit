import re as RegexTools
import subprocess as ProcessTools


# immutable git differences avoid forge pagination limits silently excluding necessary changed source paths
def ReadChanges(Evidence: dict[str, object]) -> list[dict[str, object]]:
    Revisions = [str(Evidence[Field]) for Field in ("merge_base_sha", "head_sha")]
    if any(
        not RegexTools.fullmatch(r"[a-f0-9]{40}", Revision) for Revision in Revisions
    ):
        raise ValueError("Invalid changed source revisions")
    Result = ProcessTools.run(
        [
            "git",
            "--no-pager",
            "diff",
            "--no-ext-diff",
            "--no-textconv",
            "--name-status",
            "-z",
            "--find-renames=50%",
            *Revisions,
            "--",
        ],
        capture_output=True,
        check=True,
        timeout=60,
    )
    Fields = Result.stdout.decode("utf-8").split("\0")
    if Fields.pop() != "":
        raise ValueError("Changed source inventory is incomplete")
    Records: list[dict[str, object]] = []
    Offset = 0
    while Offset < len(Fields):
        Status = Fields[Offset]
        FileName = Fields[Offset + 1]
        Offset += 2
        if Status in ("A", "D", "M", "T"):
            Records.append(
                {
                    "filename": FileName,
                    "status": {"A": "added", "D": "removed"}.get(Status, "modified"),
                }
            )
        elif RegexTools.fullmatch(r"[RC][0-9]{1,3}", Status):
            Records.append(
                {
                    "filename": Fields[Offset],
                    "previous_filename": FileName,
                    "status": "renamed" if Status[0] == "R" else "added",
                }
            )
            Offset += 1
        else:
            raise ValueError("Unsupported changed source status")
    return Records
