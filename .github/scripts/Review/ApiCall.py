import json as JsonTools
import os as OsTools
import subprocess as ProcessTools
from typing import cast

from Security.CheckRoute import CheckRoute


# callers need bounded authenticated requests without placing tokens in command arguments
def ApiCall(
    Route: str,
    Payload: dict[str, object] | None = None,
    MethodName: str | None = None,
) -> object:
    Arguments = ["gh", "api", CheckRoute(Route), "--hostname", "github.com"]
    if MethodName is not None:
        CheckedMethod = next(
            (
                Value
                for Value in ("GET", "POST", "PUT", "DELETE")
                if Value == MethodName
            ),
            None,
        )
        if CheckedMethod is None:
            raise ValueError("Unexpected API method")
        Arguments.extend(["--method", CheckedMethod])
    if Payload is not None:
        if MethodName is None:
            Arguments.extend(["--method", "POST"])
        Arguments.extend(["--input", "-"])
    Result = ProcessTools.run(
        Arguments,
        input=None if Payload is None else JsonTools.dumps(Payload),
        text=True,
        capture_output=True,
        check=True,
        timeout=60,
        env={**OsTools.environ, "GH_HOST": "github.com"},
    )
    if len(Result.stdout) > 8_000_000:
        raise ValueError("API response exceeded review limit")
    return (
        cast(object, JsonTools.loads(Result.stdout)) if Result.stdout.strip() else None
    )
