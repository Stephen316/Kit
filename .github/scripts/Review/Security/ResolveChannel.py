from pathlib import Path

from Security.ResolveSafe import ResolveSafe


# runner channels may reach only the hosted command directory or local process fixtures
def ResolveChannel(PathValue: str) -> Path:
    RootPath = Path.cwd().resolve(strict=True)
    RunnerRoot = Path("/home/runner/work/_temp").resolve()
    ResultPath = ResolveSafe(PathValue, (RootPath, RunnerRoot))
    if ResultPath.exists() and not ResultPath.is_file():
        raise ValueError("Review channel must name a regular file")
    return ResultPath
