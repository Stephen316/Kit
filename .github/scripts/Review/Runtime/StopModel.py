import subprocess as ProcessTools


# a spending or time stop must terminate the model container as well as its local client
def StopModel(Current: list[str], ChildProcess: ProcessTools.Popen[str]) -> None:
    try:
        ProcessTools.run(
            ["docker", "stop", "--time=1", Current[Current.index("--name") + 1]],
            timeout=10,
            check=False,
            stdout=ProcessTools.DEVNULL,
            stderr=ProcessTools.DEVNULL,
        )
    finally:
        if ChildProcess.poll() is None:
            ChildProcess.kill()
        ChildProcess.wait(timeout=10)
