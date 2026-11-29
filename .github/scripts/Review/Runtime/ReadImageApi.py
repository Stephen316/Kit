import os as OsTools
import subprocess as ProcessTools

from time import time


# image discovery has a short independent budget without exposing authenticated request headers
def ReadImageApi(Route: str, Context: dict[str, object]) -> bytes:
    Remaining = float(str(Context["image_deadline"])) - time()
    if Remaining <= 0:
        raise TimeoutError("Runtime image discovery exceeded its lookup budget")
    Result = ProcessTools.run(
        ["gh", "api", Route, "--hostname", "github.com"],
        capture_output=True,
        check=True,
        timeout=min(10, Remaining),
        env={**OsTools.environ, "GH_HOST": "github.com"},
    )
    if len(Result.stdout) > 8_000_000:
        raise ValueError("Image metadata exceeded response bounds")
    return Result.stdout
