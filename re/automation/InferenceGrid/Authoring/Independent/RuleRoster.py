# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from pathlib import Path

from CycleContext import Load
from OperationFields import Require


# a stable omission must not pass merely because every save omits the same field
def RuleRoster(settings, registry):
    fields = {}
    for slot, item in registry["rules"].items():
        worker = item["worker"]
        entry = Load(Path(settings["workers"][worker]["receipts"]) / "Enabled.json")[
            slot.removeprefix("switch/")]
        if worker == "precision":
            rule = entry["candidate"]["plan"]
        elif worker == "collision":
            rule = entry["rule"]["plan"]
        else:
            rule = entry["rule"]
        key = "code" if worker == "resolved" else "rules" if worker == "switches" else "bindings"
        fields[slot] = sorted(rule[key])
        Require(fields[slot], "empty registered field roster")
    return fields
