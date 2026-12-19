# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from hashlib import sha256
from pathlib import Path
from sys import platform
from traceback import format_exc

from CaptureTools.Catalogue.SolidWorks.RunSolidPhase import RunSolidPhase
from CaptureTools.Catalogue.SolidWorks.SolidBatchSize import SolidBatchScale
from CaptureTools.Catalogue.SolidWorks.PrepareBatch import PrepareBatch
from CaptureTools.Catalogue.SolidWorks.VerifySolid import VerifyPrerequisites, VerifySolid
from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from InferenceGrid.Authoring.NativeEnvironment import ValidateNative
from Records import digest, read_record


# startup sharing remains bounded while every case retains independent artifacts and acceptance
def RunSolidBatch(Cases, OutputDirectory, HostConfig, Revision=None, WaitCheck=None, *, Checkpoints=None, PrerequisiteFiles=None, RepairEvidence=False):
    if platform != "win32":
        raise ValueError("SOLIDWORKS authoring requires an isolated Windows host")
    if (
        not isinstance(HostConfig, dict)
        or not {"interop_assembly", "executable"} <= HostConfig.keys()
        or HostConfig.keys()
        - {"interop_assembly", "executable", "phase_seconds", "native_environment", "capture_startup_profile", "verification_mode", "routine_queue", "routine_owner", "desktop_workers", "desktop_group_size", "desktop_schedule", "desktop_learned_commit_margin", "desktop_oracle_wait_seconds", "desktop_standby"}
    ):
        raise ValueError("SOLIDWORKS host requires executable and interop paths")
    from InferenceGrid.Authoring.RoutineFallback import FreshSolidHost
    HostConfig = FreshSolidHost(HostConfig)
    if "native_environment" in HostConfig:
        ValidateNative(HostConfig["native_environment"])
    for PathName in ("interop_assembly", "executable"):
        PathValue = Path(HostConfig[PathName])
        if not PathValue.is_absolute() or not PathValue.is_file():
            raise ValueError("SOLIDWORKS host paths must name existing absolute files")
    PhaseSeconds = HostConfig.get("phase_seconds", 600)
    if type(PhaseSeconds) is not int or not 1 <= PhaseSeconds <= 86400:
        raise ValueError("SOLIDWORKS phase timeout must be between 1 and 86400 seconds")
    from CaptureTools.Catalogue.SolidWorks.DesktopCatalogue import DesktopOptions, RunDesktopPhases
    Desktop = DesktopOptions(HostConfig)
    Original = [ValidateSolid(CaseValue) for CaseValue in Cases]
    if Desktop is not None and any(CaseValue.get("prerequisites") for CaseValue in Original):
        raise ValueError("recipe input refused: desktop workers cannot order prerequisite cases")
    if HostConfig.get("verification_mode") == "document_reopen" and any(
        case.get("document_kind", "part") != "part" for case in Original
    ):
        raise ValueError("recipe input refused: document capture requires independent fresh processes")
    Prepared = PrepareBatch(Cases, OutputDirectory, PrerequisiteFiles=PrerequisiteFiles)
    Normal, CasePaths = Prepared["cases"], Prepared["outputs"]
    if "phase_seconds" not in HostConfig:
        HostConfig = {**HostConfig, "phase_seconds": 600 * SolidBatchScale(len(Normal))}
    ManifestPath, ManifestPin = Prepared["manifest"], Prepared["manifest_sha256"]
    OutputPath = ManifestPath.parent
    Routine = HostConfig.get("verification_mode") == "document_reopen"
    DesktopRejected = {}
    if Routine:
        from InferenceGrid.Authoring.SolidRoutine import RequestRoutine

        for CaseValue in Normal:
            VerifyPrerequisites(CaseValue, OutputPath)
        owner = RequestRoutine(ManifestPath, HostConfig, Revision)
    if Desktop is not None:
        if Checkpoints is not None:
            Checkpoints.load(Normal)
        DesktopRejected = RunDesktopPhases(Prepared, HostConfig, WaitCheck, checkpoints=Checkpoints)
        if sha256(ManifestPath.read_bytes()).hexdigest() != ManifestPin:
            raise ValueError("SOLIDWORKS desktop catalogue manifest changed")
    for PhaseName in (() if Routine or Desktop is not None else ("first", "second")):
        for CaseValue in Normal:
            VerifyPrerequisites(CaseValue, OutputPath)
        RunSolidPhase(ManifestPath, OutputPath, HostConfig, PhaseName, IsBatch=True)
        if sha256(ManifestPath.read_bytes()).hexdigest() != ManifestPin:
            raise ValueError(
                "SOLIDWORKS batch manifest changed during native execution"
            )
        for CaseOutput in CasePaths:
            for Suffix in ("-owner.json", "-native.json"):
                Evidence = (OutputPath / (PhaseName + Suffix)).read_bytes()
                with (CaseOutput / (PhaseName + Suffix)).open("xb") as ReceiptFile:
                    ReceiptFile.write(Evidence)
    if RepairEvidence:
        from RepairTickets import Publish
    Reports = []
    for CaseValue, InputCase, CaseOutput in zip(Normal, Original, CasePaths, strict=True):
        Configured = str(CaseOutput / "ConfiguredCase.json")
        RecipeOutput = CaseOutput / CaseValue["recipe"]
        Evidence = {key: str(RecipeOutput / file) for key, file in
                    (("receipt", "receipt.json"), ("measurements", "measurements.json"))
                    if (RecipeOutput / file).is_file()}
        Checker = CaseOutput / "Checker.json"
        Checkpoint = Checkpoints.reports.get(digest(CaseValue)) if Checkpoints is not None else None
        if Checkpoint is not None:
            Report = Checkpoint
        elif Configured in DesktopRejected:
            Report = {"case": CaseValue, "native_rejection": DesktopRejected[Configured], "rejection_stage": "capture infrastructure"}
        elif Desktop is not None and Checkpoints is not None:
            Report = {"case": CaseValue, "native_rejection": "catalogue case lacks qualified or rejected evidence after desktop execution", "rejection_stage": "verification"}
        else:
            try:
                Report = VerifySolid(CaseValue, CaseOutput, Routine=Routine)
            except Exception as Error:
                Stack = format_exc()
                if RepairEvidence:
                    Publish(Checker, {"status": "rejected", "message": str(Error), "traceback": Stack})
                    Evidence.update(checker=str(Checker), traceback=Stack)
                Reports.append({"case": InputCase, "native_rejection": str(Error) if isinstance(Error, ValueError) else f"{type(Error).__name__}: {Error}", "rejection_stage": "verification", "traceback": Stack, "verification_mode": HostConfig.get("verification_mode", "fresh_process"),
                                **({"repair_evidence": Evidence} if RepairEvidence else {})})
                continue
            if RepairEvidence:
                Publish(Checker, {"status": "passed"})
                Evidence["checker"] = str(Checker)
        if "native_rejection" in Report:
            Reports.append({**Report, "case": InputCase, **({"repair_evidence": Evidence} if RepairEvidence else {})})
            continue
        if Routine:
            try:
                receipt = read_record(CaseOutput / "Routine.json")
                if (receipt["revision"], receipt["pid"], receipt["created"]) != (Revision, owner["pid"], owner["created"]):
                    raise ValueError("routine capture evidence differs from the dispatched owner")
                Report["routine_receipt"] = receipt
            except Exception as Error:
                Reports.append({"case": InputCase, "native_rejection": str(Error) if isinstance(Error, ValueError) else f"{type(Error).__name__}: {Error}",
                                "rejection_stage": "verification", "traceback": format_exc()})
                continue
        Reports.append({
            **Report,
            "case": InputCase,
            **({"repair_evidence": Evidence} if RepairEvidence else {}),
            "native_batch": {
                "manifest_sha256": ManifestPin,
                "case_count": len(Normal),
                "directory": str(OutputPath),
            },
        })
    return Reports
