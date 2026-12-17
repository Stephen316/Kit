# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import json
from pathlib import Path
import sys

from OperationFields import Examples, Inputs, Require, Verify
from RetainedCycle import Clean, ReadBytes, ROOT


def Check(config):
    settings = json.loads(ReadBytes(config))
    reader = Path(settings["reader"]).resolve(strict=True)
    output = Path(settings["output"]).resolve(strict=True)
    progress = json.loads(ReadBytes(output / "Progress.json"))
    Require(progress["pins"] == settings["pins"], "unexpected cycle")
    Clean(reader, settings["pins"]["reader"])
    sys.path.insert(0, str(reader / "src"))
    from convert.adapters.solidworks.Container.Container import BuildSldprt, SldprtArchive
    from Records import digest

    report = json.loads(ReadBytes(output / "CrossedProfile/Report.json"))
    folder = output / progress["epoch"]
    receipt = json.loads(ReadBytes(folder / "revolve-two-direction.json"))
    plan = receipt["plan"]
    Require(plan["pins"] == progress["pins"], "stale rule")
    files = {f["file"]:ReadBytes(Path(f["path"])) for f in report["archives"]}
    rows = Examples(report["measurements"], files, digest(report))
    results = Verify(plan, rows)
    Require(results == receipt["measurements"][-len(rows):], "replay differs from receipt")
    first = rows[0]
    scalar = first["values"]["D1"]
    raw = files[first["file"]]
    streams = SldprtArchive.from_bytes(raw).streams
    data = bytearray(streams[scalar["stream"]])
    data[scalar["offset"] + scalar["mirror_delta"]] ^= 1
    streams[scalar["stream"]] = bytes(data)
    broken = Inputs(BuildSldprt(streams, Template=raw))
    Require("D1" not in broken["values"] and "D2" in broken["values"], "mirror control failed")
    try:
        Verify(dict(plan, bindings={"angle1_rad":"D2", "angle2_rad":"D1"}), rows)
    except ValueError as exc:
        Require("independent operation mismatch" in str(exc), "wrong rejection")
    else:
        raise ValueError("swapped operands passed")
    print(json.dumps(dict(files=len(rows), swapped="rejected", damaged_copy="rejected")))


if __name__ == "__main__":
    Check(Path(sys.argv[1]))
