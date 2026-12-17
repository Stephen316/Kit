# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from hashlib import sha256
from functools import lru_cache
import json
import math

from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from OperationFields import Require, Retained
from ReplayRetained import SourceKey
from Records import digest


# normalized inputs prevent metadata changes from manufacturing unseen cases
def CaseToken(case):
    return NormalizedToken(json.dumps({k: v for k, v in case.items() if k != "id"}, sort_keys=True,
                                      allow_nan=False))


def ControlTokens(case):
    tokens = {CaseToken(case)}
    source = {k:v for k,v in case.items() if k != "id"}
    options = {k:v for k,v in source.get("options", {}).items() if k != "program"}
    stored = source.get("options", {}).get("program", {})
    compiled = ValidateSolid(dict(source, options=options))["options"].get("program", {})
    for program in (stored, compiled):
        for state in [*program.get("edits", []), *program.get("variants", [])]:
            tokens.add(CaseToken(dict(recipe=case["recipe"], parameters=state["parameters"],
                                      options=state.get("options", options))))
    return tokens


# repeated cohort plans share inputs but must still use the same validated normalization
@lru_cache(maxsize=16384)
def NormalizedToken(serialized):
    case = json.loads(serialized)
    if isinstance(case.get("options"), dict):
        case["options"].pop("program", None)
    normalized = ValidateSolid(case)
    normalized.get("options", {}).pop("program", None)
    normalized = json.loads(json.dumps(normalized), parse_float=lambda value: (
        int(float(value)) if float(value).is_integer() else float(value)))
    return "case:" + digest(normalized)


# native observations must remain independent of any learned projection
def Observe(raw, reopened):
    Require(reopened["open_status"] == {"errors": 0, "warnings": 0}
            and reopened["body_count"] > 0 and reopened["feature_tree"], "unhealthy native reopen")
    for feature in reopened["feature_tree"]:
        Require(not feature.get("error_code") and not feature.get("warning"), "native feature failed")
    return dict(raw=raw, native=reopened)


# accepted controller objects bind measurements and archives before validation
def CaseEvidence(row):
    return BindSamples(row,Retained(row, observer=Observe))


def BindSamples(row,samples):
    from convert.adapters.solidworks import SldprtArchive
    Require(len(samples) >= 3, "missing baseline and edited saves")
    checkpoints = {s["checkpoint"] for s in samples}
    Require(len(checkpoints) == 1 and len({s["source"] for s in samples}) == len(samples),
            "duplicate or mixed native evidence")
    tokens = {*ControlTokens(row[2]["case"]), "source:" + digest(list(SourceKey(row))),
              *("checkpoint:" + p for p in checkpoints)}
    for sample in samples:
        tokens.add("archive:" + sample["source"])
        streams = SldprtArchive.from_bytes(sample["raw"]).streams
        data = streams["Contents/Config-0-ResolvedFeatures"]
        Require(data, "missing resolved feature stream")
        tokens.add("resolved:" + sha256(data).hexdigest())
    return dict(case=row[2]["case"], source=list(SourceKey(row)), samples=samples, tokens=sorted(tokens))


# comparisons use reopened semantic owners rather than authored parameter guesses
def CompareNative(worker, fields, native):
    Require(isinstance(fields, dict) and fields, "empty learned projection")
    compared = {}
    for key, projected in fields.items():
        if worker == "switches":
            field, owner = key.split("@")
            value = projected
            Require(type(value) is bool, "invalid switch projection")
        else:
            Require(isinstance(projected, dict) and "value" in projected, "invalid scalar projection")
            field = projected.get("field", key)
            owner = key.split("@", 1)[1] if worker == "resolved" else "RecipeFeature"
            value = projected["value"]
            Require(type(value) in (int, float) and math.isfinite(value)
                    and projected["unit"] in ("m", "rad", "1"), "invalid projected scalar")
        feature, = [f for f in native["feature_tree"] if f["name"] == owner]
        Require(not feature["suppressed"] and not feature["error_code"], "inactive semantic owner")
        operation = feature["operation"]
        if field == "translation_x_m":
            expected = operation["translation_m"][0]
        else:
            expected = operation[field]
        if type(value) is bool:
            Require(expected is value, "independent switch mismatch")
        else:
            Require(type(expected) in (int, float) and math.isfinite(expected)
                    and math.isclose(value, expected, rel_tol=1e-11, abs_tol=1e-13),
                    "independent scalar mismatch")
            Require(projected["unit"] == ("m" if field.endswith("_m") else
                    "rad" if field.endswith("_rad") else "1"), "native unit mismatch")
            if worker == "resolved":
                parameter = key.split("@", 1)[0]
                dimension, = [d for d in feature["dimensions"] if d["name"] == parameter]
                Require(math.isclose(value, dimension["system_value"], rel_tol=1e-11, abs_tol=1e-13),
                        "independent dimension mismatch")
        compared[key] = value
    return compared
