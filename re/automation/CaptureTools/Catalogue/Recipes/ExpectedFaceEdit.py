# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import pi, tan


def ExpectedFaceEdit(case):
    op=case["options"]["program"]["operation"]
    if op["method"]=="rotate":
        t=tan(pi/36); wedge=1000*t; volume=8000+wedge
        return {"body_count":1,"volume_mm3":volume,"center_of_mass_mm":[(160000+wedge*(40+10*t/3))/volume,10,(40000+wedge*20/3)/volume],
                "bounds_mm":[[0,0,0],[40+10*t,20,10]],"semantic":{"operation_kind":"face_edit","method":"rotate"}}
    value=op["value_mm"]
    width,height=(40+value,10) if op["method"]=="translate" else (40,10+value)
    return {"body_count":1,"volume_mm3":width*20*height,"center_of_mass_mm":[width/2,10,height/2],
            "bounds_mm":[[0,0,0],[width,20,height]],"semantic":{"operation_kind":"face_edit","method":op["method"]}}
