import subprocess as ProcessTools
from tempfile import TemporaryFile

from Runtime.CheckFailureMut import CheckFailureMut
from Runtime.ReadSessionMut import ReadSessionMut


# one client invocation must preserve its exact session identity and isolate diagnostic streams
def RunAttempt(
    Current: list[str], Prompt: str, Timeout: float, Session: str | None
) -> str:
    with TemporaryFile() as ErrorFile, TemporaryFile() as EventsFile:
        try:
            Result = ProcessTools.run(
                Current,
                input=Prompt,
                text=True,
                check=False,
                timeout=Timeout,
                stdout=EventsFile,
                stderr=ErrorFile,
            )
        except ProcessTools.TimeoutExpired:
            ProcessTools.run(
                [
                    "docker",
                    "stop",
                    "--time=10",
                    Current[Current.index("--name") + 1],
                ],
                timeout=20,
                check=False,
                stdout=ProcessTools.DEVNULL,
                stderr=ProcessTools.DEVNULL,
            )
            raise TimeoutError(
                "Model exceeded its twenty minute execution safety limit"
            ) from None
        if Result.returncode:
            CheckFailureMut(ErrorFile, Result.returncode)
        return ReadSessionMut(EventsFile, Session)
