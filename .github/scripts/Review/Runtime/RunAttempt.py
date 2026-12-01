import subprocess as ProcessTools
import time as TimeTools
from tempfile import TemporaryFile
from os import fdopen as OpenDescriptor, pipe as OpenPipe
from threading import Thread

from Runtime.Diagnostics.ReadEventsMut import ReadEventsMut

from Runtime.CheckFailureMut import CheckFailureMut
from Runtime.MonitorChildMut import MonitorChildMut
from Runtime.ReadSessionMut import ReadSessionMut
from Runtime.ReadTrace import ReadTrace
from Runtime.ReadBudget import ReadBudget
from Runtime.RecordUsage import RecordUsage


# live provider counters must stop expensive work while preserving safe usage and the exact review session
def RunAttempt(
    Current: list[str],
    Prompt: str,
    Timeout: float,
    Session: str | None,
    Counts: dict[str, int],
) -> str:
    BudgetNano = ReadBudget()
    ReadHandle, WriteHandle = OpenPipe()
    with (
        TemporaryFile() as ErrorFile,
        TemporaryFile() as EventsFile,
        TemporaryFile() as UsageFile,
        OpenDescriptor(ReadHandle, "rb") as EventFile,
        OpenDescriptor(WriteHandle, "wb") as OutputFile,
        TemporaryFile(mode="w+t") as PromptFile,
    ):
        PromptFile.write(Prompt)
        PromptFile.seek(0)
        Started = TimeTools.monotonic()
        Outcome = "failed"
        Reader = Thread(
            target=ReadEventsMut,
            args=(EventFile, Counts, EventsFile, UsageFile),
            daemon=True,
        )
        Reader.start()
        try:
            with ProcessTools.Popen(
                Current,
                stdin=PromptFile,
                stdout=OutputFile,
                stderr=ErrorFile,
                text=True,
            ) as ChildProcess:
                Outcome = MonitorChildMut(
                    Current, ChildProcess, Started, Timeout, BudgetNano
                )
                ReturnCode = ChildProcess.returncode
            if ReturnCode:
                ErrorFile.seek(0)
                ErrorText = ErrorFile.read().lower()
                if any(
                    Marker in ErrorText
                    for Marker in (
                        b"session budget",
                        b"budget exceeded",
                        b"token budget exhausted",
                        b"rollout budget exhausted",
                    )
                ):
                    Outcome = "budget_exhausted"
        finally:
            OutputFile.close()
            Reader.join()
            RecordUsage(
                UsageFile, TimeTools.monotonic() - Started, Outcome, ReadTrace()
            )
        if Outcome == "budget_exhausted":
            raise RuntimeError("Review paused at its API-equivalent spending limit")
        if Outcome == "timeout":
            raise TimeoutError("Model exceeded its execution safety limit")
        if ReturnCode:
            CheckFailureMut(ErrorFile, ReturnCode)
        return ReadSessionMut(EventsFile, Session)
