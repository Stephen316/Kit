# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.


def ExpectedCombine(case):
    method = case["options"]["program"]["operation"]["method"]
    left, right = {"add": (0, 60), "subtract": (0, 20), "common": (20, 40)}[method]
    return {"body_count": 1, "volume_mm3": (right-left)*20*10,
            "center_of_mass_mm": [(left+right)/2, 10, 5],
            "bounds_mm": [[left,0,0],[right,20,10]],
            "semantic": {"operation_kind": "combine", "method": method}}
