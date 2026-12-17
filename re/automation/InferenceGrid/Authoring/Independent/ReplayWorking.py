# SPDX-License-Identifier: MIT
"""Replay frozen native experiments without issuing another capture."""
from hashlib import sha256
import json
from pathlib import Path
from CaseEvidence import CompareNative
from OperationFields import Examples, Require
from ProgressCapture import ValidReport
from QualifiedRead import CheckOwners
from Records import digest
from ReplayRetained import ReadBytes


def Replay(record, slot, db, rule, build, decode):
    worker = record["registry"]["rules"][slot]["worker"]
    results = {}
    for location, expected in sorted(record["pins"].items()):
        path = Path(location)
        if path.name != "Report.json":
            continue
        data = ReadBytes(path)
        Require(sha256(data).hexdigest() == expected, "changed experiment report")
        report = json.loads(data)
        if report.get("case", {}).get("recipe") != slot:
            continue
        measurements = report["measurements"]
        Require(measurements["exact_application_build"] == build, "different experiment build")
        ValidReport(report, path.parent, measurements["configured_case"])
        archives = {entry["file"]: ReadBytes(Path(entry["path"])) for entry in report["archives"]}
        Require(len(archives) == len(report["archives"]) >= 3, "incomplete experiment saves")

        def Observe(raw, native):
            source = sha256(raw).hexdigest()
            CheckOwners(db, worker, [("training", ["archive:" + source])])
            fields = decode(rule, raw, build)
            CompareNative(worker, fields, native)
            return dict(fields=fields, native=digest(native))

        rows = Examples(measurements, archives, digest(report), observer=Observe)
        for row in rows:
            key = row["source"]
            Require(key not in results, "ambiguous experiment source")
            results[key] = dict(report=expected, checkpoint=row["checkpoint"], native=row["native"],
                                fields=row["fields"], build=row["build"], archive=key)
        Require(ReadBytes(path) == data, "experiment changed during replay")
    return results
