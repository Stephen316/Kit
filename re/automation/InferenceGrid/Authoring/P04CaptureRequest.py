# SPDX-License-Identifier: MIT
"""Validate a paired cut capture request without taking capture ownership."""
import math
import re


FEATURE = "family:extrude:cut-extrude"
BLIND_BASELINE = {"basis": "XY", "direction": 1, "termination": "blind"}
DIMENSIONS = ("width_mm", "height_mm", "depth_mm")


def Sha256(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def ValidateP04Request(request):
    if not isinstance(request, dict) or not {"case", "discriminator", "snapshot"} <= request.keys():
        raise ValueError("P04 capture requires a case, discriminator and guard snapshot")
    evidence = request["discriminator"]
    if not isinstance(evidence, str) or not evidence.strip() or len(evidence) > 1024:
        raise ValueError("P04 capture requires a bounded experimental discriminator")
    if not Sha256(request["snapshot"]):
        raise ValueError("P04 capture guard snapshot requires a SHA-256 pin")
    if request.get("feature", FEATURE) != FEATURE:
        raise ValueError("P04 capture recipe and feature disagree")

    case = request["case"]
    if not isinstance(case, dict) or set(case) != {"recipe", "parameters", "options"} or case["recipe"] != "P04":
        raise ValueError("P04 capture requires the paired cut recipe and explicit options")
    options = case["options"]
    if options != BLIND_BASELINE or type(options["direction"]) is not int:
        raise ValueError("P04 capture requires an XY forward blind baseline")
    parameters = case["parameters"]
    required = {*DIMENSIONS, *("cut_" + key for key in DIMENSIONS)}
    if not isinstance(parameters, dict) or parameters.keys() != required:
        raise ValueError("P04 capture requires all six explicit driving dimensions")
    try:
        if any(type(value) not in (int, float) or not math.isfinite(value) or value <= 0
               for value in parameters.values()):
            raise ValueError("P04 capture requires finite positive driving dimensions")
    except OverflowError as error:
        raise ValueError("P04 driving dimensions exceed the numeric range") from error
    if any(parameters["cut_" + key] >= parameters[key] for key in DIMENSIONS):
        raise ValueError("P04 cut must remain strictly inside the parent dimensions")
    return case, FEATURE


def BuildP04Request(proposal, snapshot):
    from InferenceGrid.Authoring.ReadCases import MakeCase

    pin = proposal["capture_plan_digest"]
    if not Sha256(pin) or proposal["mode"] != "discovery":
        raise ValueError("P04 capture requires a compiled discovery proposal")
    override = proposal["override"]
    if override["application"] != "solidworks" or override["feature"] != FEATURE:
        raise ValueError("P04 proposal application or feature changed")
    selection = proposal["selection"]
    selected = selection["case"]
    case = {key: value for key, value in selected.items() if key != "id"}
    request = dict(
        case=case, feature=FEATURE, snapshot=snapshot,
        discriminator="Check blind depth and the through-all termination variant for P04 plan " + pin,
    )
    ValidateP04Request(request)
    replayed = MakeCase("solidworks", FEATURE, override, "discovery", Required=True)
    if replayed != selection or proposal["identity"] != "solidworks:" + replayed["case"]["id"]:
        raise ValueError("P04 proposal differs from its compiled selection")
    return request
