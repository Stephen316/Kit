# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from json import dumps as EncodeJson, loads as DecodeJson
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe

from pytest import mark as CaseMark

from tests.Research.SupervisorClient import KRepoRoot
from tests.Research.Inference.Authoring.Recipes.Relations.RelationTargets import (
    KRelationTargets,
)


# the public planner must preserve mode reservations and native pending status for the complete relation batch
@CaseMark.parametrize("ModeValue", ("discovery", "qualification", "holdout"))
def CheckRelPlan(TmpPath: FilePath, ModeValue: str) -> None:
    Families: dict[str, list[dict[str, object]]] = {}
    for Feature in KRelationTargets.values():
        Family = Feature.rsplit(":", 1)[0]
        Families.setdefault(Family, []).append(
            {"id": Feature, "dependencies": [], "options": []}
        )
    Taxonomy = {
        "schema_version": 1,
        "waves": [{"id": "alpha"}],
        "families": [
            {
                "id": Family,
                "wave": "alpha",
                "parent_id": None,
                "dependencies": [],
                "subfeatures": Features,
            }
            for Family, Features in Families.items()
        ],
    }
    CatalogPath = TmpPath / "Catalogue.json"
    _ = CatalogPath.write_text(EncodeJson(Taxonomy), encoding="utf-8")
    Process = RunProcess(
        [
            PythonExe,
            "-B",
            str(KRepoRoot / "re/automation/InferenceGrid/RunFeatureCatalogue.py"),
            "--solidworks-catalogue",
            str(CatalogPath),
            "--directory",
            str(TmpPath / "Run"),
            "--author-samples",
            "--prepare-only",
            "--capture-mode",
            ModeValue,
        ],
        cwd=KRepoRoot,
        capture_output=True,
        text=True,
        check=False,
        timeout=90,
    )
    if ModeValue != "qualification":
        assert Process.returncode == 1, Process.stdout + Process.stderr
        assert "no executable cases for this capture mode" in Process.stderr
        assert not (TmpPath / "Run").exists()
        return
    assert Process.returncode == 0, Process.stdout + Process.stderr
    Planned = DecodeJson((TmpPath / "Run/AuthoringPlan.json").read_bytes())
    assert {Entry["case"]["recipe"] for Entry in Planned["samples"].values()} == (
        set(KRelationTargets) if ModeValue == "qualification" else set()
    )
    for Feature in Planned["features"]["solidworks"].values():
        assert Feature["status"] == (
            "planned" if ModeValue == "qualification" else "authoring_mode_unselected"
        )
    assert not (TmpPath / "Run/Store").exists()
    assert not list(TmpPath.rglob("*.SLDPRT"))
