# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

# the saved information schema retains every fixed native slot
KInfoNamesFirst = (
    "SW-File Name",
    "SW-BOM Part Number",
    "SW-Folder Name",
    "SW-Short Date",
    "SW-Long Date",
    "SW-Configuration Name",
    "SW-Author",
    "SW-Keywords",
    "SW-Comments",
    "SW-Title",
    "SW-Subject",
    "SW-Created Date",
    "SW-Last Saved Date",
    "SW-Last Saved By",
    "SW-File Title",
    "V_WorldOrientation",
    "SW-HasDesignTable",
    "IsCPReArchEnabled",
    "SW_UnitSystem",
    "SW_UnitsLinear",
    "SW_UnitsLinearDecimalDisplay",
    "SW_UnitsLinearDecimalPlaces",
    "SW_UnitsLinearFractionDenominator",
    "SW_UnitsDualLinear",
)

# the saved information schema retains every fixed native slot
KInfoNamesLast = (
    "SW_UnitsTimeUnits",
    "SW_UnitsPowerUnits",
    "SW_UnitsEnergyUnits",
    "SW_UnitsDualLinearDecimalDisplay",
    "SW_UnitsDualLinearDecimalPlaces",
    "SW_UnitsDualLinearFractionDenominator",
    "SW_UnitsAngular",
    "SW_UnitsAngularDecimalPlaces",
    "SW_UnitsMassPropLength",
    "SW_UnitsMassPropDecimalPlaces",
    "SW_UnitsMassPropMass",
    "SW_UnitsMassPropVolume",
    "SW_UnitsTimeDecimalPlaces",
    "SW_UnitsForce",
    "SW_UnitsForceDecimalPlaces",
    "SW_UnitsPowerDecimalPlaces",
    "SW_UnitsEnergyDecimalPlaces",
    "SW_UnitsDecimalRounding",
    "SW_UnitsLinearFeetAndInchesFormat",
    "SW_UnitsLinearRoundToNearestFraction",
    "SW_UnitsDualLinearRoundToNearestFraction",
    "SW_UnitsDualLinearFeetAndInchesFormat",
    "Component Type",
)

# both parts form the complete documented native field order
KInfoNames = KInfoNamesFirst + KInfoNamesLast

# the saved information schema retains every fixed native slot
KDictionaryOrderFirst = (
    49,
    20,
    9,
    4,
    11,
    8,
    14,
    3,
    17,
    5,
    19,
    10,
    16,
    15,
    7,
    6,
    13,
    12,
    33,
    34,
    44,
    26,
    30,
    31,
)

# the saved information schema retains every fixed native slot
KDictionaryOrderLast = (
    48,
    32,
    47,
    43,
    29,
    40,
    41,
    22,
    23,
    24,
    45,
    25,
    46,
    36,
    35,
    37,
    38,
    42,
    28,
    39,
    27,
    21,
    18,
)

# both parts form the complete documented native field order
KDictionaryOrder = KDictionaryOrderFirst + KDictionaryOrderLast
