# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from argparse import ArgumentParser
from hashlib import sha256
from json import dumps
from pathlib import Path
from sys import path

path[:0] = [
    str(Path(__file__).resolve().parents[2]),
    str(Path(__file__).resolve().parents[4] / "src"),
]

from InferenceGrid.Authoring.DecodeCapture import DecodeCapture
from InferenceGrid.Authoring.ReadNative import ReadNative
from InferenceGrid.Authoring.ReadNativeEvidence import ReadNativeEvidence
from InferenceSession import read_session
from Sessions import write_private
from FailureRecovery.DecodeCache import DecodeCache
from FailureRecovery.Store import SessionRecovery
from FailureRecovery.CaptureSeal import CheckSeal


# accepted native samples automatically continue through deterministic public decoding
def RunDecode(SessionPath, ResultPath=None):
    PacketValue, Execution = read_session(SessionPath)
    JobValue = PacketValue["job"]
    if (
        JobValue["kind"] != "catalogue.decode"
        or set(JobValue["options"]) != {"application"}
        or JobValue["options"]["application"] not in {"fusion", "solidworks"}
    ):
        raise ValueError("invalid catalogue sample decoding job")
    Recovery = SessionRecovery(SessionPath, PacketValue)
    if JobValue["id"].startswith("failure-replay:") and Recovery is None:
        raise ValueError(
            "sealed replay requires its authenticated co-located controller cache store"
        )
    try:
        if Recovery is not None:
            Sealed = Recovery.db.execute(
                "SELECT seal FROM failure_replay_jobs WHERE job=?", (JobValue["id"],)
            ).fetchone()
            if Sealed is not None:
                Seal = CheckSeal(
                    Path(__file__).resolve().parents[4],
                    Recovery,
                    Sealed["seal"],
                    PacketValue,
                )
                if JobValue["inputs"]["bundle"] != {
                    "dependency": Seal["capture_job"],
                    "artifact": Seal["bundle_role"],
                }:
                    raise ValueError(
                        "replay job differs from its sealed capture bundle"
                    )
        parts, reopened = None, {}
        if "assembly.report" in PacketValue["inputs"]:
            from InferenceGrid.Authoring.AssemblyInputs import AssemblyInputs
            if JobValue["options"]["application"] != "solidworks":
                raise ValueError("assembly dependencies require SOLIDWORKS")
            Sources, parts, reopened = AssemblyInputs(SessionPath, PacketValue)
        else:
            Sources = ReadNative(SessionPath, PacketValue)
        from InferenceGrid.Authoring.EditDifferentials import CollectRecords, CompareRecords, BoundCase
        from InferenceGrid.Authoring.EditContrasts import RULE
        pool = {}
        NativeEvidence = ReadNativeEvidence(SessionPath, PacketValue, Sources)
        Cache = DecodeCache(Path(__file__).resolve().parents[4], Recovery)
        RecordsValue, Artifacts = [], {}
        for IndexValue, (NameValue, Content) in enumerate(sorted(Sources.items())):
            if parts is not None or NameValue.lower().endswith((".sldasm", ".slddrw")):
                ReportValue, Neutral = DecodeCapture(
                    Content, JobValue["options"]["application"], NameValue,
                    NativeEvidence.get(NameValue), parts=parts,
                    components=reopened[NameValue]["components"] if parts is not None else None,
                )
            else:
                ReportValue, Neutral = Cache.decode(
                    Content, JobValue["options"]["application"], NameValue,
                    NativeEvidence.get(NameValue),
                    {"job": JobValue["id"], "fingerprint": PacketValue["fingerprint"], "file": NameValue},
                )
            if JobValue["options"]["application"] == "solidworks" and JobValue["rule_version"] == RULE:
                CollectRecords(pool, ReportValue, Neutral)
            RecordsValue.append(ReportValue)
            if Neutral is not None:
                Relative = f"Neutral{IndexValue}.json"
                RawValue = Neutral.encode("utf-8")
                Role = (
                    "neutral"
                    if ReportValue.get("portable_complete") is True
                    else "research.partial-neutral"
                )
                if Role == "research.partial-neutral":
                    Relative = f"PartialNeutral{IndexValue}.json"
                    RawValue = dumps(
                        {
                            "schema": 1,
                            "artifact_kind": "research.partial-neutral",
                            "status": ReportValue["status"],
                            "source_sha256": ReportValue["source_sha256"],
                            "neutral_sha256": sha256(
                                Neutral.encode("utf-8")
                            ).hexdigest(),
                            "portable_complete": False,
                            "native_acceptance": "not_established",
                            "neutral_json": Neutral,
                        },
                        sort_keys=True,
                        ensure_ascii=False,
                    ).encode("utf-8")
                (SessionPath / "work" / Relative).write_bytes(RawValue)
                Artifacts[f"{Role}.{IndexValue}"] = {
                    "path": Relative,
                    "sha256": sha256(RawValue).hexdigest(),
                    "size_bytes": len(RawValue),
                }
        state=None
        if parts is not None:
            from InferenceGrid.Authoring.AssemblyStateDiscovery import StateEvidence
            state=StateEvidence(Sources,reopened,NativeEvidence)
        differentials = []
        if pool:
            from InferenceGrid.Authoring.ProjectEdits import ProjectDraft
            differentials = list(CompareRecords(pool, BoundCase(SessionPath, PacketValue)))
            for row in differentials:
                ProjectDraft(row, pool[row["recipe"]], Sources)
        Cache.check()
        write_private(
            SessionPath / "result.json" if ResultPath is None else ResultPath,
            {
                "outcome": "completed",
                "reason": "recorded deterministic reader results for accepted native samples",
                "records": {
                    "status": (
                        "read"
                        if all(Entry["status"] == "read" for Entry in RecordsValue)
                        else "decode_unresolved"
                    ),
                    "samples": RecordsValue,
                    **({"assembly_state":state} if state else {}),
                    **({"edit_differentials": differentials} if pool else {}),
                    "execution": Execution,
                    "portable_complete": False,
                    "failure_cache": Cache.stats,
                },
                "artifacts": Artifacts,
            },
        )
    finally:
        if Recovery is not None:
            Recovery.db.close()


# a fixed entry point prevents configured native commands from entering decoder execution
def MainDecode():
    ParserValue = ArgumentParser(allow_abbrev=False)
    ParserValue.add_argument("session", type=Path)
    ParserValue.add_argument("--resident-directory", type=Path)
    ArgsValue = ParserValue.parse_args()
    SessionPath = ArgsValue.session.resolve()
    PacketValue, _ = read_session(SessionPath)
    if (
        ArgsValue.resident_directory is not None
        and PacketValue["job"]["options"].get("application") == "solidworks"
    ):
        from CatalogueReader.Request import request_session

        request_session(ArgsValue.resident_directory, SessionPath)
    else:
        RunDecode(SessionPath)


if __name__ == "__main__":
    MainDecode()
