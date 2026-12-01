import subprocess as ProcessTools
import time as TimeTools

from Runtime.PriceUsage import PriceUsage
from Runtime.ReadTrace import ReadTrace
from Runtime.StopModel import StopModel


# live token counters and the shared deadline must stop the container before another expensive turn
def MonitorChildMut(
    Current: list[str],
    ChildProcess: ProcessTools.Popen[str],
    Started: float,
    Timeout: float,
    BudgetNano: int,
) -> str:
    try:
        while ChildProcess.poll() is None:
            Usage = ReadTrace()
            if (
                Usage is not None
                and PriceUsage(
                    Usage["input_tokens"],
                    Usage["cached_input_tokens"],
                    Usage["output_tokens"],
                )
                >= BudgetNano
            ):
                StopModel(Current, ChildProcess)
                return "budget_exhausted"
            if TimeTools.monotonic() - Started >= Timeout:
                StopModel(Current, ChildProcess)
                return "timeout"
            try:
                ChildProcess.wait(timeout=0.1)
            except ProcessTools.TimeoutExpired:
                continue
    except BaseException:
        if ChildProcess.poll() is None:
            StopModel(Current, ChildProcess)
        raise
    return "success" if ChildProcess.returncode == 0 else "failed"
