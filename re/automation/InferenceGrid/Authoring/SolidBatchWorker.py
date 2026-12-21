# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from argparse import ArgumentParser
from contextlib import nullcontext
from hashlib import sha256
from json import dumps
from pathlib import Path
from sys import path, stderr

path[:0] = [str(Path(__file__).resolve().parents[2])]

from CaptureTools.Catalogue.SolidWorks.DesktopCheckpoints import CatalogueCheckpoints
from CaptureTools.Catalogue.SolidWorks.RunSolidBatch import RunSolidBatch
from CaptureTools.Catalogue.SolidWorks.CatalogueOracle import OracleWaitEnd
from InferenceGrid.Authoring.OracleSession import OracleSession
from CaptureTools.Catalogue.SolidWorks.SolidBatchSize import KSolidBatchCases
from CaptureTools.Catalogue.SolidWorks.SolidRecovery import CAPTURE_CONTRACT_FAILURE, SolidRecovery
from InferenceGrid.Authoring.PackNative import PackNative
from InferenceGrid.Authoring.DocumentJobs import RestoreParents
from InferenceGrid.Authoring.NativeAttempt import MakeNativePath
from InferenceGrid.Authoring.SolidSources import ReadSolidPins
from InferenceInputs import read_json_input
from InferenceSession import read_session
from Records import digest, read_record
from Sessions import write_private


# startup is shared across a small batch while every case keeps independent native and decoder evidence
def RunBatchJob(SessionPath, HostPath):
    PacketValue, Execution = read_session(SessionPath)
    JobValue = PacketValue["job"]
    if (
        JobValue["kind"] != "capture.catalogue.solidworks.batch"
        or "cases" not in PacketValue["inputs"]
        or set(JobValue["options"]) != {"cases_sha256"}
    ):
        raise ValueError("invalid catalogue SOLIDWORKS batch capture job")
    CaseRecord = read_json_input(SessionPath, PacketValue["inputs"]["cases"])
    if (
        not isinstance(CaseRecord, dict)
        or type(CaseRecord.get("schema_version")) is not int
        or set(CaseRecord) != {
            1: {"schema_version", "samples"},
            2: {"schema_version", "samples", "host_sha256"},
            3: {"schema_version", "samples", "host_sha256", "projection"},
        }.get(CaseRecord["schema_version"])
        or not isinstance(CaseRecord["samples"], list)
        or not 1 <= len(CaseRecord["samples"]) <= KSolidBatchCases
        or digest(CaseRecord) != JobValue["options"]["cases_sha256"]
    ):
        raise ValueError("native batch differs from its scheduled input")
    Samples = CaseRecord["samples"]
    Identities = set()
    for Sample in Samples:
        if (
            not isinstance(Sample, dict)
            or set(Sample) != {"sample", "case"}
            or Sample["sample"] != "solidworks:" + digest(Sample["case"])[:16]
            or Sample["sample"] in Identities
        ):
            raise ValueError("native batch sample identity is invalid or repeated")
        Identities.add(Sample["sample"])
    SourcePins = ReadSolidPins(JobValue["tool_version"])
    WorkPath = SessionPath / "work"
    HostValue = read_record(HostPath)
    if CaseRecord["schema_version"] in (2, 3):
        if (digest(HostValue) != CaseRecord["host_sha256"] or "desktop_workers" in HostValue
                or HostValue.get("verification_mode") != "fresh_process"):
            raise ValueError("scheduled document host differs or is not fresh-process")
    elif any(s["case"].get("document_kind", "part") != "part" for s in Samples):
        raise ValueError("document capture requires a host pin")
    if CaseRecord["schema_version"] == 3 and set(HostValue) - {
        "verification_mode", "executable", "interop_assembly", "phase_seconds", "native_environment", "capture_startup_profile"
    }:
        raise ValueError("unexpected private projection host settings")
    Sources = RestoreParents(SessionPath, PacketValue, Samples, SourcePins)
    OutputPath = MakeNativePath(SessionPath, HostPath)
    if CaseRecord["schema_version"] in (2, 3) and JobValue["max_attempts"] == 1:
        write_private(OutputPath.parent / "Attempt.json", {
            "session": SessionPath.name, "fingerprint": Execution["fingerprint"],
            "generation": PacketValue.get("generation"), "attempt": PacketValue.get("attempt"),
            "job_sha256": Execution["definition_sha256"], "cases_sha256": digest(CaseRecord),
        })
    Checkpoints = (
        CatalogueCheckpoints(HostPath.parent, Execution, HostValue, SourcePins)
        if "desktop_workers" in HostValue
        else None
    )
    WaitCheck = OracleSession(SessionPath, HostPath, PacketValue, HostValue) if HostValue.get("desktop_oracle_wait_seconds", 0) else None
    try:
        life = nullcontext()
        if HostValue.get("routine_owner") == "batch":
            from InferenceGrid.Authoring.SolidRoutine import OwnSolidRoutine

            OracleSession(SessionPath, HostPath, PacketValue, HostValue)()
            life = OwnSolidRoutine(HostPath.parent, Path(__file__).resolve().parents[4],
                                   HostPath, JobValue["tool_version"])
        with life:
            if CaseRecord["schema_version"] == 3:
                from InferenceGrid.Authoring.Independent.StageProjection import admit_attempt

                admit_attempt(HostPath, PacketValue, CaseRecord)
            Reports = RunSolidBatch(
                [Sample["case"] for Sample in Samples],
                OutputPath,
                HostValue,
                Revision=JobValue["tool_version"],
                WaitCheck=WaitCheck,
                Checkpoints=Checkpoints,
                PrerequisiteFiles=Sources,
            )
    except OracleWaitEnd as Fault:
        write_private(SessionPath / "result.json", {
            "outcome": "waiting_application", "reason": str(Fault),
            "records": {"application": "solidworks", "native_admitted": False,
                "portable_complete": False, "native_acceptance": "not_established"},
        })
        return
    if not isinstance(Reports, list) or len(Reports) != len(Samples):
        raise ValueError("native batch lacks a result for every case")
    Bundles, Cases, Artifacts = {}, {}, {}
    for IndexValue, (Sample, Report) in enumerate(zip(Samples, Reports, strict=True)):
        if Report["case"] != Sample["case"]:
            raise ValueError("native batch report belongs to another case")
        if "native_rejection" in Report:
            Cases[Sample["sample"]] = {
                "case": Sample["case"],
                "native_verified": False,
                "native_rejection": Report["native_rejection"],
            }
            continue
        BundlePath, Manifest = PackNative(WorkPath, Report, f"Samples{IndexValue}.zip")
        RoleValue = f"bundle.{IndexValue}"
        Bundles[RoleValue] = Manifest
        Cases[Sample["sample"]] = {
            "case": Sample["case"],
            "bundle_artifact": RoleValue,
            "archives": Manifest,
            "native_verified": Report.get("verification_mode") != "document_reopen",
            "verification_mode": Report.get("verification_mode", "fresh_process"),
        }
        Content = BundlePath.read_bytes()
        Artifacts[RoleValue] = {
            "path": BundlePath.name,
            "sha256": sha256(Content).hexdigest(),
            "size_bytes": len(Content),
        }
    ReportPath = WorkPath / "NativeReport.json"
    ReportPath.write_text(dumps({"cases": Reports}, sort_keys=True), encoding="utf-8")
    Content = ReportPath.read_bytes()
    Artifacts["report"] = {
        "path": ReportPath.name,
        "sha256": sha256(Content).hexdigest(),
        "size_bytes": len(Content),
    }
    write_private(
        SessionPath / "result.json",
        {
            "outcome": "completed",
            "reason": (
                "captured and measured every native case using the recorded verification mode"
                if len(Bundles) == len(Samples)
                else "recorded native acceptance and rejection by case using the recorded verification mode"
            ),
            "records": {
                "application": "solidworks",
                "bundles": Bundles,
                "cases": Cases,
                "execution": Execution,
                "source_pins": SourcePins,
            },
            "artifacts": Artifacts,
        },
    )


# only the fixed supervisor entry may dispatch the configured native batch owner
def MainBatchJob():
    Parser = ArgumentParser(allow_abbrev=False)
    Parser.add_argument("--host", required=True, type=Path)
    Parser.add_argument("session", type=Path)
    Args = Parser.parse_args()
    try:
        RunBatchJob(Args.session.resolve(), Args.host.resolve())
    except SolidRecovery as Fault:
        print(Fault, file=stderr)
        raise SystemExit(Fault.status) from None
    except (ValueError, KeyError, TypeError) as Fault:
        print(f"SOLIDWORKS capture contract: {type(Fault).__name__}: {Fault}", file=stderr)
        raise SystemExit(CAPTURE_CONTRACT_FAILURE) from None


if __name__ == "__main__":
    MainBatchJob()
