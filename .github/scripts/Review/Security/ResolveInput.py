from pathlib import Path


# offline tools must not read arbitrary host files selected by command arguments
def ResolveInput(PathValue: str) -> Path:
    RootPath = Path.cwd().resolve(strict=True)
    ResultPath = Path(PathValue).resolve(strict=True)
    if not ResultPath.is_relative_to(RootPath) or not ResultPath.is_file():
        raise ValueError("Review input must be a file inside the working directory")
    return ResultPath
