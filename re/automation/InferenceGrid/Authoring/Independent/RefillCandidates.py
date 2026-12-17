# SPDX-License-Identifier: MIT
from copy import deepcopy

from CaseEvidence import CaseToken
from InferenceGrid.Authoring.ReadCases import MakeCase
from CaptureTools.Catalogue.Recipes.RecipeRegistry import KRecipeBuilders
from CaptureTools.Catalogue.Recipes.RecipeEdits import RecipeEdits
from Records import digest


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
            parameters[key] = round(value * factor, 8)
        override = dict(application="solidworks", feature=entry["feature"],
                        parameters=parameters, options=deepcopy(options))
        try:
            sample = MakeCase("solidworks", entry["feature"], override, mode, Required=True)
            case = sample["case"]
            edits = RecipeEdits({k: v for k, v in case.items() if k != "id"}, KRecipeBuilders[recipe])
            tokens = {CaseToken(case)}
            for edit in edits:
                changed = dict(recipe=recipe, parameters=edit["parameters"], options=options)
                tokens.add(CaseToken(changed))
        except ValueError:
            continue
        yield dict(identity="solidworks:" + case["id"], token=CaseToken(case),
                   tokens=sorted(tokens), selection=sample, override=override,
                   edits=[dict(parameter=e["parameter"], value=e["value"]) for e in edits])
