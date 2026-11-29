from typing import cast

from ObjectMap import ObjectMap
from Publication.ReadAnchors import ReadAnchors
from Publication.SafeText import SafeText


# native diff threads expose source context and github conversation resolution for actionable findings
def BuildComments(
    Report: dict[str, object], ChangedFiles: list[dict[str, object]]
) -> list[dict[str, object]]:
    Sources = {str(Entry["filename"]): Entry for Entry in ChangedFiles}
    Comments: list[dict[str, object]] = []
    for Entry in cast(list[object], Report["findings"]):
        Finding = ObjectMap(Entry)
        Source = Sources.get(str(Finding["path"]))
        if Source is None or not isinstance(Source.get("patch"), str):
            continue
        SideName = "LEFT" if Source["status"] == "removed" else "RIGHT"
        if Finding["line"] not in ReadAnchors(str(Source["patch"]))[SideName]:
            continue
        Label = "advisory" if Finding["priority"] == "P3" else "blocking"
        Comments.append(
            {
                "path": Finding["path"],
                "line": Finding["line"],
                "side": SideName,
                "body": f"**{Finding['priority']} · {Label} — {SafeText(Finding['title']).replace(chr(10), ' ')}**\n\n{SafeText(Finding['body'])}",
            }
        )
    return Comments
