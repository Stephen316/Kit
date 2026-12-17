# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
from hashlib import sha256 as HashBytes
from importlib import import_module as ImportModule
from json import dumps as EncodeJson
from pathlib import Path as FilePath
from subprocess import CompletedProcess as ProcessResult, run as RunProcess
from sys import executable as PythonBinary
from types import SimpleNamespace


# the phase peer provides real output and exit boundaries without a licensed process
class CrashSession:

    # each group gets its own attempt sequence so accidental replay remains observable
    def __init__(self, RootPath: FilePath, Outcomes: tuple[str, ...]) -> None:
        super().__init__()
        self.RootPath = RootPath
        self.Outcomes = Outcomes
        self.Phases: list[str] = []

    # the runtime expects the capture root on the same interface as a desktop session
    def AsSession(self) -> SimpleNamespace:
        return SimpleNamespace(root=self.RootPath, phase=self.RunPhase)

    # process exit status drives recovery while exclusive writes reveal stale output
    def RunPhase(self, Manifest: FilePath, PhaseName: str, CountValue: int) -> FilePath:
        Index = len(self.Phases)
        Folder = self.RootPath / f"{Manifest.stem}-{Index}"
        Folder.mkdir()
        self.Phases.append(PhaseName)
        Outcome = self.Outcomes[Index]
        Process = RunProcess(
            [
                PythonBinary,
                "-B",
                str(FilePath(__file__).with_name("CataloguePhasePeer.py")),
                Folder.name,
                PhaseName,
                Outcome,
            ],
            cwd=self.RootPath / Manifest.stem,
            capture_output=True,
            check=False,
            timeout=15,
        )
        Lifetime: dict[str, object] = {
            "phase": PhaseName,
            "exit_observed": Outcome not in {"unconfirmed", "unconfirmed_registration"},
            "exit_code": Process.returncode,
            "manifest_sha256": HashBytes(Manifest.read_bytes()).hexdigest(),
            "planned_retained_documents": CountValue,
            "unexpected_native_exit": Outcome in {"crash", "changed", "unconfirmed"},
            "native_exit_code": (
                Process.returncode
                if Outcome in {"crash", "changed", "unconfirmed"}
                else None
            ),
            "worker_exit_code": Process.returncode,
            "timed_out": False,
        }
        if Outcome == "attachment_exit":
            Lifetime["termination_error"] = (
                "error: (5, TerminateProcess, Access is denied)"
            )
        else:
            Lifetime["forced_stop"] = True
        if Outcome == "attached_timeout":
            Lifetime["attached"] = 1
        return FinishPhase(Folder, PhaseName, Outcome, Process, Lifetime)


# each actual peer exit writes the same evidence shape as the native wrapper
def FinishPhase(
    Folder: FilePath,
    PhaseName: str,
    Outcome: str,
    Process: ProcessResult[bytes],
    Lifetime: dict[str, object],
) -> FilePath:
    Recovery = ImportModule("CaptureTools.Catalogue.SolidWorks.DesktopRecovery")
    _ = (Folder / "Lifetime.json").write_text(EncodeJson(Lifetime), encoding="utf-8")
    if Process.returncode == 1:
        Classifier = ImportModule("CaptureTools.Catalogue.SolidWorks.DesktopRetryKind")
        RetryKind = Classifier.DesktopRetryKind(Lifetime, Process.stderr.decode())
        if RetryKind is None and Outcome not in {
            "unconfirmed",
            "unconfirmed_registration",
        }:
            raise RuntimeError("nonretryable owned worker failure")
        if Outcome in {"registration", "legacy_registration", "registration_exhausted"}:
            assert RetryKind == "owned_registration_timeout"
        if Outcome == "attachment_exit":
            assert RetryKind == "native_exit"
        Failure = Lifetime
        if RetryKind is not None:
            Failure = {**Lifetime, "retry_kind": RetryKind}
            _ = (Folder / "Lifetime.json").write_text(
                EncodeJson(Failure), encoding="utf-8"
            )
        raise Recovery.DesktopPhaseFailure(Folder, Failure)
    Process.check_returncode()
    _ = (Folder / f"{PhaseName}-owner.json").write_text(
        EncodeJson(Lifetime), encoding="utf-8"
    )
    _ = (Folder / f"{PhaseName}-native.json").write_bytes(Process.stdout)
    return Folder
