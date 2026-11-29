from pathlib import Path

from Security.ResolveSafe import ResolveSafe


# offline tools must not read arbitrary host files selected by command arguments
def ResolveInput(PathValue: str) -> Path:
    RootPath = Path.cwd().resolve(strict=True)
    ResultPath = ResolveSafe(PathValue, (RootPath,), True)
    if not ResultPath.is_file():
        raise ValueError("Review input must be a file inside the working directory")
    return ResultPath
