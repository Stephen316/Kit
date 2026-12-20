# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from InferenceGrid.FeatureSpecs import SpecFor
from InferenceGrid.Authoring.RecipeAccess import CanBuildRecipe
from Records import digest, read_record

# reserved recipe families must never enter discovery through an alias
KRecipeModes = {
    "discovery": {"P01", "P03", "P04"},
    "qualification": {"P02"},
    "holdout": {"P05"},
}


# native generators receive only identities and parameters validated for their application
def NormalizeCase(Application, CaseValue):
    if Application == "fusion":
        from CaptureTools.Catalogue.Fusion.FusionParams import ValidateFusion

        return ValidateFusion(CaseValue)
    if Application == "solidworks":
        from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid

        return ValidateSolid(CaseValue)
    raise ValueError("authoring requires a Fusion or SOLIDWORKS catalogue")


# an explicit override file selects cases without interpreting written instructions as code
def ReadOverrides(CasePath, Catalogues, ModeValue):
    if CasePath is None:
        return None
    RecordValue = read_record(CasePath)
    if type(RecordValue.get("schema_version")) is int and RecordValue["schema_version"] == 2:
        from InferenceGrid.Authoring.DocumentJobs import DocumentSamples
        from CaptureTools.Catalogue.Recipes.RecipeRegistry import KRecipeBuilders
        names = RecordValue.get("document_demonstrators")
        if (set(RecordValue) != {"schema_version", "document_demonstrators"}
                or ModeValue != "discovery" or set(Catalogues) != {"solidworks"}
                or not isinstance(names, list) or not 1 <= len(names) <= 2
                or (names not in (["assembly-component-state"], ["assembly-parallel-face-training"], ["assembly-parallel-face-validation"], ["assembly-coincident-face-training"], ["assembly-coincident-face-validation"], ["assembly-perpendicular-face-training"], ["assembly-perpendicular-face-validation"]) and any(name not in ("assembly", "drawing") for name in names))
                or len(set(names)) != len(names)):
            raise ValueError("invalid SOLIDWORKS discovery document request")
        requests=[{"recipe": name + "-demonstrator"} for name in sorted(names)]
        if names==["assembly-component-state"]:
            requests=[dict(recipe=names[0],parameters=dict(fixed=fixed,offset_mm=x))
                      for fixed,x in ((True,-80),(False,50))]
        if names[0] in ("assembly-parallel-face-training", "assembly-parallel-face-validation",
                         "assembly-coincident-face-training", "assembly-coincident-face-validation",
                         "assembly-perpendicular-face-training", "assembly-perpendicular-face-validation"):
            family = names[0].split("-")[1]
            offset = 50 if names[0].endswith("-training") else 70
            requests = [dict(recipe="assembly-"+family+"-face-qualification", parameters=dict(offset_mm=offset))]
        selections = DocumentSamples(requests)
        for selection in selections.values():
            case = selection["case"]
            recipe = case["recipe"]
            if (case.get("document_kind", "part") == "part" and recipe not in KRecipeModes[ModeValue]
                    and ModeValue not in KRecipeBuilders.get(recipe, {}).get("modes", ())):
                raise ValueError("reserved prerequisite recipe")
        return list(selections.values())
    if (
        set(RecordValue) != {"schema_version", "cases"}
        or type(RecordValue["schema_version"]) is not int
        or RecordValue["schema_version"] != 1
    ):
        raise ValueError("authoring cases require schema_version one and cases")
    CasesValue = RecordValue["cases"]
    if not isinstance(CasesValue, list) or not 1 <= len(CasesValue) <= 128:
        raise ValueError("authoring requires one to 128 explicit cases")
    Selected = []
    for CaseValue in CasesValue:
        if (
            not isinstance(CaseValue, dict)
            or not {"application", "feature"} <= set(CaseValue)
            or set(CaseValue) - {"application", "feature", "recipe_id", "parameters", "options", "document_kind"}
        ):
            raise ValueError("invalid catalogue authoring case fields")
        Application = CaseValue["application"]
        FeatureKey = CaseValue["feature"]
        if (
            Application not in Catalogues
            or FeatureKey not in Catalogues[Application]["features"]
        ):
            raise ValueError("authoring case is outside the selected catalogue")
        Selected.append(
            MakeCase(Application, FeatureKey, CaseValue, ModeValue, Required=True)
        )
    return Selected


# executable paired builders remain distinct from broader plain language recipe specifications
def MakeCase(Application, FeatureKey, Overrides, ModeValue, *, Required=False):
    if "recipe_id" in Overrides and (ModeValue != "qualification" or Overrides["recipe_id"] is None):
        raise ValueError("explicit sketch control requires qualification mode and a recipe identity")
    Written = SpecFor(FeatureKey, Overrides.get("recipe_id"), Application)
    RecipeKey = None if Written is None else Written.get("pair_recipe")
    if Written is not None and FeatureKey not in Written.get("entries", {}).get(
        Application, []
    ):
        raise ValueError("recipe entry does not belong to the requested application")
    if RecipeKey is None and CanBuildRecipe(Application, Written, ModeValue):
        from CaptureTools.Catalogue.Recipes.CompileRecipe import CompileRecipe

        Inputs = {
            "recipe": Written["id"],
            **({"document_kind": Overrides["document_kind"]} if "document_kind" in Overrides else {}),
            "parameters": Overrides.get("parameters", {}),
            "options": Overrides.get("options", {}),
        }
        if Application == "fusion" and "document_kind" in Inputs:
            if Inputs.pop("document_kind") != "part":
                raise ValueError("recipe input refused: Fusion recipes require part document kind")
        CaseValue = (
            NormalizeCase(Application, Inputs)
            if Application == "fusion"
            else CompileRecipe(Inputs)
        )
        return {
            "application": Application,
            "feature": FeatureKey,
            **({"recipe_id": Overrides["recipe_id"]} if "recipe_id" in Overrides else {}),
            "case": {"id": digest(CaseValue)[:16], **CaseValue},
        }
    if RecipeKey not in KRecipeModes[ModeValue]:
        if Required:
            raise ValueError(
                "feature has no executable authoring recipe in the selected capture mode"
            )
        return None
    if Overrides.get("document_kind", "part") != "part":
        raise ValueError("recipe input refused: paired recipes require part document kind")
    CaseValue = NormalizeCase(
        Application,
        {
            "recipe": RecipeKey,
            "parameters": Overrides.get("parameters", {}),
            "options": Overrides.get("options", {}),
        },
    )
    return {
        "application": Application,
        "feature": FeatureKey,
        **({"recipe_id": Overrides["recipe_id"]} if "recipe_id" in Overrides else {}),
        "case": {"id": digest(CaseValue)[:16], **CaseValue},
    }
