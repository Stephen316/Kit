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
    readonly List<Dictionary<string,object>> programCalls=new List<Dictionary<string,object>>();

    string ProgramCall(string Method,string Variant,params object[] Arguments)
    {
        var Call=Row("method",Method,"variant",Variant,"arguments",Arguments);
        programCalls.Add(Call);
        return Json.Serialize(Call);
    }

    IModelDoc2 BuildCase(Dictionary<string,object> Program,Dictionary<string,object> Options)
    {
        programCalls.Clear();
        var Document=BuildProgram(Program,TextValue(Options,"basis"),Convert.ToInt32(Options["direction"])==-1);
        try { Units(Document,TextValue(Options,"variant")=="units-inch"?3:5); return Document; }
        catch(Exception failure) { CloseAfterFailure(Document,failure); throw; }
    }

    void ProgramFirst()
    {
        RunProgramPhase(ProgramFirstCore);
    }

    void ProgramSecond()
    {
        RunProgramPhase(ProgramSecondCore);
    }

    static bool UsesBoundarySelections(Dictionary<string,object> Program)
    {
        object Value;
        if(!Program.TryGetValue("operation",out Value)) return false;
        var Operation=MapValue(Value);
        string Kind=TextValue(Operation,"kind");
        return Kind=="boundary_pair" || (Kind=="square_patch" && TextValue(Operation,"method")=="boundary")
            || (Kind=="feature_insert" && TextValue(Operation,"member")=="FeatureFillPattern");
    }

    void RunProgramPhase(Action Phase)
    {
        if(UsesBoundarySelections(ProgramData())) WithVisiblePartContext(Frame=>Phase());
        else Phase();
    }

    void ProgramFirstCore()
    {
        string Recipe=TextValue(configuredCase,"recipe"), DirectoryName=Path.Combine(output,Recipe);
        Directory.CreateDirectory(DirectoryName);
        MarkStage("healthy_control_before");
        var Observed=Row("healthy_control_before",Control("before"));
        MarkStage("baseline_authoring");
        var Program=ProgramData();
        var Document=BuildCase(Program,configuredOptions);
        try {
            var Baseline=ProgramMeasure(Document,"as built",Program);
            if(programCalls.Count!=0) Baseline["authoring_api_calls"]=programCalls.ToArray();
            Observed["baseline"]=Baseline;
            var Saved=Save(Document,Path.Combine(DirectoryName,Filename(Recipe,"baseline-a")),false);
            Write(Path.Combine(DirectoryName,"first.json"),Row("observations",Observed,"first_save",Saved,"authoring_process_id",app.GetProcessID()));
        } catch(Exception failure) {
            try { CloseAfterFailure(Document,failure); }
            finally { System.Runtime.ExceptionServices.ExceptionDispatchInfo.Capture(failure).Throw(); }
            throw;
        }
        Close(Document);
        Check((DesktopRetain ? app.GetDocumentCount()==DesktopRetained.Count : app.GetDocumentCount()==0),"Recipe first phase retained a document");
    }

    void ProgramSecondCore()
    {
        string Recipe=TextValue(configuredCase,"recipe"), DirectoryName=Path.Combine(output,Recipe);
        var First=Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(Path.Combine(DirectoryName,"first.json")));
        Check(RoutineReadback || Convert.ToInt32(First["authoring_process_id"])!=app.GetProcessID(),"Recipe reopen requires a fresh process");
        var Observed=MapValue(First["observations"]);
        var Saves=new List<Dictionary<string,object>> { MapValue(First["first_save"]) };
        var Programs=new Dictionary<string,Dictionary<string,object>>();
        var Program=ProgramData();
        Programs[Filename(Recipe,"baseline-a")]=Program;
        Programs[Filename(Recipe,"baseline-b")]=Program;
        string Baseline=Path.Combine(DirectoryName,Filename(Recipe,"baseline-a"));
        string BaselinePin=TextValue(Saves[0],"sha256"), Opened;
        var Edits=new List<object>();
        var Variants=new List<object>();
        object Status;
        MarkStage("baseline_reopen");
        var Document=OpenSaved(Baseline,BaselinePin,out Status,out Opened);
        try {
            Observed["fresh_reopen"]=Row("open_status",Status,"measurements",ProgramMeasure(Document,"as opened",Program));
            Rebuild(Document);
            Observed["unchanged_rebuild"]=ProgramMeasure(Document,"unchanged rebuild",Program);
            Saves.Add(Save(Document,Path.Combine(DirectoryName,Filename(Recipe,"baseline-b")),true));
            MarkStage("edit_generation");
            foreach(var Edit in Array(Program["edits"]).Cast<Dictionary<string,object>>()) {
                string Parameter=TextValue(Edit,"parameter");
                double Value=NumberValue(Edit,"value");
                string Suffix="edit-"+Parameter+"-"+Value.ToString("R",System.Globalization.CultureInfo.InvariantCulture);
                string FileName=Filename(Recipe,Suffix);
                var EditedProgram=MapValue(Edit["program"]);
                // features that consume other features' results can regenerate one rebuild behind a driver edit, so edits settle with a second rebuild
                ProgramEdit(Document,Program,Parameter,Value); Rebuild(Document);
                var Changed=ProgramMeasure(Document,Suffix,EditedProgram);
                Saves.Add(Save(Document,Path.Combine(DirectoryName,FileName),true));
                Programs[FileName]=EditedProgram;
                ProgramEdit(Document,Program,Parameter,NumberValue(configuredParams,Parameter)); Rebuild(Document);
                Edits.Add(Row("parameter",Parameter,"value",Value,"edited",Changed,"restored",ProgramMeasure(Document,"restored "+Parameter,Program),"saved_file",FileName));
            }
        } catch(Exception failure) {
            var CurveFailure=failure.Data["curve_geometry_failure"] as Dictionary<string,object>;
            if(CurveFailure!=null && TextValue(CurveFailure,"label")=="unchanged rebuild" && Observed.ContainsKey("fresh_reopen"))
                CurveFailure["fresh_reopen"]=Observed["fresh_reopen"];
            throw;
        } finally { CloseSaved(Document,Baseline,Opened,BaselinePin); }
        MarkStage("variant_generation");
        foreach(var Variant in Array(Program["variants"]).Cast<Dictionary<string,object>>()) {
            string Name=TextValue(Variant,"name"), FileName=Filename(Recipe,Name);
            var VariantProgram=MapValue(Variant["program"]);
            Document=BuildCase(VariantProgram,MapValue(Variant["options"]));
            try {
                var Reading=ProgramMeasure(Document,Name,VariantProgram);
                if(programCalls.Count!=0) Reading["authoring_api_calls"]=programCalls.ToArray();
                Variants.Add(Row("variant",Name,"reading",Reading));
                Saves.Add(Save(Document,Path.Combine(DirectoryName,FileName),false));
                Programs[FileName]=VariantProgram;
            } finally { Close(Document); }
        }
        Observed["edits"]=Edits;
        Observed["variants"]=Variants;
        var Reopened=new Dictionary<string,object>();
        MarkStage("saved_file_verification");
        foreach(var Saved in Saves) {
            string FileName=TextValue(Saved,"file"), SavedPath=Path.Combine(DirectoryName,FileName);
            string SavedPin=TextValue(Saved,"sha256");
            Document=OpenSaved(SavedPath,SavedPin,out Status,out Opened);
            try {
                Rebuild(Document);
                var Reading=ProgramMeasure(Document,"reopened and rebuilt",Programs[FileName]);
                Reading["open_status"]=Status;
                Reopened[FileName]=Reading;
            } finally { CloseSaved(Document,SavedPath,Opened,SavedPin); }
        }
        Observed["reopened_files"]=Reopened;
        MarkStage("healthy_control_after");
        Observed["healthy_control_after"]=Control("after");
        MarkStage("receipt_publication");
        string Measurements=Path.Combine(DirectoryName,"measurements.json");
        var Binary=System.Diagnostics.Process.GetProcessById(app.GetProcessID()).MainModule.FileVersionInfo.FileVersion;
        Write(Measurements,Row("recipe_id",Recipe,"application","SOLIDWORKS 2026","exact_application_build",app.RevisionNumber(),
            "executable_file_version",Binary,"specifications_sha256",Hash(Path.Combine(repo,"re","automation","FeatureRecipeSpecs.json")),
            "written_recipe_sha256",Program["recipe_sha256"],"authoring_origin","Independently authored from a source pinned written recipe through typed native operations",
            "world_basis",configuredOptions["basis"],"authoring_process_id",First["authoring_process_id"],"reopen_process_id",app.GetProcessID(),
            "observations",Observed,"saves",Saves,"errors",new object[0]));
        Write(Path.Combine(DirectoryName,"receipt.json"),Row("recipe_id",Recipe,"measurements","measurements.json",
            "measurement_receipt_sha256",Hash(Measurements),"native_files",Saves,"errors",0));
        Check((DesktopRetain ? app.GetDocumentCount()==DesktopRetained.Count : app.GetDocumentCount()==0),"Recipe second phase retained a document");
    }
}
