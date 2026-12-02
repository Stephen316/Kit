using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    const string ConcentricSketch = "ConcentricProfile";
    const string ConcentricBoss = "ConcentricBoss";
    static readonly string[] ConcentricDrivers = {"inner_radius_mm", "outer_radius_mm", "depth_mm"};

    public static void CheckConcentricCase(string path)
    {
        var request = Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(path));
        var input = MapValue(request["inputs"]);
        var edits = MapValue(request["edits"]);
        var center = Array(input["center_xy_mm"]).Select(value => Convert.ToDouble(value)).ToArray();
        Check(center.Length == 2 && center.All(value => !double.IsNaN(value) && !double.IsInfinity(value)),
            "Concentric case needs a finite XY center");
        double inner = NumberValue(input, ConcentricDrivers[0]);
        double outer = NumberValue(input, ConcentricDrivers[1]);
        double depth = NumberValue(input, ConcentricDrivers[2]);
        Check(0 < inner && inner < outer && depth > 0
            && 0 < NumberValue(edits, ConcentricDrivers[0]) && NumberValue(edits, ConcentricDrivers[0]) < outer
            && inner < NumberValue(edits, ConcentricDrivers[1]) && NumberValue(edits, ConcentricDrivers[2]) > 0,
            "Concentric case or its edits has invalid dimensions");
        // Frozen finite request values define case identity before any native measurement.
        foreach (string driver in ConcentricDrivers)
            Check(NumberValue(input, driver).CompareTo(NumberValue(edits, driver)) != 0,
                "Concentric edit changes no value");
        Check(new[]{"outer-first", "inner-first"}.Contains(TextValue(request,"insertion_order")),
            "Concentric case lacks an explicit circle insertion order");
    }

    IModelDoc2 BuildConcentric(Dictionary<string,object> request, Dictionary<string,object> trace)
    {
        var input = MapValue(request["inputs"]);
        var centerMm = Array(input["center_xy_mm"]).Select(value => Convert.ToDouble(value)).ToArray();
        // Only the exact authored origin uses the native Origin relation.
        bool atOrigin = centerMm.All(value => value.CompareTo(0.0) == 0);
        var center = Scale(centerMm, .001);
        var doc = (IModelDoc2)app.INewDocument2(template, 0, 0, 0);
        Check(doc != null, "Create concentric native part");
        try {
            var sketch = BeginSketch(doc, "XY", null);
            var transform = sketch.ModelToSketchTransform;
            var point = Transform(Vector(center[0], center[1], 0), transform);
            var arcs = new Dictionary<string,ISketchSegment>();
            var order = TextValue(request,"insertion_order") == "outer-first"
                ? new[]{ConcentricDrivers[1], ConcentricDrivers[0]}
                : new[]{ConcentricDrivers[0], ConcentricDrivers[1]};
            var manager = doc.SketchManager;
            manager.AddToDB = true;
            try {
                foreach (string role in order) {
                    var arc = manager.CreateCircleByRadius(point[0], point[1], 0, NumberValue(input, role) * .001) as ISketchSegment;
                    Check(arc != null && !arc.ConstructionGeometry, "Create concentric circular profile segment");
                    arcs.Add(role, arc);
                }
            } finally { manager.AddToDB = false; }

            var first = ((ISketchArc)arcs[order[0]]).IGetCenterPoint2();
            var second = ((ISketchArc)arcs[order[1]]).IGetCenterPoint2();
            doc.ClearSelection2(true);
            if (atOrigin) {
                Origin(doc);
                Select(first, true);
                doc.SketchAddConstraints("sgCOINCIDENT");
            } else {
                Select(first);
                doc.SketchAddConstraints("sgFIXED");
            }
            doc.ClearSelection2(true);
            Select(first);
            Select(second, true);
            doc.SketchAddConstraints("sgCOINCIDENT");

            var applied = new List<object>();
            foreach (string role in new[]{ConcentricDrivers[1],ConcentricDrivers[0]}) {
                doc.ClearSelection2(true);
                Select(arcs[role]);
                double sign = role == ConcentricDrivers[0] ? -1 : 1;
                double x = center[0] + sign * .019, y = center[1] + .013;
                var display = doc.IAddRadialDimension2(x,y,0);
                Check(display != null, "Create concentric radial annotation " + role);
                var initial = (IDimension)display.GetDimension2(0);
                string originalName = initial.FullName;
                var dimension = SetName(display,role,NumberValue(input,role)*.001);
                applied.Add(Row("role",role,"segment_id",arcs[role].GetID(),
                    "original_dimension_full_name",originalName,"dimension_full_name",dimension.FullName,
                    "requested_text_world_mm",Scale(Vector(x,y,0),1000)));
            }
            trace["applied_radial_dimensions"] = applied;
            trace["created_circle_ids"] = order.Select(role => Row("role",role,"id",arcs[role].GetID())).ToArray();
            var profile = EndSketch(doc,sketch,ConcentricSketch);
            Extrusion(doc,profile,ConcentricBoss,false,NumberValue(input,"depth_mm")*.001,false,false);
            Units(doc,5);
            Rebuild(doc);
            return doc;
        } catch { Close(doc); throw; }
    }

    static IDisplayDimension ConcentricDisplay(IModelDoc2 doc, string role)
    {
        string owner = role == "depth_mm" ? ConcentricBoss : ConcentricSketch;
        var feature = Features(doc).Single(row => row.Name == owner);
        for (object item = feature.GetFirstDisplayDimension(); item != null; item = feature.GetNextDisplayDimension(item)) {
            var display = (IDisplayDimension)item;
            var dimension = (IDimension)display.GetDimension2(0);
            if (dimension != null && dimension.Name == role && dimension.FullName.Split('@')[1] == owner)
                return display;
        }
        throw new InvalidOperationException("Missing concentric dimension " + role + "@" + owner);
    }

    static int EditConcentric(IModelDoc2 doc, string role, double mm)
    {
        var dimension = (IDimension)ConcentricDisplay(doc,role).GetDimension2(0);
        int status = dimension.SetSystemValue3(mm*.001,1,null);
        Check(status == 0, "Concentric driving edit failed " + role + ": " + status);
        Rebuild(doc);
        var measured = (IDimension)ConcentricDisplay(doc,role).GetDimension2(0);
        Check(measured.DrivenState == 2 && Math.Abs(measured.SystemValue-mm*.001) < 1e-8,
            "Concentric driving value did not persist through rebuild");
        return status;
    }

    Dictionary<string,object> MeasureConcentric(IModelDoc2 doc, string label)
    {
        var row = Measure(doc,label,true);
        var mass = (IMassProperty2)doc.Extension.CreateMassProperty2();
        mass.UseSystemUnits = true;
        Check(mass.Recalculate(),"Read annular surface area");
        row["surface_area_mm2"] = mass.SurfaceArea*1e6;
        row["display_bindings"] = ConcentricDrivers.Select(role => {
            var display = ConcentricDisplay(doc,role);
            var dimension = (IDimension)display.GetDimension2(0);
            var annotation = display.GetAnnotation() as IAnnotation;
            var attach = annotation == null ? new object[0] : Array(annotation.GetAttachedEntities3());
            var attached = attach.Select(entity => {
                var segment = entity as ISketchSegment;
                return segment == null ? null : segment.GetID();
            }).ToArray();
            var position = annotation == null ? null : annotation.GetPosition() as double[];
            return Row("role",role,"full_name",dimension.FullName,"driven_state",dimension.DrivenState,
                "value_mm",dimension.SystemValue*1000,"text_world_mm",
                position == null ? null : Scale(position,1000),"attached_segment_ids",attached);
        }).ToArray();
        var boss = Features(doc).Single(feature => feature.Name == ConcentricBoss);
        row["boss_parents"] = Array(boss.GetParents()).Cast<IFeature>().Select(parent => parent.Name).ToArray();
        return row;
    }

    Dictionary<string,object> ReadConcentric(string path, string pin)
    {
        Check(Hash(path) == pin, "Concentric source differs from its save record");
        object status;
        var doc = Open(path,out status);
        try {
            var initial = MeasureConcentric(doc,"as opened");
            Rebuild(doc);
            return Row("open_status",status,"as_opened",initial,"rebuilt",MeasureConcentric(doc,"rebuilt"));
        } finally {
            Close(doc);
            Check(Hash(path)==pin,"Reopen changed a saved concentric archive");
        }
    }

    void ConcentricPhase(Dictionary<string,object> request, string phase, Dictionary<string,object> row)
    {
        string baseline = CaseChild(output,"baseline.SLDPRT");
        if (phase == "concentric-author") {
            MarkStage("healthy_control_before");
            row["healthy_control_before"] = Control("concentric before");
            MarkStage("baseline_authoring");
            var doc = BuildConcentric(request,row);
            try {
                row["baseline"] = MeasureConcentric(doc,"as authored and rebuilt");
                row["saved"] = Save(doc,baseline,false);
            } finally { Close(doc); }
            Check(Hash(baseline) == TextValue(MapValue(row["saved"]),"sha256"),"Concentric baseline changed after close");
            return;
        }

        string authorPath = CaseChild(output,"concentric-author.json");
        var author = ConcentricPrior(authorPath,row);
        string baselinePin = TextValue(MapValue(author["saved"]),"sha256");
        row["author_sha256"] = Hash(authorPath);
        if (phase == "concentric-edit") {
            MarkStage("baseline_reopen");
            row["baseline"] = ReadConcentric(baseline,baselinePin);
            object status;
            var doc = Open(baseline,out status);
            try {
                MarkStage("edit_generation");
                Rebuild(doc);
                row["unchanged_saved"] = Save(doc,CaseChild(output,"unchanged-rebuilt.SLDPRT"),true);
                var inputs = MapValue(request["inputs"]);
                var targets = MapValue(request["edits"]);
                var edits = new List<Dictionary<string,object>>();
                foreach (string driver in ConcentricDrivers) {
                    double mm = NumberValue(targets,driver);
                    string name = "edit-" + driver + ".SLDPRT";
                    int editStatus = EditConcentric(doc,driver,mm);
                    var changed = MeasureConcentric(doc,"changed "+driver);
                    var save = Save(doc,CaseChild(output,name),true);
                    int restoreStatus = EditConcentric(doc,driver,NumberValue(inputs,driver));
                    edits.Add(Row("parameter",driver,"value_mm",mm,"edit_status",editStatus,
                        "restore_status",restoreStatus,"edited",changed,"saved",save,
                        "restored",MeasureConcentric(doc,"restored "+driver)));
                }
                row["edits"] = edits;
                row["final_restored"] = MeasureConcentric(doc,"after final restoration");
                row["final_saved"] = Save(doc,CaseChild(output,"final-restored.SLDPRT"),true);
            } finally { Close(doc); }
            Check(Hash(baseline)==baselinePin,"Concentric edit changed the author archive");
            foreach (var edit in Array(row["edits"]).Select(MapValue))
                CheckConcentricSave(MapValue(edit["saved"]));
            CheckConcentricSave(MapValue(row["unchanged_saved"]));
            CheckConcentricSave(MapValue(row["final_saved"]));
            return;
        }

        MarkStage("saved_file_verification");
        string editPath = CaseChild(output,"concentric-edit.json");
        var prior = ConcentricPrior(editPath,row);
        Check(Convert.ToInt32(author["pid"]) != Convert.ToInt32(prior["pid"])
            && TextValue(prior,"author_sha256") == Hash(authorPath),"Concentric lifecycle has inconsistent earlier custody");
        row["edit_sha256"] = Hash(editPath);
        var saves = Array(prior["edits"]).Select(MapValue).Select(edit => MapValue(edit["saved"]))
            .Concat(new[]{MapValue(prior["unchanged_saved"]),MapValue(prior["final_saved"])});
        var reopened = new Dictionary<string,object>();
        foreach (var save in saves) {
            var savedPath = CheckConcentricSave(save);
            reopened.Add(TextValue(save,"file"), ReadConcentric(savedPath,TextValue(save,"sha256")));
        }
        Check(Hash(baseline)==baselinePin,"Concentric baseline changed during final reopen");
        row["reopened"] = reopened;
        MarkStage("healthy_control_after");
        row["healthy_control_after"] = Control("concentric after");
    }

    string CheckConcentricSave(Dictionary<string,object> save)
    {
        string name = TextValue(save,"file");
        Check(Path.GetFileName(name)==name,"Concentric save has a nonlocal name");
        string path = CaseChild(output,name);
        Check(Hash(path)==TextValue(save,"sha256"),"Concentric save changed after close");
        return path;
    }

    static Dictionary<string,object> ConcentricPrior(string path, Dictionary<string,object> current)
    {
        var prior = Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(path));
        Check(TextValue(prior,"configuration_sha256")==TextValue(current,"configuration_sha256")
            && Convert.ToInt32(prior["pid"])!=Convert.ToInt32(current["pid"]),
            "Concentric phase requires a fresh process and a pinned request");
        return prior;
    }

    static void RunConcentricConfigured(ISldWorks app,string repo,string output,string config,string phase)
    {
        CheckConcentricCase(config);
        Check(app != null && app.GetDocumentCount()==0 && !RoutineReadback,
            "Concentric phase requires an empty independently owned process");
        var run = new SolidWorksCapture(app,repo,output);
        var request = Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(config));
        string pin = Hash(config);
        var binary = System.Diagnostics.Process.GetProcessById(app.GetProcessID()).MainModule.FileVersionInfo.FileVersion;
        var row = Row("schema","kit.research.solidworks.concentric-phase.v1","phase",phase,
            "configuration_sha256",pin,"pid",app.GetProcessID(),"application_version",app.RevisionNumber(),
            "binary_version",binary);
        bool original = app.GetUserPreferenceToggle(10), complete = false;
        app.SetUserPreferenceToggle(10,false);
        try {
            run.MarkStage("preparation");
            run.ConcentricPhase(request,phase,row);
            Check(Hash(config)==pin && app.GetDocumentCount()==0,"Concentric phase changed request or retained a document");
            run.MarkStage("receipt_publication");
            using (var stream = new FileStream(CaseChild(output,phase+".json"),FileMode.CreateNew,FileAccess.Write,FileShare.None)) {
                byte[] bytes = Utf8.GetBytes(Json.Serialize(row)+"\n");
                stream.Write(bytes,0,bytes.Length);
                stream.Flush(true);
            }
            complete = true;
        } finally {
            try { run.FinishStages(phase,complete); }
            finally { app.SetUserPreferenceToggle(10,original); }
        }
    }
}
