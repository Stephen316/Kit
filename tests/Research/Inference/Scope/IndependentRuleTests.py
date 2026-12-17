# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from hashlib import sha256 as HashBytes
from json import dumps as EncodeJson
from pathlib import Path as FilePath
from sqlite3 import connect as OpenDatabase

from tests.Research.Inference.Scope.FeatureHandoffTests import RunAutomation


# an empty live registry must never produce a vacuous native qualification report
def CheckEmptyRules(TmpPath: FilePath) -> None:
    Snapshot = TmpPath / "Status.json"
    _ = Snapshot.write_text(EncodeJson({"cohorts": []}), encoding="utf-8")
    Supervisor = TmpPath / "Supervisor.json"
    _ = Supervisor.write_text(
        EncodeJson(
            {"snapshot": HashBytes(Snapshot.read_bytes()).hexdigest(), "workers": {}}
        ),
        encoding="utf-8",
    )
    Selection = TmpPath / "Selection.json"
    _ = Selection.write_text(
        EncodeJson({"supervisor": str(Supervisor), "exposure_roots": {}}),
        encoding="utf-8",
    )
    ReportPath = TmpPath / "Frozen.json"
    ErrorText = RunAutomation(
        "InferenceGrid/Authoring/Independent/IndependentRules.py",
        TmpPath,
        "--output",
        ReportPath,
        "freeze",
        Selection,
        Expected=1,
    )
    assert "every registered worker needs an exposure roster" in ErrorText
    assert not ReportPath.exists()
    with OpenDatabase(TmpPath / "Exposure.sqlite3") as Database:
        assert Database.execute("SELECT COUNT(*) FROM frozen").fetchone() == (0,)


# failed and repeated command invocations must preserve prior evidence bytes
def CheckBaseline(TmpPath: FilePath) -> None:
    ReportPath = TmpPath / "Result.json"
    ErrorText = RunAutomation(
        "InferenceGrid/Authoring/Independent/IndependentRules.py",
        TmpPath,
        "--output",
        ReportPath,
        "verify",
        "unknown",
        TmpPath / "Missing.json",
        Expected=1,
    )
    assert "unknown frozen baseline" in ErrorText
    assert not ReportPath.exists()
    _ = ReportPath.write_text("retained evidence\n", encoding="utf-8")
    ErrorText = RunAutomation(
        "InferenceGrid/Authoring/Independent/IndependentRules.py",
        TmpPath,
        "--output",
        ReportPath,
        "verify",
        "unknown",
        TmpPath / "Missing.json",
        Expected=2,
    )
    assert "unused report path" in ErrorText
    assert ReportPath.read_text(encoding="utf-8") == "retained evidence\n"


# offline preparation must preserve prior outputs before consulting any external native evidence
def CheckRefill(TmpPath: FilePath) -> None:
    OutputPath = TmpPath / "Existing"
    OutputPath.mkdir()
    EvidencePath = OutputPath / "Selection.json"
    _ = EvidencePath.write_text("retained evidence\n", encoding="utf-8")
    ErrorText = RunAutomation(
        "InferenceGrid/Authoring/Independent/RunRefill.py",
        "--supervisor",
        TmpPath / "AbsentSupervisor.json",
        "--store",
        TmpPath / "Absent.sqlite3",
        "--baseline",
        "unknown",
        "--output",
        OutputPath,
        Expected=1,
    )
    assert "unused output directory" in ErrorText
    assert EvidencePath.read_text(encoding="utf-8") == "retained evidence\n"


# a held native validation must never publish a projection even when the slot also appears in qualified
def CheckHeldRead(TmpPath: FilePath) -> None:
    Evidence = TmpPath / "Validation.json"
    Target = TmpPath / "Projection.json"
    _ = Evidence.write_text(
        EncodeJson(
            {
                "baseline": "frozen",
                "held": {"move-body": {}},
                "qualified": {"move-body": {}},
            }
        ),
        encoding="utf-8",
    )
    OpenDatabase(TmpPath / "Exposure.sqlite3").close()
    ErrorText = RunAutomation(
        "InferenceGrid/Authoring/Independent/QualifiedRead.py",
        "--store",
        TmpPath,
        "--validation",
        Evidence,
        "--source",
        TmpPath / "Unavailable.SLDPRT",
        "--slot",
        "move-body",
        "--baseline",
        "frozen",
        "--build",
        "34.4.1",
        "--output",
        Target,
        Expected=1,
    )
    assert "rule is not independently qualified" in ErrorText
    assert not Target.exists()


# reopening the exposure database must still refuse both directions of control reuse
def CheckEditReuse() -> None:
    Output = RunAutomation("Acceptance/EditDifferentials/CheckExposure.py")
    assert "disjoint plans 12 overlap refusals" in Output
