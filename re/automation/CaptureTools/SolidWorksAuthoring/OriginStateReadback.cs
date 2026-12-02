// SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt

using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public sealed partial class P04Readback
{
    const int OriginPreference = (int)swUserPreferenceToggle_e.swDisplayOrigins;
    const int OriginPreferenceOption = (int)swUserPreferenceOption_e.swDetailingNoOptionSpecified;
    const int Shown = (int)swVisibilityState_e.swVisibilityStateShown;
    const int Hidden = (int)swVisibilityState_e.swVisibilityStateHide;

    static object OriginPersistentFeature(IModelDoc2 model, IFeature feature)
    {
        var result = (Dictionary<string, object>)Feature(feature);
        result.Add("visible", feature.Visible);
        try
        {
            var reference = model.Extension.GetPersistReference3(feature) as byte[];
            result.Add("persistent_identity", reference == null || reference.Length == 0
                ? null : Convert.ToBase64String(reference));
        }
        catch (COMException error) { result.Add("identity_error", Error(error)); }
        return result;
    }

    static object OriginVisibilityRead(IModelDoc2 model)
    {
        try { return model.Extension.GetUserPreferenceToggle(OriginPreference, OriginPreferenceOption); }
        catch (COMException error) { return Error(error); }
    }

    IDimension OriginWidth(IFeature sketch)
    {
        var dimension = WitnessDriver(sketch, "width_mm");
        var qualified = dimension.FullName.Split('@');
        Require(qualified.Length >= 3 && qualified[0] == "width_mm" && qualified[1] == sketch.Name,
            "The width is not qualified to the native rectangle.");
        return dimension;
    }

    static object OriginFeatureTree(IModelDoc2 model)
    {
        var features = new List<object>();
        for (var item = (IFeature)model.FirstFeature(); item != null; item = (IFeature)item.GetNextFeature())
        {
            bool warning;
            int code = item.GetErrorCode2(out warning);
            if (item.Name == "Origin" || item.Name == "RectangleSketch" || item.Name == "BlindBoss")
                Require(code == 0 && !warning, "A controlled feature reports a native error: " + item.Name);
            features.Add(Row("feature", Feature(item), "error_code", code, "warning", warning));
        }
        return features;
    }

    Dictionary<string, object> OriginObserve(IModelDoc2 model, double width)
    {
        var sketch = NamedFeature(model, "RectangleSketch", "ProfileFeature");
        var origin = NamedFeature(model, "Origin", "OriginProfileFeature");
        var nativeSketch = (ISketch)sketch.GetSpecificFeature2();
        var nativeOrigin = origin.GetSpecificFeature2() as ISketch;
        var widthDriver = OriginWidth(sketch);
        var detail = (Dictionary<string, object>)ObservePrincipal(model, true);
        var shape = Row("corners_m", new[] {
            new[] { 0.0, 0.0, 0.0 }, new[] { width, 0.0, 0.0 },
            new[] { width, 0.020, 0.0 }, new[] { 0.0, 0.020, 0.0 }
        });
        var measured = MeasureWitness(model, "observed", new[] { "RectangleSketch", "BlindBoss" },
            new[] { "width_mm", "height_mm", "depth_mm" }, shape, null);
        measured.Remove("rebuilt");
        Require((string)detail["configuration"] == "Default"
            && Math.Abs(widthDriver.SystemValue - width) <= 1e-10
            && Math.Abs((double)measured["depth_m"] - 0.010) <= 1e-10
            && Math.Abs((double)measured["volume_m3"] - width * 0.020 * 0.010) <= 1e-13
            && IsWitnessPoint(WitnessPoint(measured["centroid_m"]), new[] { width / 2, 0.010, 0.005 })
            && IsWitnessPoint(WitnessPoint(measured["direction"]), new[] { 0.0, 0.0, 1.0 }),
            "The P03 authored state differs from the frozen observation dimensions or body.");
        var owners = new Dictionary<string, ISketch> { { sketch.Name, nativeSketch } };
        if (nativeOrigin != null) owners.Add(origin.Name, nativeOrigin);
        return Row("detail", detail, "geometry", measured, "dirty", model.GetSaveFlag(),
            "feature_tree", OriginFeatureTree(model),
            "origin_toggle", OriginVisibilityRead(model), "origin", OriginPersistentFeature(model, origin),
            "origin_points", nativeOrigin == null ? null : Items(nativeOrigin.GetSketchPoints2())
                .Select(point => Participant(point, nativeOrigin, owners)).ToArray(),
            "sketch", OriginPersistentFeature(model, sketch), "sketch_visibility", sketch.Visible,
            "width", Row("full_name", widthDriver.FullName, "driven_state", widthDriver.DrivenState,
                "system_value_m", widthDriver.SystemValue));
    }

    static object ChangeOriginVisibility(IModelDoc2 model, object desired)
    {
        if (!(desired is bool)) return Row("attempted", false, "available", false);
        try
        {
            return Row("attempted", true,
                "returned", model.Extension.SetUserPreferenceToggle(OriginPreference, OriginPreferenceOption, (bool)desired));
        }
        catch (COMException error) { return Row("attempted", true, "error", Error(error)); }
    }

    object ChangeOriginSketchVisibility(IModelDoc2 model, int desired)
    {
        if (desired != Shown && desired != Hidden) return Row("attempted", false, "available", false);
        var sketch = NamedFeature(model, "RectangleSketch", "ProfileFeature");
        model.ClearSelection2(true);
        try
        {
            if (!sketch.Select2(false, 0)) return Row("attempted", false, "selected", false);
            var selection = (ISelectionMgr)model.SelectionManager;
            Require(selection.GetSelectedObjectCount2(-1) == 1 && Same(selection.GetSelectedObject6(1, -1), sketch),
                "Sketch visibility selection differs from the authored rectangle.");
            if (desired == Shown) model.UnblankSketch(); else model.BlankSketch();
            return Row("attempted", true, "selected", Feature(sketch), "requested_visibility", desired);
        }
        catch (COMException error) { return Row("attempted", true, "error", Error(error)); }
        finally { model.ClearSelection2(true); }
    }

    static void CheckOriginVisibilityExclusivity(Dictionary<string, object> baseline,
        Dictionary<string, object> current, string phase)
    {
        if (phase != "sketchvisibility")
            Require(Equals(current["sketch_visibility"], baseline["sketch_visibility"]),
                "The non-target sketch visibility changed.");
        if (phase != "originvisibility" && current["origin_toggle"] is bool
            && baseline["origin_toggle"] is bool)
            Require(Equals(current["origin_toggle"], baseline["origin_toggle"]),
                "The non-target Origin display preference changed.");
    }

    static string OriginOutputPath(string directory, string relativeName)
    {
        Require(relativeName == "Observed/P03.SLDPRT" || relativeName == "Restored/P03.SLDPRT",
            "Origin observation file is outside the frozen output roster.");
        string captureRoot = Path.GetFullPath(directory);
        return Path.GetFullPath(captureRoot + Path.DirectorySeparatorChar
            + relativeName.Replace('/', Path.DirectorySeparatorChar));
    }

    static Dictionary<string, object> SaveOriginCopy(IModelDoc2 model, string path)
    {
        Require(!File.Exists(path), "Refuse to replace an observation file.");
        var options = swSaveAsOptions_e.swSaveAsOptions_Silent | swSaveAsOptions_e.swSaveAsOptions_Copy;
        int errors = 0, warnings = 0;
        bool result = model.Extension.SaveAs(path, (int)swSaveAsVersion_e.swSaveAsCurrentVersion,
            (int)options, null, ref errors, ref warnings);
        Require(result && errors == 0 && warnings == 0 && File.Exists(path),
            "Native observation SaveAs did not complete cleanly: " + errors + " / " + warnings);
        return Row("file", Path.GetFileName(Path.GetDirectoryName(path)) + "/" + Path.GetFileName(path),
            "action", "IModelDocExtension.SaveAs(Silent|Copy)",
            "returned", result, "errors", errors, "warnings", warnings,
            "dirty_after_save", model.GetSaveFlag());
    }

    static object RebuildOrigin(IModelDoc2 model, List<object> rebuilds, string stage)
    {
        bool returned = model.ForceRebuild3(false);
        var result = Row("stage", stage, "action", "IModelDoc2.ForceRebuild3(false)", "returned", returned);
        rebuilds.Add(result);
        Require(returned, "Native rebuild failed: " + stage);
        return result;
    }

    object ChangeOriginWidth(IModelDoc2 model, double width, List<object> rebuilds, string stage)
    {
        var dimension = OriginWidth(NamedFeature(model, "RectangleSketch", "ProfileFeature"));
        int status = dimension.SetSystemValue3(width, 1, null);
        Require(status == 0, "The configuration-scoped width edit failed: " + status);
        RebuildOrigin(model, rebuilds, stage);
        return Row("full_name", dimension.FullName, "status", status, "requested_m", width);
    }

    Dictionary<string, object> ObserveOriginPhase(string phase, string path, string expectedInput)
    {
        bool readOnly = phase.StartsWith("stock", StringComparison.Ordinal)
            || phase.StartsWith("reopen-", StringComparison.Ordinal);
        double inputWidth = phase == "reopen-sketchwidth" ? 0.041 : 0.040;
        string directory = Path.GetDirectoryName(path);
        IModelDoc2 model = null;
        bool cleanReadOnly = false;
        var output = new List<Dictionary<string, object>>();
        var rebuilds = new List<object>();
        var actions = new List<object>();
        var observations = new List<object>();
        Dictionary<string, object> opened;
        if (readOnly) app.DocumentVisible(false, (int)swDocumentTypes_e.swDocPART);
        if (!readOnly) app.DocumentVisible(true, (int)swDocumentTypes_e.swDocPART);
        try
        {
            model = OpenWitness(path, readOnly, out opened);
            CheckWitnessOpen(model, readOnly, opened);
            cleanReadOnly = readOnly;
            var baseline = OriginObserve(model, inputWidth);
            observations.Add(Row("stage", "open", "state", baseline));
            if (!readOnly)
            {
                if (phase == "rebuildonly") RebuildOrigin(model, rebuilds, "observed");
                var originalToggle = baseline["origin_toggle"];
                var originalSketch = (int)baseline["sketch_visibility"];
                if (phase == "originvisibility")
                    actions.Add(ChangeOriginVisibility(model, originalToggle is bool ? (object)!(bool)originalToggle : null));
                if (phase == "sketchvisibility")
                    actions.Add(ChangeOriginSketchVisibility(model, originalSketch == Shown ? Hidden
                        : originalSketch == Hidden ? Shown : originalSketch));
                if (phase == "sketchwidth") actions.Add(ChangeOriginWidth(model, 0.041, rebuilds, "observed"));
                var changed = OriginObserve(model, phase == "sketchwidth" ? 0.041 : 0.040);
                CheckOriginVisibilityExclusivity(baseline, changed, phase);
                observations.Add(Row("stage", "observed", "state", changed));
                output.Add(SaveOriginCopy(model, OriginOutputPath(directory, "Observed/P03.SLDPRT")));
                Require(String.Equals(model.GetPathName(), path, StringComparison.OrdinalIgnoreCase),
                    "SaveAs copy changed the active input document.");
                if (phase == "originvisibility" || phase == "sketchvisibility" || phase == "sketchwidth")
                {
                    if (phase == "originvisibility") actions.Add(ChangeOriginVisibility(model, originalToggle));
                    if (phase == "sketchvisibility") actions.Add(ChangeOriginSketchVisibility(model, originalSketch));
                    if (phase == "sketchwidth") actions.Add(ChangeOriginWidth(model, 0.040, rebuilds, "restored"));
                    var restored = OriginObserve(model, 0.040);
                    CheckOriginVisibilityExclusivity(baseline, restored, phase);
                    observations.Add(Row("stage", "restored", "state", restored));
                    output.Add(SaveOriginCopy(model, OriginOutputPath(directory, "Restored/P03.SLDPRT")));
                    Require(String.Equals(model.GetPathName(), path, StringComparison.OrdinalIgnoreCase),
                        "SaveAs copy changed the active input document.");
                }
            }
        }
        finally { CloseWitness(model, cleanReadOnly, path); }
        Require(WitnessDigest(path) == expectedInput, "The private native input changed.");
        foreach (var save in output)
            save.Add("sha256", WitnessDigest(OriginOutputPath(directory, (string)save["file"])));
        return Row("phase", phase, "open", opened, "read_only", readOnly, "rebuilds", rebuilds,
            "actions", actions, "observations", observations, "outputs", output, "output_sha256", WitnessDigest(path));
    }

    public static void RunOriginStatePhase(string planPath, string documentPath, string executable,
        string launchPath, string rawPath)
    {
        var launch = WitnessObject(Json.DeserializeObject(File.ReadAllText(launchPath)));
        var plan = WitnessObject(Json.DeserializeObject(File.ReadAllText(planPath)));
        var owner = WitnessObject(launch["native"]);
        var collector = WitnessObject(launch["collector"]);
        using (var caller = Process.GetCurrentProcess())
            Require(caller.Id == (int)collector["pid"] && WitnessCreation(caller) == WitnessTime(collector["created"])
                && caller.SessionId == (int)owner["session"], "Launch does not identify this exact collector.");
        Require(WitnessDigest(planPath) == (string)launch["plan_sha256"]
            && WitnessDigest(executable) == (string)plan["image_sha256"]
            && WitnessDigest(documentPath) == (string)launch["input_sha256"], "Phase pins differ.");
        using (var process = Process.GetProcessById((int)owner["pid"]))
        {
            ISldWorks application = null;
            bool attached = false;
            try
            {
                application = AttachWitness(process, owner, executable);
                Require(application.GetDocumentCount() == 0 && (string)plan["build"] == Build
                    && application.RevisionNumber() == "34.4.1", "The held build did not start empty.");
                attached = true;
                application.UserControlBackground = true;
                Require(application.UserControlBackground, "The held build did not retain background lifetime control.");
                var observed = new P04Readback(application).ObserveOriginPhase(
                    (string)launch["phase"], documentPath, (string)launch["input_sha256"]);
                VerifyWitnessPeer(process, owner, executable);
                Require(application.GetDocumentCount() == 0, "The held process still has documents.");
                application.ExitApp();
                attached = false;
                observed.Add("launch_sha256", WitnessDigest(launchPath));
                observed.Add("input_sha256", launch["input_sha256"]);
                PublishTicket(rawPath, observed);
            }
            finally
            {
                if (application != null)
                {
                    try
                    {
                        if (attached && !process.HasExited && application.GetDocumentCount() == 0)
                        {
                            VerifyWitnessPeer(process, owner, executable);
                            application.ExitApp();
                        }
                    }
                    finally { Marshal.FinalReleaseComObject(application); }
                }
            }
        }
    }
}
