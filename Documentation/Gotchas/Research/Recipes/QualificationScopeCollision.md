# Qualification controls and catalogue ownership

Adding the support-height control to FeatureRecipeSpecs.json broke catalogue loading. Its variable height is an option outside the formula interpreter, and the hole scope already has a unique owner. RegistryProcessTests.CheckAppGate exposed the formula failure during application selection.

Keep the qualification-only written row in HoleSupportQualification.json. RecipeRows.RecipeHash reads the exact versioned source for that control and preserves the main catalogue mapping. CheckRegistry checks both the source hash and the matching SOLIDWORKS scope. The four control heights compiled after separation.
