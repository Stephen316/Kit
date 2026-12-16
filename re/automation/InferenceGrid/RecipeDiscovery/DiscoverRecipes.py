# SPDX-License-Identifier: MIT
from collections import Counter
from re import fullmatch

from InferenceGrid.Authoring.ReadCases import KRecipeModes, MakeCase
from InferenceGrid.Authoring.RecipeAccess import CanBuildRecipe
from InferenceGrid.FeatureSpecs import ReadSpecs, SpecFor
from InferenceGrid.RecipeDiscovery.RecipeInputs import RecipeInputs
from Records import digest, label


# unsupported taxonomy entries must remain visible while reserved builders retain their capture boundaries
def DiscoverRecipes(Catalogue, ModeValue="discovery"):
    if ModeValue not in KRecipeModes:
        raise ValueError("unknown recipe discovery capture mode")
    if (not isinstance(Catalogue, dict) or not isinstance(Catalogue.get("features"), dict)
            or not isinstance(Catalogue.get("catalogue_sha256"), str)
            or fullmatch("[0-9a-f]{64}", Catalogue["catalogue_sha256"]) is None):
        raise ValueError("recipe discovery requires a parsed SOLIDWORKS catalogue")
    Pins = RecipeInputs()
    ReadSpecs.cache_clear()
    Entries = {}
    for Feature in sorted(Catalogue["features"]):
        label(Feature)
        Written = SpecFor(Feature)
        Entry = {"feature": Feature, "recipe_id": None, "available_capture_modes": []}
        if Written is None or Feature not in Written["entries"].get("solidworks", ()):
            Entry.update(status="missing_written_recipe")
        else:
            Paired = Written.get("pair_recipe")
            Modes = [Mode for Mode in KRecipeModes if (
                Paired in KRecipeModes[Mode] if Paired is not None
                else CanBuildRecipe("solidworks", Written, Mode)
            )]
            Entry.update(recipe_id=Written["id"], builder_id=Paired or Written["id"],
                         available_capture_modes=Modes)
            if not Modes:
                Entry.update(status="missing_executable_builder")
            elif ModeValue not in Modes:
                Entry.update(status="reserved_capture_mode")
            else:
                try:
                    Selection = MakeCase("solidworks", Feature, {}, ModeValue, Required=True)
                    Entry.update(status="ready", selection=Selection)
                except (ValueError, KeyError, TypeError, OSError) as Error:
                    Entry.update(status="invalid_executable_builder", error=f"{type(Error).__name__}: {Error}")
        Entries[Feature] = Entry
    if Pins != RecipeInputs():
        raise ValueError("recipe inputs changed during discovery")
    return {
        "schema_version": 1, "application": "solidworks", "mode": ModeValue,
        "catalogue_sha256": Catalogue["catalogue_sha256"],
        "input_pins": Pins, "source_tree_sha256": digest(Pins),
        "entries": Entries, "counts": dict(sorted(Counter(Entry["status"] for Entry in Entries.values()).items())),
        "native_acceptance": "not_established",
    }
