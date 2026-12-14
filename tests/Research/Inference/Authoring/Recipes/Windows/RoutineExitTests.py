from json import loads as DecodeJson

from pathlib import Path as FilePath

from subprocess import run as RunProcess

from sys import executable as KPythonPath

from sys import platform as KHostPlatform

from pytest import mark as CaseMark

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
