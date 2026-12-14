# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Parashell, Odin Glynn-Martin
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from types import MappingProxyType

from convert.adapters.solidworks.Archive.Partition.MakeXmtShape import MakeXmtShape

# traced trim and geometric owners must use one shared wire declaration
KCarrierShapes = MappingProxyType(
    {
        133: MakeXmtShape(
            "TRIMMED_CURVE",
            "node_id:d attributes_features:p1019 owner:p1010 next:p1008 previous:p1008 geometric_owner:p141 sense:c basis_curve:p1008 point_1:v point_2:v parm_1:f parm_2:f",
        ),
        141: MakeXmtShape(
            "GEOMETRIC_OWNER",
            "owner:p1003 next:p141 previous:p141 shared_geometry:p1003",
        ),
    }
)
