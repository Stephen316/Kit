# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import pi


# independent cylindrical removal separates written hole semantics from a successful native call

def ExpectedHole(Program):
    Operation = Program["operation"]
    Height = Program["seed"]["height_mm"]
    Depth = Height if Operation["end"]["kind"] == "through_all" else Operation["end"]["depth1_mm"]
    Removed = pi * Operation["diameter_mm"] ** 2 * Depth / 4
    Volume = 800 * Height - Removed
    return {
        "body_count": 1,
        "volume_mm3": Volume,
        "center_of_mass_mm": [(16000 * Height - Removed * 10) / Volume, 10.0, (400 * Height * Height - Removed * (Height - Depth / 2)) / Volume],
        "bounds_mm": [[0.0, 0.0, 0.0], [40.0, 20.0, Height]],
    }
