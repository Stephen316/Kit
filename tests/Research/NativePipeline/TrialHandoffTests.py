# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
from collections.abc import Callable, Sequence
from hashlib import sha256 as HashSource
from importlib import import_module as ImportModule
from pathlib import Path as FilePath
from threading import Event as PeerEvent
from types import SimpleNamespace
from typing import Protocol, cast as CastValue

from pytest import MonkeyPatch, mark as MarkTests


# the imported fixture returns owned process evidence for the requested native group
class PeerFixture(Protocol):

    # the fixture receives saved input paths and returns the group observation
    def __call__(
        self, Request: dict[str, object], **Options: Sequence[FilePath]
    ) -> tuple[FilePath, dict[str, object]]:
        raise TypeError("disposable fixture must provide an owned process observation")


# disposable editor groups preserve distinct trial source identities
def PrepareTrials(RootPath: FilePath) -> list[dict[str, object]]:
    Samples: list[dict[str, object]] = []
    for Index in range(4):
        Source = RootPath / f"Input{Index}.SLDPRT"
        Archive = Source.name.encode("ascii")
        _ = Source.write_bytes(Archive)
        Samples.append(
            {
                "path": str(Source),
                "source_path": Source,
                "load": Source.read_bytes,
                "sha256": HashSource(Archive).hexdigest(),
                "trial_index": Index // 2,
            }
        )
    return Samples


# a gated later editor proves that a fresh verifier can finish ahead of it
def GatedPeers(
    RootPath: FilePath, EarlyReopen: PeerEvent, RejectLate: bool
) -> SimpleNamespace:
    Fixture = ImportModule("Acceptance.DesktopReaderWriter20261205.TrialCohortProcess")
    Session = Fixture.FixtureSession(RootPath)
    RunFixture = CastValue(PeerFixture, Session.run)

    # the fixture starts and joins its own real disposable process for each group
    def RunGroup(
        Request: dict[str, object], **Options: Sequence[FilePath]
    ) -> tuple[FilePath, dict[str, object]]:
        Operation = Request["operation"]
        Items = CastValue(list[dict[str, str]], Request["items"])
        FirstName = Items[0]["source"]
        if Operation == "edit" and FirstName == "Part0002Source.SLDPRT":
            assert EarlyReopen.wait(timeout=10)
        Folder, Result = RunFixture(Request, inputs=Options["inputs"])
        Lifetime = CastValue(dict[str, object], Result["process_lifetime"])
        Lifetime["operation"] = Operation
        Observations = CastValue(list[dict[str, object]], Result["observations"])
        for Observation in Observations:
            Observation.update(application="solidworks", build="fixture")
        if (
            RejectLate
            and Operation == "reopen"
            and FirstName == "Part0002Edit00.SLDPRT"
        ):
            Observations[0]["load_errors"] = [1]
        if Operation == "reopen" and FirstName == "Part0000Edit00.SLDPRT":
            EarlyReopen.set()
        return Folder, Result

    return SimpleNamespace(run=RunGroup)


# the completion notification follows both independent observed trial cohorts
@MarkTests.parametrize("RejectLate", (False, True))
def CheckHandoff(TmpPath: FilePath, RejectLate: bool) -> None:
    RepoRoot = FilePath(__file__).resolve().parents[3]
    Milestones: list[int] = []
    ClosedAt: list[tuple[int, ...]] = []

    # the notification sees exactly the completed native trial milestones
    def RecordClose() -> None:
        ClosedAt.append(tuple(Milestones))

    with MonkeyPatch.context() as Patcher:
        AddSourcePath = CastValue(
            Callable[[str], None], getattr(Patcher, "syspath_prepend")
        )
        AddSourcePath(str(RepoRoot / "re/automation"))
        Desktop = ImportModule("EncoderRoundTrip.DesktopReopens")
        _ = Desktop.prepare_reopens(
            GatedPeers(TmpPath, PeerEvent(), RejectLate),
            PrepareTrials(TmpPath),
            2,
            2,
            2,
            schedule="staggered",
            on_trial_reopened=Milestones.append,
            on_native_complete=RecordClose,
        )
    assert Milestones == ([0] if RejectLate else [0, 1])
    assert ClosedAt == ([] if RejectLate else [(0, 1)])
