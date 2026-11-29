from collections.abc import Mapping
from http import HTTPMethod

from js import ReadableStream

class Request:
    def __init__(self, input: object) -> None: ...
    url: str
    method: HTTPMethod
    headers: Mapping[str, str]
    body: ReadableStream | None

class Response:
    def __init__(
        self,
        body: str | None = ...,
        status: int = ...,
        headers: Mapping[str, str] | None = ...,
    ) -> None: ...
    status: int
    async def text(self) -> str: ...
    async def json(self) -> object: ...

class WorkerEntrypoint:
    env: object
    ctx: object

async def fetch(
    resource: str,
    *,
    method: str = ...,
    headers: Mapping[str, str] | None = ...,
    body: str | None = ...,
    redirect: str = ...,
) -> Response: ...
