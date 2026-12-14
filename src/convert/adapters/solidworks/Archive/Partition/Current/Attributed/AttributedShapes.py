# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Parashell, Odin Glynn-Martin
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from types import MappingProxyType

from convert.adapters.solidworks.Archive.Partition.KernelShapes import KKernelShapes

# attributed solid ownership retains its bounded roster within the shared wire grammar
KAttributedShapes = MappingProxyType(
    {
        **{
            KindValue: KKernelShapes[KindValue]
            for KindValue in (
                12,
                13,
                14,
                15,
                16,
                17,
                18,
                19,
                29,
                30,
                50,
                70,
                74,
                79,
                80,
                81,
                82,
                83,
                98,
                101,
                133,
                141,
            )
        },
    }
)


# abstract pointer classes admit only targets witnessed in the attributed boundary
KAttributedTargets = MappingProxyType(
    {
        1001: frozenset((81,)),
        1003: frozenset((30, 133)),
        1006: frozenset((50,)),
        1007: frozenset((14,)),
        1008: frozenset((30, 133)),
        1010: frozenset((12, 16)),
        1011: frozenset((18,)),
        1012: frozenset((74,)),
        1013: frozenset((12,)),
        1015: frozenset((12, 14, 15, 16, 18)),
        1018: frozenset((82, 83, 98)),
        1019: frozenset((81,)),
        1029: frozenset((12,)),
        1040: frozenset((101,)),
    }
)
