# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Copyright (c) 2026 Parashell, Odin Glynn-Martin

from json import loads as LoadJson
from hashlib import sha256 as HashBytes
from os import environ as KEnvironment
from pathlib import Path as FilePath
from subprocess import Popen as OpenProcess, TimeoutExpired, run as RunProcess
from sys import executable as KPythonPath
from time import monotonic as ClockNow, sleep as WaitFor

from pytest import mark as TestMark


# real catalogue startup must need neither a user preset nor explicit root and output flags
@TestMark.parametrize("FormatName", ("fusion",))
def CheckLocalRun(TmpPath: FilePath, FormatName: str) -> None:
    Environment = {**KEnvironment, "HOME": str(TmpPath), "USERPROFILE": str(TmpPath)}
    _ = Environment.pop("KIT_RUN_DEFAULTS", None)
    Reply = RunProcess(
        (KPythonPath, "-m", "KitCli", "run", FormatName, "--max-seconds", "1"),
        cwd=TmpPath,
        env=Environment,
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    assert Reply.returncode == 2, Reply.stderr
    Outcome = LoadJson(Reply.stdout)
    assert Outcome["status"] == "coverage_incomplete"
    Result = FilePath(Outcome["result"])
    assert Result.is_file() and Result.is_relative_to(TmpPath / ".kit/Runs")
    assert LoadJson(Result.read_bytes())["features"].get(FormatName)


# graceful teardown must drain the active chunk before the launcher exits
def StopProgramme(
    Child: OpenProcess[str],
    Command: tuple[str, ...],
    TmpPath: FilePath,
    Environment: dict[str, str],
) -> None:
    try:
        Plans = list((TmpPath / ".kit/Runs").glob("*/ProgrammeCataloguePlan.json"))
        if Child.poll() is None and Plans:
            StopReply = RunProcess(
                (*Command, "--directory", str(Plans[0].parent), "--stop"),
                cwd=TmpPath,
                env=Environment,
                capture_output=True,
                timeout=20,
                check=False,
                text=True,
            )
            assert StopReply.returncode == 0, StopReply.stderr
    finally:
        try:
            _ = Child.wait(timeout=30)
        except TimeoutExpired:
            Child.kill()
            _ = Child.wait(timeout=10)


# two completed chunk receipts show that catalogue work advances before an operator stops it
def CheckContinuous(TmpPath: FilePath) -> None:
    Environment = {**KEnvironment, "HOME": str(TmpPath), "USERPROFILE": str(TmpPath)}
    _ = Environment.pop("KIT_RUN_DEFAULTS", None)
    Command = (
        KPythonPath,
        "-m",
        "KitCli",
        "run",
        "--root",
        str(FilePath(__file__).resolve().parents[3]),
        "solidworks",
    )
    RunsPath = TmpPath / ".kit/Runs"
    StdOut = TmpPath / "ProgrammeOutput.json"
    StdErr = TmpPath / "ProgrammeProgress.log"
    with (
        StdOut.open("w", encoding="utf-8") as Output,
        StdErr.open("w", encoding="utf-8") as Progress,
    ):
        with OpenProcess(
            (*Command, "--offline", "--max-seconds", "1"),
            cwd=TmpPath,
            env=Environment,
            stdout=Output,
            stderr=Progress,
            text=True,
        ) as Child:
            Deadline = ClockNow() + 85
            Receipts: list[FilePath] = []
            try:
                while Child.poll() is None and ClockNow() < Deadline:
                    Receipts = list(RunsPath.glob("*/CatalogueChunk000002Receipt.json"))
                    if Receipts:
                        break
                    WaitFor(0.1)
            finally:
                StopProgramme(Child, Command, TmpPath, Environment)
            assert Receipts, StdErr.read_text(encoding="utf-8")
            assert Child.returncode == 0, StdErr.read_text(encoding="utf-8")
    Outcome = LoadJson(StdOut.read_bytes())
    assert Outcome["status"] == "stopped"
    assert Outcome["chunk"] >= 2
    assert FilePath(Outcome["directory"]) == Receipts[0].parent
    Result = Receipts[0].parent / Outcome["catalogue_result"]
    assert Result.name == f"CatalogueChunk{Outcome['chunk']:06}.json"
    Snapshot = Result.read_bytes()
    assert HashBytes(Snapshot).hexdigest() == Outcome["catalogue_result_sha256"]
    assert LoadJson(Snapshot)["features"].get("solidworks")


# explicit checkout selection must refuse missing tools rather than silently executing another checkout
def CheckBadRoot(TmpPath: FilePath) -> None:
    Reply = RunProcess(
        (KPythonPath, "-m", "KitCli", "run", "fusion"),
        cwd=TmpPath,
        env={
            **KEnvironment,
            "KIT_RESEARCH_CHECKOUT": str(TmpPath / "missing"),
            "HOME": str(TmpPath),
            "USERPROFILE": str(TmpPath),
        },
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert Reply.returncode == 1
    assert "trusted Kit checkout" in Reply.stderr
    assert not (TmpPath / ".kit/Runs").exists()
