# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import pi


def ExpectedFixedFillet(case):
    method=case["options"]["program"]["operation"]["method"]
    k=(5/6-pi/4)/(1-pi/4)
    if method=="asymmetric":
        removed=8*(1-pi/4)*10; center=[40-2*k,20-4*k,5]
    elif method=="face":
        removed=4*(1-pi/4)*40; center=[20,20-2*k,10-2*k]
    elif method=="full-round":
        area=50-12.5*pi; removed=area*20
        center=[(50*37.5-12.5*pi*(35+20/(3*pi)))/area,10,5]
    else:
        raise ValueError("unsupported fixed fillet")
    volume=8000-removed
    return {"body_count":1,"volume_mm3":volume,
            "center_of_mass_mm":[(8000*base-removed*c)/volume for base,c in zip([20,10,5],center)],
            "bounds_mm":[[0,0,0],[40,20,10]],"semantic":{"operation_kind":"fixed_fillet","method":method}}
