# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from contextlib import closing
import math
from pathlib import Path
import sqlite3
import sys
import time
from zipfile import BadZipFile

from CycleContext import Context, Load
from OperationFields import Require, Retained
from ReplayRetained import SourceKey
from RetainedCycle import Publish
from Records import digest


def Read(source):
    from convert import open_document
    doc = open_document(source, source_format="solidworks.sldprt", strict=True,
                        include_brep=False, include_tessellation=False)
    result = {}
    for parameter in doc.parameters:
        if parameter.role.value != "driving" or not parameter.name.endswith("_mm"):
            continue
        owner, = [f for f in doc.feature_timeline if f.id == parameter.owner_id]
        scalar, = parameter.provenance.spans
        value = parameter.attributes.get("native_value")
        Require(parameter.attributes.get("native_unit") == "m" and type(value) in (float,int)
                and value > 0 and math.isfinite(value) and scalar.length == 8
                and scalar.record_kind in ("dimension-scalar", "sketch-diameter-scalar")
                and parameter.attributes.get("native_role") in ("native", "driving"), "unowned length")
        key = parameter.name + "@" + owner.name
        Require(key not in result, "duplicate dimension")
        result[key] = dict(value=value, kind=scalar.record_kind, offset=scalar.offset, stream=scalar.stream)
    Require(result, "no owned length")
    return result


def Compare(source, reopened):
    truth = {}
    for feature in reopened["feature_tree"]:
        for dim in feature["dimensions"]:
            if not dim["name"].endswith("_mm"):
                continue
            key = dim["name"] + "@" + feature["name"]
            Require(not feature["suppressed"] and not feature["error_code"] and not feature["warning"]
                    and key not in truth and dim["full_name"].startswith(key + "@"), "ambiguous native owner")
            truth[key] = dim["system_value"]
    fields = Read(source)
    Require(fields == Read(source), "unstable driving length")
    for key, item in fields.items():
        Require(math.isclose(item["value"], truth[key], rel_tol=1e-11, abs_tol=1e-13),
                "independent dimension mismatch")
    return dict(fields=fields)


def Run(ctx):
    ctx.sdk()
    directory = ctx.folder
    with closing(sqlite3.connect(directory / "Owner.sqlite3", timeout=0)) as owner:
        owner.execute("BEGIN EXCLUSIVE")
        recipes = {key:ctx.recipes[key] for key in ("P01","P02","P03","P04") if ctx.recipes[key]}
        status = dict(status="applying", cases={}, held={}, files=0, measurements=0,
                      pins=ctx.config["pins"], native_acceptance="not_established")
        seen = set()
        for i in range(max(map(len, recipes.values()), default=0)):
            for key, rows in recipes.items():
                if i >= len(rows) or key in status["held"]:
                    continue
                ctx.check()
                row = rows[i]
                identity = list(SourceKey(row))
                receipt = directory / (digest(identity) + ".json")
                try:
                    if not receipt.exists():
                        trial = Retained(row, observer=Compare)
                        ctx.check()
                        Publish(receipt, dict(identity=identity, results=trial))
                    record = Load(receipt)
                    Require(record["identity"] == identity and len(record["results"]) >= 3, "changed trial")
                    results = record["results"]
                    checkpoint, = {item["checkpoint"] for item in results}
                    Require(checkpoint not in seen, "repeated trial")
                    seen.add(checkpoint)
                    common = set.intersection(*(set(item["fields"]) for item in results))
                    Require(any(len({item["fields"][k]["value"] for item in results}) > 1 for k in common),
                            "no common changing dimension")
                    status["files"] += len(results)
                    status["measurements"] += sum(len(item["fields"]) for item in results)
                    status["cases"][key] = i+1
                except (KeyError, ValueError, TypeError, AttributeError, BadZipFile) as exc:
                    status["held"][key] = dict(source=identity, reason=str(exc))
                status.update(current=key, updated=time.time())
                Publish(directory / "Progress.json", status)
        status.update(status="drained", current=None, updated=time.time())
        Publish(directory / "Progress.json", status)


if __name__ == "__main__":
    Run(Context(Path(sys.argv[1])))
