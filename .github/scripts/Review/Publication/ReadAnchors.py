import re as RegexTools


# only complete diff hunks establish native comment locations on the correct source side
def ReadAnchors(PatchText: str) -> dict[str, set[int]]:
    Anchors: dict[str, set[int]] = {"LEFT": set(), "RIGHT": set()}
    Chunks = RegexTools.split(
        r"(?m)^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@[^\n]*\n", PatchText
    )
    for Index in range(1, len(Chunks), 5):
        LeftLine = int(Chunks[Index])
        RightLine = int(Chunks[Index + 2])
        LeftEnd = LeftLine + int(Chunks[Index + 1] or "1")
        RightEnd = RightLine + int(Chunks[Index + 3] or "1")
        HunkLines: dict[str, set[int]] = {"LEFT": set(), "RIGHT": set()}
        for SourceLine in Chunks[Index + 4].splitlines():
            if SourceLine.startswith((" ", "-")):
                HunkLines["LEFT"].add(LeftLine)
                LeftLine += 1
            if SourceLine.startswith((" ", "+")):
                HunkLines["RIGHT"].add(RightLine)
                RightLine += 1
        if LeftLine == LeftEnd and RightLine == RightEnd:
            Anchors["LEFT"].update(HunkLines["LEFT"])
            Anchors["RIGHT"].update(HunkLines["RIGHT"])
    return Anchors
