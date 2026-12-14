from json import dumps as DumpJson, loads as LoadJson
from os import environ as ProcessEnvironment, pathsep as PathSeparator
from os.path import abspath as AbsolutePath, normcase as NormalizeCase
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import (
    argv as Arguments,
    executable as PythonExe,
    platform as Platform,
    stdin as InputStream,
)
from tempfile import NamedTemporaryFile
from time import monotonic as ClockTime, sleep as SleepFor


# the provider protocol needs a reproducible candidate that cannot cure the gap
def Answer() -> None:
    Prompt = InputStream.read()
    Packet = LoadJson(Prompt.split("\n", 1)[1])
    assert "P03-solidworks-" not in Prompt
    Record("codex")
    if ProcessEnvironment.get("KIT_CAPTURE_PRIORITY_FAIL_NOW"):
        raise SystemExit(4)
    if ProcessEnvironment.get("KIT_CAPTURE_PRIORITY"):
        FixturePath = FilePath(__file__).resolve().parents[1]
        Deadline = ClockTime() + 30
        while not (FixturePath / "NativeSecond.json").exists():
            if ClockTime() >= Deadline:
                Record("native-stalled-on-repair")
                raise SystemExit(4)
            SleepFor(0.02)
        Record("native-repair-overlap")
        raise SystemExit(4)
    if ProcessEnvironment.get("KIT_GAP_REPAIR_WAIT_FOR_PAIR"):
        WaitForPair()
        raise SystemExit(4)
    if ProcessEnvironment.get("KIT_GAP_REPAIR_FAIL_PROVIDER"):
        raise SystemExit(4)
    assert Packet["finding"]["cases"] == 2
    assert Packet["finding"]["failures"]["examples"]
    assert Packet["finding"]["failures"]["total"] > 0
    WriteReply(Packet["sources"])


# provider output is constrained to the fixture owned destination
def WriteReply(Sources: dict[str, str]) -> None:
    assert Arguments[Arguments.index("--model") + 1] == "gpt-6.1-terra"
    assert 'model_reasoning_effort="low"' in Arguments
    PathValue = FilePath.cwd() / "Candidate.json"
    Supplied = Arguments[Arguments.index("--output-last-message") + 1]
    SuppliedPath = AbsolutePath(Supplied)
    if Platform == "darwin" and SuppliedPath.startswith(("/var/", "/tmp/")):
        SuppliedPath = "/private" + SuppliedPath
    assert NormalizeCase(SuppliedPath) in {
        NormalizeCase(AbsolutePath(str(PathValue))),
        NormalizeCase(str(PathValue.resolve())),
    }
    with PathValue.open("x", encoding="utf-8") as Output:
        _ = Output.write(
            DumpJson(
                {ModuleName: Source + "\n" for ModuleName, Source in Sources.items()}
            )
        )


# the process order must survive separate invocations and the resume boundary
def Record(Event: str) -> None:
    FixturePath = FilePath(__file__).resolve().parents[1]
    with (FixturePath / "Calls.log").open("a", encoding="utf-8") as Trace:
        _ = Trace.write(Event + "\n")


# both provider processes must start before either returns an outcome
def WaitForPair() -> None:
    BinPath = FilePath(__file__).resolve().parent
    with NamedTemporaryFile(dir=BinPath, prefix="provider-", delete=False):
        pass
    Deadline = ClockTime() + 15
    while len(list(BinPath.glob("provider-*"))) < 2:
        if ClockTime() >= Deadline:
            Record("provider-serial")
            return
        SleepFor(0.02)
    Record("provider-overlap")


# the fixture exercises the saved file decoder even when an oci runtime is unavailable
def Probe() -> None:
    if Arguments[1:3] == ["image", "inspect"]:
        print(Arguments[-1])
        return
    if Arguments[1] == "rm":
        return
    assert Arguments[1] == "run"
    assert {"--network=none", "--read-only", "--cap-drop=ALL"} <= set(Arguments)
    Mounts = {
        Inside: Outside
        for Index, Value in enumerate(Arguments)
        if Value == "--volume"
        for Outside, Inside, MountMode in (Arguments[Index + 1].rsplit(":", 2),)
        if MountMode == "ro"
    }
    TreePath = FilePath(Mounts["/kit"])
    Entry = Arguments.index("/probe.py")
    ProbeArgs = (
        [Mounts["/probe.py"], "--batch"]
        if Arguments[Entry + 1] == "--batch"
        else [Mounts["/probe.py"], Mounts[Arguments[Entry + 1]]]
    )
    Record("saved-file-probe")
    _ = RunProcess(
        [PythonExe, "-B", *ProbeArgs, *Arguments[Entry + 2 :]],
        cwd=TreePath,
        env={
            **ProcessEnvironment,
            "PYTHONPATH": PathSeparator.join(
                (str(TreePath / "src"), str(TreePath / "Cli"))
            ),
        },
        check=True,
        timeout=120,
    )


if __name__ == "__main__":
    if FilePath(Arguments[0]).name == "codex":
        Answer()
    else:
        Probe()
