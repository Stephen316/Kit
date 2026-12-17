# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from json import loads as DecodeJson
from math import nextafter as NextValue
from pathlib import Path

from pytest import mark

from tests.Research.Inference.Authoring.Recipes.RunProbe import RunProbe
from tests.Research.Inference.Authoring.SolidWorks.CompileCapture import CompileCapture


# actual framework parsing and capture serialization must conserve every compiled driving edit bit
@mark.parametrize(
    "RecipeKey,Height",
    (
        ("revolve-midplane", 10.1507),
        ("revolve-midplane", 12.0002),
        ("revolve-midplane", 10.5617),
        ("revolve-two-direction", 11.8495),
        ("revolve-thin", 11.9043),
        ("revolve-thin", NextValue(10.7946, 0.0)),
        ("revolve-two-direction", NextValue(11.8495, float("inf"))),
    ),
)
def CheckTransport(TmpPath: Path, RecipeKey: str, Height: float) -> None:
    Compiled = RunProbe(
        TmpPath, "compile", {"recipe": RecipeKey, "parameters": {"height_mm": Height}}
    )
    assert Compiled.returncode == 0, Compiled.stderr
    CaseValue = DecodeJson(Compiled.stdout)
    CasePath = TmpPath / "Case.json"
    _ = CasePath.write_text(Compiled.stdout, encoding="utf-8")
    ResultPath = TmpPath / "Transport.json"
    Process = CompileCapture(CasePath, TmpPath / "Capture", TransportPath=ResultPath)
    assert Process.returncode == 0, Process.stdout + Process.stderr
    Observed = DecodeJson(ResultPath.read_bytes())
    Expected = {
        Entry["parameter"]: Entry["value"]
        for Entry in CaseValue["options"]["program"]["edits"]
    }
    assert Observed.keys() == Expected.keys()
    assert all(
        float(Observed[Field]).hex() == Value.hex() for Field, Value in Expected.items()
    )
    assert not (TmpPath / "Capture").exists()
