# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import pi,cos,sin


def ExpectedPattern(case):
    op=case["options"]["program"]["operation"]; method=op["method"]
    count=2 if method=="mirror" else int(op["count"])
    if method=="mirror":
        centers=[[5,10],[35,10]]; v=45*pi; volume=8000+2*v
        center=[20,10,(8000*5+2*v*12.5)/volume]
        bounds=[[0,0,0],[40,20,15]]; radius=3
    elif method=="linear":
        centers=[[5+15*i,10] for i in range(count)]; v=45*pi; volume=8000+count*v
        center=[(8000*20+v*sum(p[0] for p in centers))/volume,10,(8000*5+v*count*12.5)/volume]
        bounds=[[0,0,0],[40,20,15]]; radius=3
    elif method=="circular":
        centers=[[6*cos(2*pi*i/count),6*sin(2*pi*i/count)] for i in range(count)]; v=40*pi; volume=1000*pi-count*v
        center=[-v*sum(p[i] for p in centers)/volume for i in (0,1)]+[5]
        bounds=[[-10,-10,0],[10,10,10]]; radius=2
    else: raise ValueError("unsupported pattern")
    return {"body_count":1,"volume_mm3":volume,"center_of_mass_mm":center,"bounds_mm":bounds,
            "instance_centers_mm":centers,"instance_radius_mm":radius,
            "semantic":{"operation_kind":"feature_pattern","method":method}}
