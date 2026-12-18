# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import isclose, isfinite
from re import fullmatch


def Require(condition, detail):
    if not condition:
        raise ValueError("SOLIDWORKS document observation refused: " + detail)


def Compare(actual, expected, path):
    if (
        isinstance(expected, dict)
        and "document_kind" in expected
        and isinstance(actual, dict)
        and "label" in actual
    ):
        Require(
            isinstance(actual["label"], str) and actual["label"].strip(),
            "reading label",
        )
        actual = {k: v for k, v in actual.items() if k != "label"}
    if isinstance(expected, dict):
        Require(isinstance(actual, dict) and actual.keys() == expected.keys(), path)
        for key in expected:
            Compare(actual[key], expected[key], path + "." + key)
    elif isinstance(expected, list):
        Require(isinstance(actual, list) and len(actual) == len(expected), path)
        for i, pair in enumerate(zip(actual, expected, strict=True)):
            Compare(*pair, f"{path}[{i}]")
    elif type(expected) in (float, int):
        Require(
            type(actual) in (float, int)
            and isfinite(actual)
            and isclose(actual, expected, rel_tol=0, abs_tol=1e-9),
            path,
        )
    else:
        Require(type(actual) == type(expected) and actual == expected, path)


def Reference(pins, parameter):
    identity = parameter["value"]
    rows = [
        row
        for row in pins
        if {k: row[k] for k in ("recipe", "case", "role", "kind")} == identity
    ]
    Require(
        len(rows) == 1 and fullmatch("[0-9a-f]{64}", rows[0]["sha256"]),
        "reference identity",
    )
    return rows[0]["sha256"]


def Expected(kind, pins, parameters, program):
    Require(program["document_kind"] == kind, "program kind")
    if kind == "assembly":
        return {
            "document_kind": kind,
            "components": [
                {
                    "parameter": component["parameter"],
                    "sha256": Reference(pins, parameters[component["parameter"]]),
                    "position_mm": component["position_mm"],
                    **({"fixed": True if component["parameter"]=="first_component" else parameters["fixed"]["value"]} if "fixed" in parameters else {}),
                }
                for component in program["components"]
            ],
        }
    Require(kind == "drawing", "unknown kind")
    source = Reference(pins, parameters[program["model_parameter"]])
    return {
        "document_kind": kind,
        "sheets": [
            {**sheet, "views": [{**view, "sha256": source} for view in sheet["views"]]}
            for sheet in program["sheets"]
        ],
    }


def CheckDocumentReads(case, observed):
    try:
        return CheckRoster(case, observed)
    except (KeyError, TypeError, IndexError, AttributeError, OverflowError) as error:
        raise ValueError("SOLIDWORKS document observation is malformed") from error


def CheckRoster(case, observed):
    kind = case["document_kind"]
    suffix = {"assembly": ".SLDASM", "drawing": ".SLDDRW"}[kind]
    prefix = case["recipe"] + "-solidworks-"
    pins = case["prerequisites"]
    program = case["options"]["program"]
    baseline = Expected(kind, pins, case["parameters"], program)
    configurations = {}

    def CheckReading(reading, target, phase):
        if kind == "assembly":
            rows = []
            for item in reading["components"]:
                row = dict(item)
                configuration = row.pop("configuration")
                Require(isinstance(configuration, str) and configuration.strip(), phase + " configuration")
                Require(configurations.setdefault(row["sha256"], configuration) == configuration,
                        phase + " changed configuration")
                Compare(row.pop("rotation"), [1,0,0,0,1,0,0,0,1], phase + " rotation")
                Compare(row.pop("scale"), 1, phase + " scale")
                rows.append(row)
            reading = dict(reading, components=rows)
        Compare(reading, target, phase)

    for name in ("baseline", "unchanged_rebuild"):
        CheckReading(observed[name], baseline, name)
    clean = {"errors": 0, "warnings": 0}
    Compare(observed["fresh_reopen"]["open_status"], clean, "baseline diagnostics")
    CheckReading(observed["fresh_reopen"]["measurements"], baseline, "baseline reopen")
    Require(observed["variants"] == program["variants"] == [], "unexpected variant")
    files = {prefix + "baseline-" + letter + suffix: baseline for letter in ("a", "b")}
    edits = {row["parameter"]: row for row in program["edits"]}
    Require(
        len(edits) == len(program["edits"]) and isinstance(observed["edits"], list),
        "edit roster",
    )
    for row in observed["edits"]:
        name = row["parameter"]
        Require(name in edits, "unexpected or repeated edit")
        edit = edits.pop(name)
        Compare(row["value"], edit["value"], "edit value")
        changed = Expected(kind, pins, edit["parameters"], edit["program"])
        Require(changed != baseline, "ineffective edit")
        CheckReading(row["edited"], changed, "edited " + name)
        CheckReading(row["restored"], baseline, "restored " + name)
        file = row["saved_file"]
        Require(
            file == prefix + "edit-" + name + "-changed" + suffix and file not in files,
            "edit file",
        )
        files[file] = changed
    Require(
        not edits and observed["reopened_files"].keys() == files.keys(),
        "incomplete reopen roster",
    )
    for file, target in files.items():
        reading = dict(observed["reopened_files"][file])
        Compare(reading.pop("open_status"), clean, file + " diagnostics")
        CheckReading(reading, target, file)
    if case["recipe"] in ("assembly-parallel-face-qualification", "assembly-coincident-face-qualification", "assembly-concentric-face-qualification", "assembly-perpendicular-face-qualification"):
        from CaptureTools.Catalogue.SolidWorks.CheckAssemblyMateIdentity import CheckAssemblyMateIdentity
        CheckAssemblyMateIdentity(case, observed, Reference)
    return set(files)
