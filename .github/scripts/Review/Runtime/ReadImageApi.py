import os as OsTools
import subprocess as ProcessTools

from Runtime.ReadDeadline import ReadDeadline


# image discovery must fit the review budget without exposing authenticated request headers
def ReadImageApi(Route: str, Context: dict[str, object]) -> bytes:
    Result = ProcessTools.run(
        ["gh", "api", Route, "--hostname", "github.com"],
        capture_output=True,
        check=True,
        timeout=min(10, ReadDeadline(Context, 40)),
        env={**OsTools.environ, "GH_HOST": "github.com"},
    )
    if len(Result.stdout) > 8_000_000:
        raise ValueError("Image metadata exceeded response bounds")
    return Result.stdout
