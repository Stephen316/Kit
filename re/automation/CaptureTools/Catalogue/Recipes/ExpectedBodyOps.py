# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

def ExpectedBodyOps(case):
    method=case["options"]["program"]["operation"]["method"]
    if method=="split":
        return {"body_count":2,"volume_mm3":8000,"center_of_mass_mm":[20,10,5],"bounds_mm":[[0,0,0],[40,20,10]],"semantic":{"operation_kind":"body_operation","method":"split"}}
    if method=="delete":
        return {"body_count":1,"volume_mm3":8000,"center_of_mass_mm":[20,10,5],"bounds_mm":[[0,0,0],[40,20,10]],"semantic":{"operation_kind":"body_operation","method":"delete"}}
    if method=="copy":
        return {"body_count":2,"volume_mm3":16000,"center_of_mass_mm":[20,25,5],"bounds_mm":[[0,0,0],[40,50,10]],"semantic":{"operation_kind":"body_operation","method":"copy"}}
    raise ValueError("unsupported body operation")
