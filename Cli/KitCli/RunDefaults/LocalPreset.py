# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Parashell, Odin Glynn-Martin
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from pathlib import Path as FilePath

from KitCli.RunDefaults.FindCheckout import FindCheckout
from KitCli.RunDefaults.RunPreset import RunPreset


# bundled catalogues let an unconfigured developer start the existing deterministic workflow directly
def LocalPreset(FormatName: str) -> RunPreset:
    RootPath = FindCheckout()
    Catalogue = RootPath / (
        "re/solidworks/PlannerCatalog/Sources/FeaturePlan.json"
        if FormatName == "solidworks"
        else "re/Fusion/PlannerCatalog/Data/Catalog.sqlite"
    )
    if not Catalogue.is_file():
        raise ValueError("The selected checkout lacks its format catalogue")
    return RunPreset(
        str(RootPath),
        str(FilePath.home() / ".kit/Runs"),
        {"--catalogue": str(Catalogue)},
    )
