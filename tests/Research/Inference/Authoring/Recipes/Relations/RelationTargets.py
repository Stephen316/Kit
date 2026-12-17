# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

# written relation scopes remain independent of the executable registry
KRelationTargets: dict[str, str] = {
    "rel-coincident": "family:sketchrelations:coincident-relation",
    "rel-horizontal": "family:sketchrelations:horizontal-relation",
    "rel-vertical": "family:sketchrelations:vertical-relation",
    "rel-parallel": "family:sketchrelations:parallel-relation",
    "rel-perpendicular": "family:sketchrelations:perpendicular-relation",
    "rel-tangent": "family:sketchrelations:tangent-relation",
    "rel-concentric": "family:sketchrelations:concentric-relation",
    "rel-equal": "family:sketchrelations:equal-relation",
    "rel-collinear": "family:sketchrelations:collinear-relation",
    "rel-midpoint": "family:sketchrelations:midpoint-relation",
    "rel-symmetric": "family:sketchrelations:symmetric-relation",
    "rel-fixed": "family:sketchrelations:fixed-relation",
    "rel-pierce": "family:sketchrelations:pierce-relation",
    "rel-normal": "family:sketchrelations:normal-relation",
    "rel-equal-curvature": "family:sketchrelations:equal-curvature-relation",
    "rel-along-axis": "family:sketchrelations:along-axis-relation",
}
