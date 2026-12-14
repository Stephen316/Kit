# retained cleanup receipts must guard a real process boundary before a native retry changes execution mode
from json import loads as DecodeJson

# each probe keeps its custody records in the test's private directory
from pathlib import Path as FilePath

# a fresh interpreter isolates the Windows ownership API and fallback journal
from subprocess import run as RunProcess

# the probe must use the active locked interpreter
from sys import executable as KPythonPath

# the ownership proof uses Windows process creation identity
from sys import platform as KHostPlatform

# other systems retain collection without importing the Windows API
from pytest import mark as CaseMark

# process probes must execute the candidate checkout's own implementation
from tests.Research.SupervisorClient import KRepoRoot


# the probe starts and terminates its own child and refuses recovery while that exact child remains alive
@CaseMark.skipif(KHostPlatform != "win32", reason="Windows routine process integration")
def CheckRoutine(TmpPath: FilePath) -> None:
    ProbePath = (
        KRepoRoot / "re/automation/InferenceGrid/Authoring/RoutineFallbackSmoke.py"
    )
    Process = RunProcess(
        [KPythonPath, "-B", str(ProbePath), str(TmpPath)],
        cwd=KRepoRoot,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert Process.returncode == 0, Process.stdout + Process.stderr
    assert DecodeJson(Process.stdout) == {
        "alive_refused": True,
        "peer_refused": True,
        "identity_refused": True,
        "repeated_owner_refused": True,
        "fresh_process_fallback": True,
        "forced_cleanup_stays_recorded": True,
        "unrelated_exit_status_refused": True,
    }
