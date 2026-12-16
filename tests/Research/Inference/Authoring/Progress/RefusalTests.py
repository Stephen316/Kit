# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from pathlib import Path as FilePath

from pytest import mark as CaseMark

from tests.Research.Inference.Authoring.RunProgress import RunProgress


# malformed switches and program injection must fail in the executable admission process before any native work
@CaseMark.parametrize(
    "CaseValue",
    (
        {
            "recipe": "fillet-constant",
            "parameters": {"radius_mm": 2},
            "options": {"program": {}},
        },
        {
            "recipe": "fillet-constant",
            "parameters": {"radius_mm": 2},
            "options": {"variant": "units-inch"},
        },
        {
            "recipe": "fillet-constant",
            "parameters": {"radius_mm": 2},
            "options": {"variant": False},
        },
        {"recipe": "fillet-constant", "parameters": {"radius_mm": True}},
        {"recipe": "fillet-constant", "parameters": {"radius_mm": 6}},
        {"recipe": "fillet-constant", "parameters": {}},
        {
            "recipe": "extrude-offset-start",
            "parameters": {"offset_mm": 7, "depth_mm": 13},
            "options": {"direction": True},
        },
        {
            "recipe": "extrude-offset-start",
            "parameters": {"offset_mm": 7, "depth_mm": 13},
            "options": {"variant": "tangent-chain-off"},
        },
        {
            "recipe": "extrude-offset-start",
            "parameters": {"offset_mm": 7, "depth_mm": 13},
            "options": [],
        },
        {
            "recipe": "revolve-midplane",
            "parameters": {"angle_deg": 71, "height_mm": 13},
            "options": {"direction": -1},
        },
    ),
)
def CheckRefused(TmpPath: FilePath, CaseValue: object) -> None:
    Process = RunProgress(TmpPath, CaseValue)
    assert Process.returncode != 0
    assert "ValueError" in Process.stderr
    assert not Process.stdout.strip()
