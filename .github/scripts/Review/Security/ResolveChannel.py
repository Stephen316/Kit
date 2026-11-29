from pathlib import Path


# runner channels may reach only the hosted command directory or local process fixtures
def ResolveChannel(PathValue: str) -> Path:
    RootPath = Path.cwd().resolve(strict=True)
    RunnerRoot = Path("/home/runner/work/_temp").resolve()
    ResultPath = Path(PathValue).resolve()
    if not ResultPath.is_relative_to(RootPath) and not ResultPath.is_relative_to(
        RunnerRoot
    ):
        raise ValueError("Review channel escapes the runner workspace")
    if ResultPath.exists() and not ResultPath.is_file():
        raise ValueError("Review channel must name a regular file")
    return ResultPath
