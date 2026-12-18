# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from json import dumps as EncodeJson, loads as DecodeJson
from pathlib import Path as FilePath

from pytest import mark as CaseMark

from tests.Research.Inference.Authoring.Recipes.RunProbe import RunProbe
from tests.Research.Inference.Authoring.Recipes.Sketch.SketchTargets import (
    KSketchTargets,
)
from tests.Research.Inference.Authoring.SolidWorks.CompileCapture import CompileCapture


# actual interop compilation and native preflight must accept every reviewed standalone sketch without calling cad
@CaseMark.parametrize("BatchIndex", range((len(KSketchTargets) + 11) // 12))
def CheckSketchHost(TmpPath: FilePath, BatchIndex: int) -> None:
    Cases: list[dict[str, str]] = []
    for Recipe in tuple(KSketchTargets)[BatchIndex * 12 : (BatchIndex + 1) * 12]:
        Compiled = RunProbe(TmpPath, "compile", {"recipe": Recipe})
        assert Compiled.returncode == 0, Compiled.stderr
        CaseValue = DecodeJson(Compiled.stdout)
        assert CaseValue["options"]["program"]["operation"]["kind"] == "sketch"
        CaseDirectory = TmpPath / Recipe
        CaseDirectory.mkdir()
        CasePath = CaseDirectory / "ConfiguredCase.json"
        _ = CasePath.write_text(EncodeJson(CaseValue), encoding="utf-8")
        Cases.append({"configuration": str(CasePath), "output": str(CaseDirectory)})
    Manifest = TmpPath / "Batch.json"
    _ = Manifest.write_text(EncodeJson({"schema": 1, "cases": Cases}), encoding="utf-8")
    Process = CompileCapture(Manifest, TmpPath, True)
    assert Process.returncode == 0, Process.stdout + Process.stderr
    assert "without starting an application" in Process.stdout
    assert not list(TmpPath.rglob("*.SLDPRT"))
