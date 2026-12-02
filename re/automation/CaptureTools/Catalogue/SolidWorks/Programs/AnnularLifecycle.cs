// SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
//
// This SPDX license identifier and copyright notice must not be
// removed, altered, or obscured. Doing so is a material breach of
// the PolyForm Strict License 1.0.0 and voids all licenses granted
// to you under it immediately and permanently.

using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    const string AnnularRecipe = "P05";
    const string AnnularRestored = "P05-solidworks-final-restored.SLDPRT";

    public static void CheckAnnularConfiguration(string path)
    {
        Check(TextValue(Configuration(path), "recipe") == AnnularRecipe,
            "The annular continuation requires a configured P05 case");
    }

    static IFeature AnnularFeature(IModelDoc2 doc, string name)
    {
        return Features(doc).Single(feature => feature.Name == name);
    }

    static IDimension AnnularDriver(IModelDoc2 doc, string parameter)
    {
        string owner = parameter == "angle_deg" ? "Revolution" : "AnnulusProfile";
        var dimension = Dimensions(AnnularFeature(doc, owner), owner)
            .Single(candidate => candidate.Name == parameter);
        Check(dimension.DrivenState == 2, "Annular dimension is not driving " + dimension.FullName);
        return dimension;
    }

    static string SetAnnularDriver(IModelDoc2 doc, string parameter, double userValue)
    {
        double systemValue = userValue * (parameter == "angle_deg" ? Math.PI / 180 : .001);
        var dimension = AnnularDriver(doc, parameter);
        string name = dimension.FullName;
        Check(dimension.SetSystemValue3(systemValue, 1, null) == 0,
            "Annular driver edit failed " + name);
        Rebuild(doc);
        var measured = AnnularDriver(doc, parameter);
        Check(measured.FullName == name && Math.Abs(measured.SystemValue - systemValue) < 1e-8,
            "Rebuilt annular driver differs " + name);
        return name;
    }

    Dictionary<string,object> AnnularMeasure(IModelDoc2 doc, string label)
    {
        var row = Measure(doc, label, true);
        var feature = AnnularFeature(doc, "Revolution");
        var definition = feature.GetDefinition() as IRevolveFeatureData2;
        Check(definition != null, "Revolution lacks its native definition");
        var parents = Array(feature.GetParents()).Cast<IFeature>().Select(parent => parent.Name).ToArray();
        Check(definition.AccessSelections(doc, null), "Could not read the native revolution axis");
        try {
            var axis = definition.Axis as ISketchSegment;
            Check(axis != null && axis.ConstructionGeometry,
                "Revolution does not use a construction sketch segment");
            row["axis"] = Row("id", axis.GetID(), "construction", axis.ConstructionGeometry,
                "selection_type", definition.GetAxisType(),
                "is_boss", definition.IsBossFeature(), "operation_type", definition.Type,
                "thin", definition.IsThinFeature(), "feature_parents", parents);
        } finally { definition.ReleaseSelectionAccess(); }
        return row;
    }

    void RecordAnnularRestoration(string directory, Dictionary<string,object> source, Dictionary<string,object> row)
    {
        string baselineName = Filename(AnnularRecipe, "baseline-a");
        var baselineSave = Array(source["saves"]).Select(MapValue)
            .Single(save => TextValue(save, "file") == baselineName);
        string baselinePath = CaseChild(directory, baselineName);
        string baselinePin = TextValue(baselineSave, "sha256");
        string restoredPath = CaseChild(directory, AnnularRestored);
        Check(Hash(baselinePath) == baselinePin, "Annular catalogue baseline changed");
        row["catalogue_baseline_sha256"] = baselinePin;
        MarkStage("healthy_control_before");
        row["healthy_control_before"] = Control("annular restore before");
        var edits = new List<object>();
        object status;
        MarkStage("baseline_reopen");
        var doc = Open(baselinePath, out status);
        try {
            row["open_status"] = status;
            Rebuild(doc);
            row["baseline"] = AnnularMeasure(doc, "annular restoration baseline");
            var recipeSpec = ConfiguredRecipe(AnnularRecipe);
            MarkStage("edit_generation");
            foreach (var edit in Array(recipeSpec["independent_edits"]).Select(MapValue)) {
                string parameter = TextValue(edit, "parameter");
                double changed = NumberValue(edit, "value");
                string fullName = SetAnnularDriver(doc, parameter, changed);
                var edited = AnnularMeasure(doc, "changed " + parameter);
                Check(SetAnnularDriver(doc, parameter, NumberValue(configuredParams, parameter)) == fullName,
                    "Restoration changed the native driver identity " + fullName);
                var restored = AnnularMeasure(doc, "restored " + parameter);
                edits.Add(Row("parameter", parameter, "full_name", fullName, "value", changed,
                    "edited", edited, "restored", restored));
            }
            row["edits"] = edits;
            row["final_restored"] = AnnularMeasure(doc, "after all restorations before save");
            row["saved"] = Save(doc, restoredPath, true);
        } finally { Close(doc); }
        Check(Hash(baselinePath) == baselinePin, "Annular restore modified the catalogue baseline");
        Check(Hash(restoredPath) == TextValue(MapValue(row["saved"]), "sha256"),
            "Annular final save changed after close");
    }

    void RecordAnnularReopen(string directory, string configPin, string sourcePin, Dictionary<string,object> row)
    {
        string restoredPath = CaseChild(directory, AnnularRestored);
        string restorationPath = CaseChild(directory, "annular-restore.json");
        string restorationPin = Hash(restorationPath);
        var restoration = Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(restorationPath));
        var saved = MapValue(restoration["saved"]);
        string restoredPin = TextValue(saved, "sha256");
        Check(TextValue(restoration, "phase") == "annular-restore"
            && TextValue(restoration, "configuration_sha256") == configPin
            && TextValue(restoration, "catalogue_measurements_sha256") == sourcePin
            && Convert.ToInt32(restoration["pid"]) != app.GetProcessID()
            && TextValue(saved, "file") == AnnularRestored && Hash(restoredPath) == restoredPin,
            "Fresh annular reopen lacks its immutable owned restoration");
        MarkStage("saved_file_verification");
        object status;
        var doc = Open(restoredPath, out status);
        try {
            row["open_status"] = status;
            row["as_opened"] = AnnularMeasure(doc, "final restoration as opened");
            Rebuild(doc);
            row["rebuilt"] = AnnularMeasure(doc, "final restoration after fresh rebuild");
        } finally { Close(doc); }
        Check(Hash(restoredPath) == restoredPin && Hash(restorationPath) == restorationPin,
            "Fresh annular reopen modified the saved source or restoration receipt");
        row["archive_sha256"] = restoredPin;
        row["restoration_sha256"] = restorationPin;
        MarkStage("healthy_control_after");
        row["healthy_control_after"] = Control("annular reopen after");
    }

    static void RunAnnularConfigured(ISldWorks app, string repository,
        string output, string configPath, string phase)
    {
        CheckAnnularConfiguration(configPath);
        Check(app != null && app.GetDocumentCount() == 0 && !RoutineReadback,
            "The annular continuation requires an empty owned process");
        var run = new SolidWorksCapture(app, repository, output);
        var config = Configuration(configPath);
        run.configuredCase = config;
        run.configuredParams = MapValue(config["parameters"]);
        run.configuredOptions = MapValue(config["options"]);
        string configPin = Hash(configPath);
        string directory = CaseChild(output, AnnularRecipe);
        string measurements = CaseChild(directory, "measurements.json");
        string sourcePin = Hash(measurements);
        string receiptPath = CaseChild(directory, "receipt.json");
        string receiptPin = Hash(receiptPath);
        var source = Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(measurements));
        var receipt = Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(receiptPath));
        Check(TextValue(source, "configuration_sha256") == configPin
            && TextValue(receipt, "configuration_sha256") == configPin
            && TextValue(receipt, "measurement_receipt_sha256") == sourcePin
            && app.GetProcessID() != Convert.ToInt32(source["authoring_process_id"])
            && app.GetProcessID() != Convert.ToInt32(source["reopen_process_id"]),
            "The annular continuation requires the verified catalogue phases");

        string destination = CaseChild(directory, phase + ".json");
        bool preference = app.GetUserPreferenceToggle(10), complete = false;
        app.SetUserPreferenceToggle(10, false);
        try {
            run.MarkStage("preparation");
            var binary = System.Diagnostics.Process.GetProcessById(app.GetProcessID()).MainModule.FileVersionInfo.FileVersion;
            var row = Row("schema", "kit.research.solidworks.annular-continuation.v1",
                "phase", phase, "pid", app.GetProcessID(), "exact_application_build", app.RevisionNumber(),
                "executable_file_version", binary, "configuration_sha256", configPin,
                "catalogue_measurements_sha256", sourcePin, "catalogue_receipt_sha256", receiptPin);
            if (phase == "annular-restore") run.RecordAnnularRestoration(directory, source, row);
            else run.RecordAnnularReopen(directory, configPin, sourcePin, row);
            Check(app.GetDocumentCount() == 0 && Hash(configPath) == configPin
                && Hash(measurements) == sourcePin && Hash(receiptPath) == receiptPin,
                "The annular continuation changed its input or retained a document");
            run.MarkStage("receipt_publication");
            using (var stream = new FileStream(destination, FileMode.CreateNew, FileAccess.Write, FileShare.None)) {
                byte[] bytes = Utf8.GetBytes(Json.Serialize(row) + "\n");
                stream.Write(bytes, 0, bytes.Length);
                stream.Flush(true);
            }
            complete = true;
        } finally {
            try { run.FinishStages(phase, complete); }
            finally { app.SetUserPreferenceToggle(10, preference); }
        }
    }
}
