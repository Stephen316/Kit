# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

def ExpectedFixedChamfer(case):
    method=case["options"]["program"]["operation"]["method"]
    distance=case["parameters"].get("distance_mm",2)
    removed,center={"distance-distance":(30,[40-2/3,19,5]), "vertex":(8/6,[39.5,19.5,9.5]),
                    "offset-face":(5*distance**2,[40-distance/3,20-distance/3,5]), "face-face":(20*distance**2,[20,20-distance/3,10-distance/3])}[method]
    volume=8000-removed
    return {"body_count":1,"volume_mm3":volume,
            "center_of_mass_mm":[(8000*base-removed*c)/volume for base,c in zip([20,10,5],center)],
            "bounds_mm":[[0,0,0],[40,20,10]],"semantic":{"operation_kind":"fixed_chamfer","method":method}}
