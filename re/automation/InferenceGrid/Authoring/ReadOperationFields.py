# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from OperationFields import Decode, Inputs, Require
from RetainedCycle import Clean, ReadBytes
from Records import digest


def Project(config, source, recipe, build, repair):
    settings = json.loads(ReadBytes(config))
    output = Path(settings["output"])
    reader = Path(settings["reader"])
    progress = json.loads(ReadBytes(output / "Progress.json"))
    Require(progress["pins"] == settings["pins"] and progress["status"] in ("applying", "drained")
            and re.fullmatch("[0-9a-f]{64}", progress["epoch"]), "inactive operation cycle")
    folder = output / progress["epoch"]
    active = json.loads(ReadBytes(folder / "Active.json"))
    if repair:
        Require(recipe == "fillet-constant" and re.fullmatch("[0-9a-f]{40}", repair)
                and recipe not in active, "unexpected repair")
        outcome = json.loads(ReadBytes(folder / ("Radius-" + repair) / "Result.json"))
        Require(outcome["status"] == "active" and outcome["repair"] == repair
                and outcome["rule"] == digest(outcome["plan"]), "unverified repair")
        plan = outcome["plan"]
    else:
        plan = active[recipe]
    Require(plan["pins"] == progress["pins"] and plan["recipe"] == recipe, "stale operation binding")
    Clean(reader, settings["pins"]["reader"])
    sys.path.insert(0, str(reader / "src"))
    import convert
    Require(Path(convert.__file__).resolve().is_relative_to(reader / "src"), "unexpected reader")
    raw = ReadBytes(source)
    row = Inputs(raw, bool(repair))
    Require(row == Inputs(raw, bool(repair)), "unstable operation read")
    fields = Decode(plan, dict(row, build=build))
    if repair:
        Require(set(outcome["mirror_deltas"]) <= set(fields["radius_m"]["mirror_deltas"]), "copy layout differs")
    Clean(reader, settings["pins"]["reader"])
    return dict(recipe=recipe, fields=fields, source=sha256(raw).hexdigest(),
                rule=digest(plan), owner=row["owner"], native_acceptance="not_established")


if __name__ == "__main__":
    parser = ArgumentParser(allow_abbrev=False)
    parser.add_argument("config", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("--recipe", required=True)
    parser.add_argument("--build", required=True)
    parser.add_argument("--repair")
    args = parser.parse_args()
    print(json.dumps(Project(args.config, args.source, args.recipe, args.build, args.repair), allow_nan=False))
