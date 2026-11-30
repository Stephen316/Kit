import json as JsonTools
from io import BytesIO
from typing import BinaryIO

from Runtime.ReadUsageMut import ReadUsageMut


# spending receipts retain only validated provider counters while raw event payloads are discarded
def KeepUsageMut(Payload: bytes, Usage: BinaryIO) -> None:
    try:
        UsageRows = ReadUsageMut(BytesIO(Payload + b"\n"))
    except (ValueError, KeyError, TypeError, RecursionError):
        return
    for UsageRow in UsageRows:
        _ = Usage.write(
            JsonTools.dumps({"type": "turn.completed", "usage": UsageRow}).encode()
            + b"\n"
        )
