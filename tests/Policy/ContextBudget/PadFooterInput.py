import json as JsonTools

from typing import cast as CastValue


# an observed production output sets the boundary without reproducing the collector budgeting algorithm
def PadFooterInput(InputData: dict[str, object], Content: str) -> None:
    Context = JsonTools.loads(Content)
    assert Context["input_complete"] is True
    assert not any("omitted" in Source for Source in Context["files"])
    Padding = 900010 - len(Content.rstrip("\r\n").encode())
    assert Padding > 0
    PullData = CastValue(dict[str, object], InputData["PullData"])
    PullData["body"] = (
        str(PullData["body"]) + "é" * (Padding // 6) + "p" * (Padding % 6)
    )
    assert len(str(PullData["body"])) <= 65536
