import json as JsonTools
from typing import BinaryIO

from ObjectMap import ObjectMap


# only provider reported numeric counters may leave the private event stream
def ReadUsageMut(EventsFile: BinaryIO) -> list[dict[str, int]]:
    EventsFile.seek(0)
    UsageRows: list[dict[str, int]] = []
    for EventLine in EventsFile:
        if not EventLine.endswith(b"\n"):
            break
        Event = ObjectMap(JsonTools.loads(EventLine))
        if Event.get("type") != "turn.completed":
            continue
        UsageData = ObjectMap(Event["usage"])
        UsageRow: dict[str, int] = {}
        for FieldName in (
            "input_tokens",
            "cached_input_tokens",
            "output_tokens",
            "reasoning_output_tokens",
        ):
            if FieldName == "reasoning_output_tokens" and FieldName not in UsageData:
                continue
            TokenCount = UsageData[FieldName]
            if type(TokenCount) is not int or TokenCount < 0:
                raise ValueError("Invalid provider usage counter")
            UsageRow[FieldName] = TokenCount
        if UsageRow["cached_input_tokens"] > UsageRow["input_tokens"]:
            raise ValueError("Invalid cached input counter")
        UsageRows.append(UsageRow)
    return UsageRows
