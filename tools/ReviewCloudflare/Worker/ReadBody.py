from json import loads
from typing import cast

from workers import Request


# public webhook callers must not exhaust memory before admission checks
async def ReadBody(RequestData: Request, Limit: int) -> tuple[bytes, object]:
    if RequestData.body is None:
        raise ValueError("Request body is required")
    Reader = RequestData.body.getReader()
    Parts: list[bytes] = []
    ByteCount = 0
    try:
        while True:
            Chunk = await Reader.read()
            if Chunk.done:
                break
            Value = Chunk.value.to_bytes()
            ByteCount += len(Value)
            if ByteCount > Limit:
                await Reader.cancel()
                raise ValueError("Request body exceeded limit")
            Parts.append(Value)
    finally:
        Reader.releaseLock()
    SourceBytes = b"".join(Parts)
    return SourceBytes, cast(object, loads(SourceBytes))
