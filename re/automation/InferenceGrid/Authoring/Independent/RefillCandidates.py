# SPDX-License-Identifier: MIT
from copy import deepcopy
from decimal import Decimal
from math import frexp, isfinite, ldexp

from CaseEvidence import CaseToken, ControlTokens
from InferenceGrid.Authoring.ReadCases import MakeCase
from CaptureTools.Catalogue.Recipes.RecipeRegistry import KRecipeBuilders
from CaptureTools.Catalogue.Recipes.RecipeEdits import RecipeEdits
from Records import digest


# exact decimal coefficients and divisors avoid rounding inside Decimal.ToDouble
def RoundtripControl(value):
    if not isfinite(value):
        return False
    decimal = Decimal.from_float(value)
    if decimal != Decimal(str(value)):
        return False
    _, digits, exponent = decimal.as_tuple()
    coefficient = int("".join(map(str, digits)))
    return coefficient <= 2**53 and 10**abs(exponent) <= 2**53


# a fixed finite pool cannot fund endless replacements after a failed capture
def RefillCandidates(entry, mode, baseline):
    original = entry["selection"]["case"]
    recipe = original["recipe"]
    if recipe not in KRecipeBuilders:
        return
    options = {k: v for k, v in original["options"].items() if k != "program"}
    for index in range(16):
        parameters = {}
        for key, value in original["parameters"].items():
            salt = digest([baseline, recipe, index, key])
            factor = 0.87 + int(salt[:8], 16) / 0xffffffff * 0.26
            step = ldexp(5.0, frexp(value)[1] - 12)
            parameters[key] = round(value * factor / step) * step
        override = dict(application="solidworks", feature=entry["feature"],
                        parameters=parameters, options=deepcopy(options))
        try:
            sample = MakeCase("solidworks", entry["feature"], override, mode, Required=True)
            case = sample["case"]
            edits = RecipeEdits({k: v for k, v in case.items() if k != "id"}, KRecipeBuilders[recipe])
            controls = [*case["parameters"].values(), *(e["value"] for e in edits)]
            if not all(RoundtripControl(value) for value in controls):
                continue
            tokens = ControlTokens(case)
            for edit in edits:
                changed = dict(recipe=recipe, parameters=edit["parameters"], options=options)
                tokens.add(CaseToken(changed))
        except ValueError:
            continue
        yield dict(identity="solidworks:" + case["id"], token=CaseToken(case),
                   tokens=sorted(tokens), selection=sample, override=override,
                   edits=[dict(parameter=e["parameter"], value=e["value"]) for e in edits])
