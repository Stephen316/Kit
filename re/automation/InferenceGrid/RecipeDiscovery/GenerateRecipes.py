# SPDX-License-Identifier: MIT
from re import fullmatch

from InferenceGrid.Authoring.ReadCases import MakeCase
from InferenceGrid.Authoring.RecipeGrid import ExpandCaseGrid
from InferenceGrid.RecipeDiscovery.DiscoverRecipes import DiscoverRecipes
from InferenceGrid.RecipeDiscovery.RecipeInputs import RecipeInputs
from Records import digest, label


# bounded replayable batches let the native owner consume new cases without repeating exhausted samples
def GenerateRecipes(Catalogue, Revision, ModeValue="discovery", GridValue="three-values",
                    Seen=(), Excluded=(), Limit=128):
    if not isinstance(Revision, str) or fullmatch("[0-9a-f]{40}", Revision) is None:
        raise ValueError("recipe generation requires an immutable scheduling revision")
    if GridValue not in ("baseline", "three-values"):
        raise ValueError("unknown recipe generation parameter grid")
    if type(Limit) is not int or not 1 <= Limit <= 128:
        raise ValueError("recipe generation limit must be one to 128")
    if isinstance(Seen, (str, bytes)) or isinstance(Excluded, (str, bytes)):
        raise ValueError("seen identities and excluded builders must be collections")
    Seen = set(Seen)
    Excluded = set(Excluded)
    if any(not isinstance(Identity, str) or fullmatch("solidworks:[0-9a-f]{16}", Identity) is None for Identity in Seen):
        raise ValueError("seen identities must be canonical SOLIDWORKS sample identities")
    for Recipe in Excluded:
        label(Recipe)
    Inventory = DiscoverRecipes(Catalogue, ModeValue)
    Samples, Errors = {}, {}
    for Feature, Entry in Inventory["entries"].items():
        if Entry["status"] != "ready" or Entry["builder_id"] in Excluded or Entry["recipe_id"] in Excluded:
            continue
        try:
            Expanded = ExpandCaseGrid([Entry["selection"]], ModeValue, GridValue)
        except (ValueError, KeyError, TypeError) as Error:
            Errors[Feature] = f"{type(Error).__name__}: {Error}"
            continue
        for Selection in Expanded:
            Case = Selection["case"]
            Identity = "solidworks:" + Case["id"]
            if Identity in Seen:
                continue
            Options = {Name: Value for Name, Value in Case["options"].items() if Name != "program"}
            Override = {"application": "solidworks", "feature": Feature,
                        "parameters": Case["parameters"], "options": Options}
            if MakeCase("solidworks", Feature, Override, ModeValue, Required=True) != Selection:
                raise ValueError("generated recipe differs from executable recomputation")
            if Identity in Samples:
                if Samples[Identity]["selection"]["case"] != Case:
                    raise ValueError("generated recipe identities collide")
                Samples[Identity]["features"].append(Feature)
            else:
                Samples[Identity] = {"selection": Selection, "override": Override, "features": [Feature]}
    if Inventory["input_pins"] != RecipeInputs():
        raise ValueError("recipe inputs changed during generation")
    Selected = dict(list(sorted(Samples.items()))[:Limit])
    Cases = {"schema_version": 1, "cases": [Sample["override"] for Sample in Selected.values()]}
    Result = {
        "schema_version": 1, "source_revision": Revision, "mode": ModeValue,
        "parameter_grid": GridValue, "inventory": Inventory,
        "samples": Selected, "authoring_cases": Cases, "cases_sha256": digest(Cases),
        "seen": sorted(Seen), "excluded": sorted(Excluded), "generation_errors": Errors,
        "remaining": len(Samples) - len(Selected),
        "status": "ready" if Selected else "generation_blocked" if Errors else "supported_builders_exhausted",
        "native_acceptance": "not_established",
    }
    Result["inputs_sha256"] = digest(Result)
    return Result
