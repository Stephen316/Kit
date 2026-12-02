using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    const string AnnotationRole = "outer_radius_mm";
    const string AnnotationMoved = "annotation-moved.SLDPRT";
    const string AnnotationRestored = "annotation-restored.SLDPRT";

    public static void CheckAnnotationCase(string path)
    {
        var row = Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(path));
        Check(TextValue(row,"schema") == "kit.research.solidworks.concentric-annotation.v1"
            && TextValue(row,"case") == "same_solid_circle_extrusion"
            && TextValue(row,"role") == AnnotationRole
            && Array(row["delta_sketch_mm"]).Select(value=>Convert.ToDouble(value))
                .SequenceEqual(new[]{2.5,-1.25,0.0}),
            "Annotation case must preserve the frozen discovery-only displacement");
    }

    Dictionary<string,object> AnnotationReading(IModelDoc2 doc, double[] targetLocal, bool offset)
    {
        var feature = Features(doc).Single(row => row.Name == ConcentricSketch && row.GetTypeName2() == "ProfileFeature");
        Check(doc.SketchManager.ActiveSketch == null,"Annotation reading requires a closed sketch on entry");
        doc.ClearSelection2(true);
        Check(feature.Select2(false,0),"Select the actual concentric sketch feature");
        doc.EditSketch();
        try {
            var sketch = (ISketch)doc.SketchManager.ActiveSketch;
            Check(sketch != null && ((IFeature)sketch).Name == ConcentricSketch,"Concentric sketch is not active");
            var transform = sketch.ModelToSketchTransform;
            var outer = Array(sketch.GetSketchSegments()).Cast<ISketchSegment>()
                .Where(segment=> !segment.ConstructionGeometry)
                .OrderByDescending(segment=>((ISketchArc)segment).GetRadius()).First();
            var display = ConcentricDisplay(doc,AnnotationRole);
            var dimension = (IDimension)display.GetDimension2(0);
            var annotation = display.GetAnnotation() as IAnnotation;
            Check(dimension.DrivenState==2 && annotation!=null && !annotation.IsDangling(),
                "The outer driving dimension annotation is unavailable or dangling");
            var attached = Array(annotation.GetAttachedEntities3()).OfType<ISketchSegment>().ToArray();
            Check(attached.Length==1 && Array(outer.GetID()).SequenceEqual(Array(attached[0].GetID())),
                "The active outer annotation does not return the exact outer sketch arc");
            var outerPosition = (double[])annotation.GetPosition();
            Check(outerPosition!=null && outerPosition.Length==3,"Missing active annotation position");
            var inner = ConcentricDisplay(doc,"inner_radius_mm").GetAnnotation() as IAnnotation;
            var innerPosition = inner == null ? null : inner.GetPosition() as double[];
            Check(innerPosition!=null && innerPosition.Length==3,"Missing unchanged inner annotation control position");
            var local = Transform(outerPosition,transform);
            double[] requested = targetLocal;
            if (offset) requested = new[]{local[0]+.0025,local[1]-.00125,local[2]};
            if (requested!=null) {
                var world = Transform(requested,transform.IInverse());
                Check(annotation.SetPosition2(world[0],world[1],world[2]),"Native API rejected the annotation position");
                outerPosition = (double[])annotation.GetPosition();
                Check(outerPosition!=null && outerPosition.Length==3,"Missing position after native annotation move");
                local = Transform(outerPosition,transform);
                attached = Array(annotation.GetAttachedEntities3()).OfType<ISketchSegment>().ToArray();
                Check(attached.Length==1 && Array(outer.GetID()).SequenceEqual(Array(attached[0].GetID())),
                    "Native annotation move changed the binding to the outer arc");
            }
            return Row("dimension_full_name",dimension.FullName,
                "annotation_name",annotation.GetName(),"arc_id",outer.GetID(),
                "attached_arc_id",attached[0].GetID(),"driver_value_mm",dimension.SystemValue*1000,
                "text_sketch_mm",Scale(local,1000),"text_world_mm",Scale(outerPosition,1000),
                "inner_text_sketch_mm",Scale(Transform(innerPosition,transform),1000),
                "requested_sketch_mm",requested==null?null:Scale(requested,1000));
        } finally {
            doc.ClearSelection2(true);
            if(doc.SketchManager.ActiveSketch!=null) doc.SketchManager.InsertSketch(true);
            Check(doc.SketchManager.ActiveSketch==null,"Could not exit the active annotation sketch");
        }
    }

    Dictionary<string,object> AnnotationReopen(string path, string pin)
    {
        Check(Hash(path)==pin,"Reopened annotation source differs from its save record");
        object status;
        var doc = Open(path,out status);
        try {
            var asOpened = MeasureConcentric(doc,"annotation archive as opened");
            var annotation = AnnotationReading(doc,null,false);
            Rebuild(doc);
            var rebuilt = MeasureConcentric(doc,"annotation archive rebuilt");
            return Row("open_status",status,"as_opened",asOpened,
                "annotation",annotation,"rebuilt",rebuilt,"rebuilt_annotation",AnnotationReading(doc,null,false));
        } finally {
            Close(doc);
            Check(Hash(path)==pin,"Reopen changed a saved annotation archive");
        }
    }

    void AnnotationPhase(string phase, Dictionary<string,object> request, Dictionary<string,object> row)
    {
        string source = CaseChild(output,"discovery-source.SLDPRT");
        string sourcePin = TextValue(request,"source_sha256");
        Check(Hash(source)==sourcePin,"Discovery source hash differs");
        row["source_sha256"] = sourcePin;
        if(phase=="concentric-annotation-edit") {
            MarkStage("healthy_control_before");
            row["healthy_control_before"] = Control("concentric annotation before");
            MarkStage("baseline_reopen");
            object status;
            var doc = Open(source,out status);
            try {
                row["open_status"] = status;
                Rebuild(doc);
                row["before_geometry"] = MeasureConcentric(doc,"annotation edit baseline");
                row["before"] = AnnotationReading(doc,null,false);
                MarkStage("edit_generation");
                row["moved"] = AnnotationReading(doc,null,true);
                Rebuild(doc);
                row["moved_geometry"] = MeasureConcentric(doc,"annotation moved");
                row["moved_saved"] = Save(doc,CaseChild(output,AnnotationMoved),true);
                var original = Array(MapValue(row["before"])["text_sketch_mm"])
                    .Select(v=>Convert.ToDouble(v)*.001).ToArray();
                row["restored"] = AnnotationReading(doc,original,false);
                Rebuild(doc);
                row["restored_geometry"] = MeasureConcentric(doc,"annotation restored");
                row["restored_saved"] = Save(doc,CaseChild(output,AnnotationRestored),true);
            } finally { Close(doc); }
            CheckConcentricSave(MapValue(row["moved_saved"]));
            CheckConcentricSave(MapValue(row["restored_saved"]));
        } else {
            MarkStage("saved_file_verification");
            string previous = CaseChild(output,"concentric-annotation-edit.json");
            var prior = ConcentricPrior(previous,row);
            row["edit_sha256"] = Hash(previous);
            foreach(string role in new[]{"moved","restored"}) {
                var saved = MapValue(prior[role+"_saved"]);
                row[role] = AnnotationReopen(CheckConcentricSave(saved),TextValue(saved,"sha256"));
            }
            MarkStage("healthy_control_after");
            row["healthy_control_after"] = Control("concentric annotation after");
        }
        Check(Hash(source)==sourcePin,"Annotation probe modified its immutable source");
    }

    static void RunAnnotationConfigured(ISldWorks app,string repo,string output,string config,string phase)
    {
        CheckAnnotationCase(config);
        Check(app!=null && app.GetDocumentCount()==0 && !RoutineReadback,"Annotation probe requires an empty owned process");
        var run = new SolidWorksCapture(app,repo,output);
        var request = Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(config));
        string pin = Hash(config);
        var binary = System.Diagnostics.Process.GetProcessById(app.GetProcessID()).MainModule.FileVersionInfo.FileVersion;
        var row = Row("schema","kit.research.solidworks.concentric-annotation-phase.v1","phase",phase,
            "configuration_sha256",pin,"pid",app.GetProcessID(),"application_version",app.RevisionNumber(),
            "binary_version",binary);
        bool original = app.GetUserPreferenceToggle(10), complete = false;
        app.SetUserPreferenceToggle(10,false);
        try {
            run.MarkStage("preparation");
            run.AnnotationPhase(phase,request,row);
            Check(Hash(config)==pin && app.GetDocumentCount()==0,"Annotation probe changed inputs or retained a document");
            run.MarkStage("receipt_publication");
            using(var stream=new FileStream(CaseChild(output,phase+".json"),FileMode.CreateNew,FileAccess.Write,FileShare.None)) {
                byte[] bytes=Utf8.GetBytes(Json.Serialize(row)+"\n");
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
