# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from contextlib import AbstractContextManager
from importlib import import_module as ImportModule
from os import environ as ProcessEnv, pathsep as PathSep
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import argv as Arguments, executable as PythonBinary, platform as HostPlatform
from tempfile import TemporaryDirectory
from threading import Event as CancelEvent
from typing import cast as CastValue

from pytest import mark as MarkTests

from tests.Research.Windows.PhaseCoordination.PhaseQueueSession import QueueSession
from tests.Research.Windows.PhaseCoordination.PhaseQueueTypes import PhaseBudget


# actual peer admission must surface the expected refusal without starting a child
def RejectedPeer(
    Session: QueueSession,
    Monitor: PhaseBudget,
    GroupName: str,
    PhaseName: str,
    Cancelled: CancelEvent,
) -> str:
    CancelScope = CastValue(
        Callable[[CancelEvent], AbstractContextManager[None]],
        getattr(Monitor, "cancel_on"),
    )
    with CancelScope(Cancelled):
        try:
            Session.RunPhase(GroupName, PhaseName)
        except RuntimeError as Problem:
            return str(Problem)
    raise AssertionError("waiting peer was unexpectedly launched")


# a held peer proves refusal occurs before ownership drain with no second launch
def RunContention(
    Session: QueueSession, Monitor: PhaseBudget, RootPath: FilePath, ModeValue: str
) -> None:
    GatePath = RootPath / "Release"
    Cancelled = CancelEvent()
    with ThreadPoolExecutor(max_workers=3) as Workers:
        Owner = Workers.submit(Session.RunPhase, "Alpha", "first", GatePath)
        try:
            Session.AwaitMarker("Alpha-first.ready")
            Waiting = [
                Workers.submit(
                    RejectedPeer, Session, Monitor, GroupName, PhaseName, Cancelled
                )
                for GroupName, PhaseName in (("Bravo", "first"), ("Charlie", "second"))
            ]
            Session.AwaitQueued(2)
            if ModeValue == "Scoped":
                CancelRequests = CastValue(
                    Callable[[CancelEvent], None], getattr(Monitor, "cancel_admissions")
                )
                CancelRequests(Cancelled)
                Expected = "native verification admission was cancelled"
            else:
                BlockLaunches = CastValue(
                    Callable[[BaseException], None], getattr(Monitor, "block_launches")
                )
                BlockLaunches(RuntimeError("fixture quit could not be confirmed"))
                Expected = (
                    "native launches blocked after unconfirmed owned process exit"
                )
            assert all(Pending.result(timeout=10) == Expected for Pending in Waiting)
            assert not (RootPath / "Bravo-first.ready").exists()
            assert not (RootPath / "Charlie-second.ready").exists()
            assert not Owner.done()
        finally:
            GatePath.touch()
        Owner.result(timeout=25)


# the real monitor and child lifetimes share an internally allocated directory
def RunProbe(RootPath: FilePath, ModeValue: str) -> None:
    Catalogue = ImportModule("CaptureTools.Catalogue.SolidWorks.CatalogueCapacity")
    Runtime = CastValue(
        AbstractContextManager[PhaseBudget],
        Catalogue.CatalogueCapacity(RootPath, 1, enabled=False),
    )
    with Runtime as Monitor:
        Session = QueueSession(RootPath, Monitor)
        RunContention(Session, Monitor, RootPath, ModeValue)
        if ModeValue == "Scoped":
            Session.RunPhase("Delta", "first")


# both native admission refusal paths are exercised through disposable kernel processes
@MarkTests.skipif(HostPlatform != "win32", reason="Windows process admission")
@MarkTests.parametrize("ModeValue", ("Scoped", "Fence"))
def CheckBroker(ModeValue: str) -> None:
    RepoRoot = FilePath(__file__).resolve().parents[3]
    Process = RunProcess(
        [
            PythonBinary,
            "-B",
            str(FilePath(__file__).resolve()),
            ModeValue,
        ],
        cwd=RepoRoot,
        env={
            **ProcessEnv,
            "PYTHONPATH": PathSep.join(
                (str(RepoRoot), str(RepoRoot / "re/automation"))
            ),
        },
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert Process.returncode == 0, Process.stdout + Process.stderr


if __name__ == "__main__":
    with TemporaryDirectory(prefix="KitNativeAdmission") as Temporary:
        RunProbe(
            FilePath(Temporary), {"Scoped": "Scoped", "Fence": "Fence"}[Arguments[1]]
        )
