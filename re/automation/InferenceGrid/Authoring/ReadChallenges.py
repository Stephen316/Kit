# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

from ResearchRules import Load, Require, Clean, ReadBytes, digest, Index, ROOT
from RetainedCycle import Publish, Pin


def CompareSwitch(report, archive, fields):
    measurements = report["measurements"]
    Require(measurements["configured_case"] == report["case"] and not measurements["errors"]
            and measurements["authoring_process_id"] != measurements["reopen_process_id"],
            "missing independent switch reopen")
    name = archive["file"]
    saved, = [s for s in measurements["saves"] if s["file"] == name]
    reopened = measurements["observations"]["reopened_files"][name]
    Require(saved["sha256"] == archive["sha256"] and not saved["save_errors"]
            and not reopened["open_status"]["errors"] and fields, "invalid reopened switch archive")
    for key, value in fields.items():
        field, owner = key.split("@")
        feature, = [f for f in reopened["feature_tree"] if f["name"] == owner]
        Require(not feature["suppressed"] and not feature["warning"] and not feature["error_code"]
                and type(value) is bool and feature["operation"][field] is value,
                "independent switch mismatch: " + key)


def Read(config, directory, output, runner):
    revision = Pin(ROOT)
    Clean(ROOT, revision)
    settings = Load(config)
    Clean(runner, settings["revision"])
    registry = Index(settings, config.parent)
    index = Path(settings["output"]) / "Rules.json"
    Require(registry == Load(index), "stale registry")
    results = []
    for path in sorted(directory.glob("*/Report.json")):
        try:
            report = Load(path)
            recipe = report["case"]["recipe"]
            build = report["measurements"]["exact_application_build"]
            Require(report["application"] == "solidworks" and report["verification_mode"] == "fresh_process"
                    and report["archives"] and path.resolve().is_relative_to(directory), "invalid report")
            keys = [key for key in (recipe, "switch/" + recipe) if key in registry["rules"]]
            Require(keys, "no registered projection")
            for archive in report["archives"]:
                for key in keys:
                    row = dict(report=str(path), evidence=digest(report), key=key, status="held")
                    results.append(row)
                    try:
                        source = Path(archive["path"]).resolve(strict=True)
                        Require(source.is_relative_to(path.parent.resolve()) and source.suffix.lower()==".sldprt"
                                and not archive["save_errors"] and not archive["save_warnings"]
                                and sha256(ReadBytes(source)).hexdigest()==archive["sha256"], "invalid archive")
                        row["source"] = archive["sha256"]
                        raw = subprocess.check_output([sys.executable, "-B", runner / "re/automation/InferenceGrid/Authoring/ResearchRules.py",
                            config, key, source, build], cwd=runner, timeout=180, stderr=subprocess.PIPE)
                        value = json.loads(raw)
                        Require(value["source"]==archive["sha256"]==sha256(ReadBytes(source)).hexdigest()
                                and value["rule"]==registry["rules"][key]["rule"] and Load(path)==report,
                                "changed evidence")
                        if key.startswith("switch/"):
                            CompareSwitch(report, archive, value["fields"])
                            row["native_compared"] = True
                        row.update(status="projected", projection=value)
                    except (OSError, KeyError, TypeError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
                        row["reason"] = str(error)[:250]
        except (OSError, KeyError, TypeError, ValueError, RuntimeError) as error:
            results.append(dict(report=str(path), status="held", reason=str(error)[:250]))
    Require(results and settings==Load(config) and registry==Load(index)==Index(settings,config.parent),
            "empty batch or changed registry")
    Clean(runner, settings["revision"])
    Clean(ROOT, revision)
    output.mkdir(exist_ok=False)
    Publish(output/"Readback.json", dict(registry=digest(registry), revision=revision, runner=settings["revision"],
            results=results, native_acceptance="not_established"))
    return 3 if any(row["status"]=="held" for row in results) else 0


if __name__=="__main__":
    config, directory, output, runner = map(Path, sys.argv[1:])
    sys.exit(Read(config.resolve(strict=True), directory.resolve(strict=True), output, runner.resolve(strict=True)))
