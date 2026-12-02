using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    const string RegionSource = "discovery-source.SLDPRT";
    const string RegionWhole = "whole-sketch.SLDPRT";
    const string RegionSelected = "selected-region.SLDPRT";
    const string RegionDepth = "selected-region-depth.SLDPRT";

    public static void CheckRegionControl(string path)
    {
        var request = Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(path));
        Check(TextValue(request,"schema") == "kit.research.solidworks.concentric-region.v1"
            && TextValue(request,"case") == "same_solid_circle_extrusion"
            && NumberValue(request,"depth_only_mm").CompareTo(21.625)==0,
            "Region contrast requires the frozen discovery case and depth edit");
    }

    bool IsOwnedRegion(ISketchRegion region, ISketch owner)
    {
        const int ObjectSame = 1;
        return region != null && app.IsSame(region.Sketch,owner) == ObjectSame;
    }

    static object[] RegionLoops(ISketchRegion region)
    {
        var loops = new List<object>();
        for (var loop = region.GetFirstLoop() as ILoop2; loop != null; loop = loop.GetNext() as ILoop2) {
            Check(loops.Count < 8,"Sketch region loop walk did not terminate");
            var edges = Array(loop.GetCoEdges()).Cast<ICoEdge>().Select(coedge => {
                var edge = coedge.GetEdge() as IEdge;
                var curve = edge.GetCurve() as ICurve;
                Check(curve != null && curve.IsCircle(),"Annular region edge is not circular");
                var circle = (double[])curve.CircleParams;
                var parameterization = edge.GetCurveParams3() as ICurveParamData;
                Check(circle.Length==7 && parameterization!=null,"Missing circular edge parameterization");
                return Row("center_mm",Scale(circle.Take(3).ToArray(),1000),
                    "axis",circle.Skip(3).Take(3).ToArray(),"radius_mm",circle[6]*1000,
                    "coedge_edge_same_sense",coedge.GetSense(),"edge_curve_same_sense",parameterization.Sense,
                    "circle_parameter_span",Math.Abs(parameterization.UMaxValue-parameterization.UMinValue));
            }).ToArray();
            loops.Add(Row("outer",loop.IsOuter(),"edges",edges));
        }
        return loops.ToArray();
    }

    object RegionMember(object value, ISketch sketch)
    {
        var region = value as ISketchRegion;
        if (region != null)
            return Row("kind","region","owner_matches",IsOwnedRegion(region,sketch),"loops",RegionLoops(region));
        var contour = value as ISketchContour;
        if (contour != null)
            return Row("kind","contour","owner_matches",app.IsSame(contour.Sketch,sketch)==1,
                "segment_ids",Array(contour.GetSketchSegments()).Cast<ISketchSegment>().Select(x=>x.GetID()).ToArray());
        return Row("kind","unobserved");
    }

    Dictionary<string,object> RegionModel(IModelDoc2 doc,string label)
    {
        var reading = MeasureConcentric(doc,label);
        var profile = Features(doc).Single(f=>f.Name==ConcentricSketch && f.GetTypeName2()=="ProfileFeature");
        var feature = Features(doc).Single(f=>f.Name==ConcentricBoss && f.GetTypeName2()=="Extrusion");
        var data = (IExtrudeFeatureData2)feature.GetDefinition();
        var sketch = (ISketch)profile.GetSpecificFeature2();
        var observedRegions = Array(sketch.GetSketchRegions()).Select(value=>RegionMember(value,sketch)).ToArray();
        reading["available_regions"] = observedRegions;
        Check(data.AccessSelections(doc,null),"Could not independently read accepted extrusion selections");
        try {
            var members = Array(data.Contours).Select(value=>RegionMember(value,sketch)).ToArray();
            Check(data.GetContoursCount()==members.Length,"Extrusion accepted contour count differs");
            reading["accepted_members"] = members;
        } finally { data.ReleaseSelectionAccess(); }
        return reading;
    }

    bool SelectRegion(IModelDoc2 doc, Dictionary<string,object> trace)
    {
        var profile = Features(doc).Single(f=>f.Name==ConcentricSketch && f.GetTypeName2()=="ProfileFeature");
        var feature = Features(doc).Single(f=>f.Name==ConcentricBoss && f.GetTypeName2()=="Extrusion");
        var data = (IExtrudeFeatureData2)feature.GetDefinition();
        Check(data.AccessSelections(doc,null),"Could not access existing blind extrusion selections");
        bool modified = false;
        var selection = (ISelectionMgr)doc.SelectionManager;
        bool original = selection.EnableContourSelection;
        try {
            var sketch = (ISketch)profile.GetSpecificFeature2();
            var candidates = Array(sketch.GetSketchRegions()).OfType<ISketchRegion>()
                .Where(region=>IsOwnedRegion(region,sketch) && RegionLoops(region).Length==2).ToArray();
            trace["annular_candidate_count"] = candidates.Length;
            if (candidates.Length != 1) return false;
            doc.ClearSelection2(true);
            selection.EnableContourSelection = true;
            var mark = selection.CreateSelectData();
            mark.Mark = 4;
            trace["selection_mark"] = mark.Mark;
            if (!candidates[0].Select2(false,mark)) return false;
            var selected = selection.GetSelectedObject6(1,4) as ISketchRegion;
            if (selection.GetSelectedObjectCount2(4)!=1 || !IsOwnedRegion(selected,sketch)) return false;
            trace["preselection"] = RegionMember(selected,sketch);
            data.Contours = new object[]{selected};
            modified = feature.ModifyDefinition(data,doc,null);
            trace["modify_definition_returned"] = modified;
            return modified;
        } finally {
            if (!modified) data.ReleaseSelectionAccess();
            selection.EnableContourSelection = original;
            doc.ClearSelection2(true);
        }
    }

    static bool CompleteAnnularLoops(Dictionary<string,object> member)
    {
        var loops = Array(member["loops"]).Select(MapValue).OrderBy(loop => (bool)loop["outer"]).ToArray();
        if (loops.Length != 2 || (bool)loops[0]["outer"] || !(bool)loops[1]["outer"]) return false;
        int orientation = 0;
        for (int i=0;i<loops.Length;i++) {
            var edges = Array(loops[i]["edges"]).Select(MapValue).ToArray();
            if (edges.Length!=1) return false;
            var edge = edges[0];
            var axis = (double[])edge["axis"];
            var center = (double[])edge["center_mm"];
            double radius = i==0 ? 3.25 : 8.75;
            if (center.Any(value=>Math.Abs(value)>1e-6) || Math.Abs(axis[0])>1e-6
                || Math.Abs(axis[1])>1e-6 || Math.Abs(Math.Abs(axis[2])-1)>1e-6
                || Math.Abs(NumberValue(edge,"radius_mm")-radius)>1e-6
                || Math.Abs(NumberValue(edge,"circle_parameter_span")-2*Math.PI)>1e-6) return false;
            orientation += Math.Sign(axis[2]) * ((bool)edge["coedge_edge_same_sense"] ? 1 : -1)
                * ((bool)edge["edge_curve_same_sense"] ? 1 : -1);
        }
        return orientation==0;
    }

    bool ExplicitRegion(Dictionary<string,object> reading)
    {
        var accepted = Array(reading["accepted_members"]).Select(MapValue).ToArray();
        return accepted.Length==1 && TextValue(accepted[0],"kind")=="region"
            && (bool)accepted[0]["owner_matches"] && CompleteAnnularLoops(accepted[0]);
    }

    string CheckRegionSave(string role, Dictionary<string,object> save)
    {
        string filename;
        switch (role) {
            case "whole_save": filename = RegionWhole; break;
            case "selected_save": filename = RegionSelected; break;
            case "depth_save": filename = RegionDepth; break;
            default: throw new InvalidOperationException("Unknown annular region receipt role");
        }
        Check(TextValue(save,"file")==filename,"Annular region receipt changed its archive basename");
        string path = CaseChild(output,filename);
        Check(Hash(path)==TextValue(save,"sha256"),"Annular region archive changed after close");
        return path;
    }

    Dictionary<string,object> ReopenRegion(string path,string pin)
    {
        Check(Hash(path)==pin,"Reopened region archive SHA-256 differs");
        object status;
        var doc = Open(path,out status);
        try {
            var initial = RegionModel(doc,"region contrast as opened");
            Rebuild(doc);
            return Row("open_status",status,"as_opened",initial,"rebuilt",RegionModel(doc,"region contrast rebuilt"));
        } finally {
            Close(doc);
            Check(Hash(path)==pin,"Reopen changed a region contrast archive");
        }
    }

    void RecordRegionContrast(string phase, Dictionary<string,object> request, Dictionary<string,object> row)
    {
        string source = CaseChild(output,RegionSource);
        string pin = TextValue(request,"source_sha256");
        Check(Hash(source)==pin,"Region contrast source SHA-256 differs");
        row["source_sha256"] = pin;
        if (phase=="concentric-region-edit") {
            row["healthy_control_before"] = Control("concentric region before");
            MarkStage("baseline_reopen");
            object status;
            var doc = Open(source,out status);
            try {
                row["open_status"] = status;
                Rebuild(doc);
                row["whole"] = RegionModel(doc,"whole sketch unchanged rebuild");
                row["whole_save"] = Save(doc,CaseChild(output,RegionWhole),true);
                var selection = Row("modify_definition_returned",false);
                row["selection"] = selection;
                MarkStage("edit_generation");
                bool modified = SelectRegion(doc,selection);
                if (modified) {
                    Rebuild(doc);
                    var selected = RegionModel(doc,"explicit annular region after rebuild");
                    row["selected"] = selected;
                    var whole = MapValue(row["whole"]);
                    bool wholeReportsRegion = Array(whole["accepted_members"]).Select(MapValue)
                        .Any(member=>TextValue(member,"kind")=="region");
                    if (ExplicitRegion(selected) && !wholeReportsRegion) {
                        row["selected_save"] = Save(doc,CaseChild(output,RegionSelected),true);
                        EditConcentric(doc,"depth_mm",NumberValue(request,"depth_only_mm"));
                        row["depth_only"] = RegionModel(doc,"explicit annular region with only depth edited");
                        Check(ExplicitRegion(MapValue(row["depth_only"])),"Depth changed the chosen annular region");
                        row["depth_save"] = Save(doc,CaseChild(output,RegionDepth),true);
                    }
                }
            } finally { Close(doc); }
            foreach (string key in new[]{"whole_save","selected_save","depth_save"}.Where(row.ContainsKey))
                CheckRegionSave(key,MapValue(row[key]));
        } else {
            MarkStage("saved_file_verification");
            string previous = CaseChild(output,"concentric-region-edit.json");
            var edit = ConcentricPrior(previous,row);
            row["edit_sha256"] = Hash(previous);
            var reopens = new Dictionary<string,object>();
            foreach (string key in new[]{"whole_save","selected_save","depth_save"}.Where(edit.ContainsKey)) {
                var saved = MapValue(edit[key]);
                var archive = CheckRegionSave(key,saved);
                reopens.Add(key,ReopenRegion(archive,TextValue(saved,"sha256")));
            }
            row["reopened"] = reopens;
            MarkStage("healthy_control_after");
            row["healthy_control_after"] = Control("concentric region after");
        }
        Check(Hash(source)==pin,"Region contrast modified the immutable discovery source");
    }

    static void RunRegionConfigured(ISldWorks app,string repo,string output,string config,string phase)
    {
        CheckRegionControl(config);
        Check(app!=null && app.GetDocumentCount()==0 && !RoutineReadback,"Region contrast requires an empty owned process");
        var run = new SolidWorksCapture(app,repo,output);
        var request = Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(config));
        string pin = Hash(config);
        var binary = System.Diagnostics.Process.GetProcessById(app.GetProcessID()).MainModule.FileVersionInfo.FileVersion;
        var row = Row("schema","kit.research.solidworks.concentric-region-phase.v1","phase",phase,
            "configuration_sha256",pin,"pid",app.GetProcessID(),"application_version",app.RevisionNumber(),
            "binary_version",binary);
        bool original = app.GetUserPreferenceToggle(10), complete = false;
        app.SetUserPreferenceToggle(10,false);
        try {
            run.MarkStage("preparation");
            run.RecordRegionContrast(phase,request,row);
            Check(Hash(config)==pin && app.GetDocumentCount()==0,"Region contrast changed inputs or retained a document");
            run.MarkStage("receipt_publication");
            using(var stream=new FileStream(CaseChild(output,phase+".json"),FileMode.CreateNew,FileAccess.Write,FileShare.None)) {
                byte[] bytes = Utf8.GetBytes(Json.Serialize(row)+"\n");
                stream.Write(bytes,0,bytes.Length);
                stream.Flush(true);
            }
            complete=true;
        } finally {
            try { run.FinishStages(phase,complete); }
            finally { app.SetUserPreferenceToggle(10,original); }
        }
    }
}
