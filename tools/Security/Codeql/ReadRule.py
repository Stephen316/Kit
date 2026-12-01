from typing import cast


# codeql extension components must resolve exact rule metadata without trusting a result label alone
def ReadRule(
    Result: dict[str, object], ToolInfo: dict[str, object]
) -> dict[str, object]:
    Reference = cast(dict[str, object], Result.get("rule", {}))
    Component = cast(dict[str, object], Reference.get("toolComponent", {}))
    IndexValue = Component.get("index")
    if Component:
        Extensions = cast(list[dict[str, object]], ToolInfo.get("extensions", []))
        if type(IndexValue) is not int or not 0 <= IndexValue < len(Extensions):
            return {}
        Selected = Extensions[IndexValue]
    else:
        Selected = cast(dict[str, object], ToolInfo.get("driver", {}))
    Matches = [
        EntryInfo
        for EntryInfo in cast(list[dict[str, object]], Selected.get("rules", []))
        if EntryInfo.get("id") == Result.get("ruleId")
    ]
    return Matches[0] if len(Matches) == 1 else {}
