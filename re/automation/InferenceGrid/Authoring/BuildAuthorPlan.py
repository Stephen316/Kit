# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from CaptureTools.Catalogue.SolidWorks.SolidBatchSize import KSolidBatchCases
from InferenceGrid.Authoring.ReadCases import KRecipeModes, MakeCase, ReadOverrides
from InferenceGrid.Authoring.RecipeGrid import ExpandCaseGrid
from InferenceGrid.Authoring.RecipeState import RecipeState
from Records import digest


# aliases share authored samples while distinct parameter choices retain independent native evidence
def BuildAuthorPlan(
    Catalogues, Revision, CasePath=None, ModeValue="discovery", GridValue="baseline"
):
    if ModeValue not in KRecipeModes:
        raise ValueError("unknown catalogue capture mode")
    Selected = ReadOverrides(CasePath, Catalogues, ModeValue)
    if Selected is None:
        Selected = []
        for Application, Catalogue in sorted(Catalogues.items()):
            for FeatureKey in sorted(Catalogue["features"]):
                CaseValue = MakeCase(Application, FeatureKey, {}, ModeValue)
                if CaseValue is not None:
                    Selected.append(CaseValue)
    documents = any("feature" not in item for item in Selected)
    if documents and GridValue != "baseline":
        raise ValueError("document demonstrators require the baseline grid")
    Selected = ExpandCaseGrid(Selected, ModeValue, GridValue)
    Samples, Features = {}, {}
    for Application, Catalogue in sorted(Catalogues.items()):
        Features[Application] = {
            FeatureKey: (
                {"status": "not_selected"}
                if CasePath
                else RecipeState(Application, FeatureKey, ModeValue)
            )
            for FeatureKey in sorted(Catalogue["features"])
        }
    for Selection in Selected:
        Application = Selection["application"]
        CaseValue = Selection["case"]
        Identity = Application + ":" + CaseValue["id"]
        Existing = Samples.setdefault(Identity, Selection)
        if Existing["case"] != CaseValue:
            raise ValueError("catalogue authoring case identities collide")
        if documents:
            continue
        Entry = Features[Application][Selection["feature"]]
        # Independent circles exercise false positives and never prove a pattern was decoded.
        if CaseValue["recipe"] in ("sk-rectangle-circles-independent", "sk-rectangle-circles-lines"):
            Controls = Entry.setdefault("control_samples", [])
            if Identity not in Controls:
                Controls.append(Identity)
            if Entry["status"] != "planned":
                Entry["status"] = "control_only"
            continue
        if Entry["status"] != "planned":
            Entry.update(status="planned", samples=[])
        if Identity not in Entry["samples"]:
            Entry["samples"].append(Identity)
    if not Samples:
        raise ValueError(
            "selected catalogue has no executable cases for this capture mode"
        )
    ResultValue = {
        "schema_version": 1,
        "source_revision": Revision,
        "mode": ModeValue,
        "catalogues": {
            Application: Catalogue["catalogue_sha256"]
            for Application, Catalogue in sorted(Catalogues.items())
        },
        "features": Features,
        "samples": dict(sorted(Samples.items())),
        "inputs_sha256": digest([Revision, ModeValue, Selected]),
    }
    if documents:
        ResultValue["document_demonstrators"] = True
    if GridValue != "baseline":
        ResultValue["parameter_grid"] = GridValue
    if "solidworks" in Catalogues:
        ResultValue["solidworks_batch_version"] = 1
        ResultValue["solidworks_batch_size"] = KSolidBatchCases
        state_controls=any(row["case"]["recipe"] in ("assembly-component-state", "assembly-parallel-face-qualification", "assembly-coincident-face-qualification", "assembly-perpendicular-face-qualification") for row in Samples.values())
        ResultValue["solidworks_capture_attempts"] = 1 if state_controls else 3
        ResultValue["solidworks_native_evidence_version"] = 1
    return ResultValue
