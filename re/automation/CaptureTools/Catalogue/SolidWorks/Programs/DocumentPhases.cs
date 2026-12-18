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
    string documentConfigurationPath;

    static void CheckDocumentConfiguration(Dictionary<string,object> Case)
    {
        Check(Case.Count==5 && new[]{"recipe","document_kind","parameters","prerequisites","options"}.All(Case.ContainsKey),"Invalid document case fields");
        string Kind=TextValue(Case,"document_kind"), Recipe=TextValue(Case,"recipe");
        Check((Kind=="assembly" && (Recipe=="assembly-demonstrator" || Recipe=="assembly-component-state" || Recipe=="assembly-parallel-face-qualification" || Recipe=="assembly-coincident-face-qualification" || Recipe=="assembly-concentric-face-qualification" || Recipe=="assembly-perpendicular-face-qualification")) || (Kind=="drawing" && Recipe=="drawing-demonstrator"),"Unsupported document case");
        var Parameters=MapValue(Case["parameters"]); var Options=MapValue(Case["options"]);
        Check(Options.Count==1 && Options.ContainsKey("program"),"Invalid document options");
        var Program=MapValue(Options["program"]);
        object Variants;
        Check(Program["schema"] is int && (int)Program["schema"]==1 && TextValue(Program,"document_kind")==Kind &&
            Program.TryGetValue("variants",out Variants) && Array(Variants).Length==0,"Invalid document program");
        var Seen=new HashSet<string>(StringComparer.Ordinal);
        foreach(var Edit in Array(Program["edits"]).Cast<Dictionary<string,object>>()) {
            Check(Edit.Count==5 && new[]{"parameter","value","parameters","prerequisites","program"}.All(Edit.ContainsKey),"Invalid document edit");
            string Name=TextValue(Edit,"parameter");
            Check(Name.Length>0 && Name.All(c=>Char.IsLetterOrDigit(c) || c=='_') && Seen.Add(Name) && Parameters.ContainsKey(Name),"Invalid document edit name");
            var Changed=MapValue(Edit["parameters"]); var Edited=MapValue(Edit["program"]);
            Check(Changed.Count==Parameters.Count && Parameters.Keys.All(Changed.ContainsKey) && TextValue(Edited,"document_kind")==Kind,"Invalid edited document program");
            foreach(var Key in Parameters.Keys) Check(Json.Serialize(Changed[Key])==Json.Serialize(Key==Name?Edit["value"]:Parameters[Key]),"Document edit changed an unrelated parameter");
        }
        Check(Seen.Count>0 && Array(Case["prerequisites"]).Length>0,"Document case requires edits and pinned prerequisites");
        if(Recipe=="assembly-concentric-face-qualification") {
            Check(Parameters.Count==3 && Seen.SetEquals(new[]{"offset_mm"}),"Invalid concentric fixture controls");
            var First=MapValue(MapValue(Parameters["first_component"])["value"]);
            var Second=MapValue(MapValue(Parameters["second_component"])["value"]);
            Check(TextValue(First,"recipe")=="hole-simple" && TextValue(First,"case")=="54baa3c3f6a592a7" &&
                  TextValue(Second,"recipe")=="extrude-up-to" && TextValue(Second,"case")=="d32dc6a5ef970c6f" &&
                  new[]{First,Second}.All(Value=>TextValue(Value,"role")=="component" && TextValue(Value,"kind")=="part") &&
                  NumberValue(Parameters,"offset_mm")>=20 && NumberValue(Parameters,"offset_mm")<=80,"Invalid concentric fixture component or offset");
        }
        if(Recipe=="assembly-parallel-face-qualification" || Recipe=="assembly-coincident-face-qualification" || Recipe=="assembly-perpendicular-face-qualification") {
            Check(Parameters.Count==3 && Seen.SetEquals(new[]{"offset_mm"}),"Invalid mate fixture controls");
            var First=MapValue(MapValue(Parameters["first_component"])["value"]);
            var Second=MapValue(MapValue(Parameters["second_component"])["value"]);
            Check(TextValue(First,"recipe")=="P03" && TextValue(First,"case")=="127a95ceb3d5a43d" &&
                  TextValue(Second,"recipe")=="extrude-midplane" && TextValue(Second,"case")=="71a85157bb787e35" &&
                  new[]{First,Second}.All(Value=>TextValue(Value,"role")=="component" && TextValue(Value,"kind")=="part") &&
                  NumberValue(Parameters,"offset_mm")>=20 && NumberValue(Parameters,"offset_mm")<=80,"Invalid mate fixture component or offset");
        }
    }

    string DrawingDependency(Dictionary<string,object> Program, Dictionary<string,object> Parameters)
    {
        CheckPrerequisites(documentConfigurationPath);
        var Identity=MapValue(MapValue(Parameters[TextValue(Program,"model_parameter")])["value"]);
        var Pins=Array(configuredCase["prerequisites"]).Cast<Dictionary<string,object>>().Where(P=>new[]{"recipe","case","role","kind"}.All(K=>TextValue(P,K)==TextValue(Identity,K))).ToArray();
        Check(Pins.Length==1 && TextValue(Identity,"role")=="model" && new[]{"part","assembly"}.Contains(TextValue(Identity,"kind")),"Drawing model does not resolve uniquely");
        return PinnedInputPath(documentConfigurationPath,TextValue(Pins[0],"file"));
    }

    static string DocumentChild(string Parent,string Leaf)
    {
        Check(!String.IsNullOrEmpty(Leaf) && Leaf!="." && Leaf!=".." &&
            Leaf.IndexOfAny(Path.GetInvalidFileNameChars())<0 && !Path.IsPathRooted(Leaf) &&
            Leaf==Path.GetFileName(Leaf) && Leaf==Leaf.TrimEnd(' ','.'),"Invalid document child name");
        string Root=Path.GetFullPath(Parent).TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar);
        string Child=Path.GetFullPath(Root+Path.DirectorySeparatorChar+Leaf);
        Check(String.Equals(Path.GetDirectoryName(Child),Root,StringComparison.OrdinalIgnoreCase),
            "Document child escapes its directory");
        if(File.Exists(Child) || Directory.Exists(Child))
            Check((File.GetAttributes(Child)&FileAttributes.ReparsePoint)==0,"Document child is a reparse point");
        return Child;
    }

    IModelDoc2 BuildDocument(Dictionary<string,object> Program, Dictionary<string,object> Parameters)
    {
        if(TextValue(configuredCase,"document_kind")=="assembly") return BuildAssembly(documentConfigurationPath,Parameters);
        string ModelPath=DrawingDependency(Program,Parameters), Template=app.GetDocumentTemplate(3,"",0,0,0);
        Check(!String.IsNullOrEmpty(Template),"Missing drawing template");
        var Document=NativeAs<IModelDoc2>(app.INewDocument2(Template,0,0,0));
        Check(Document!=null && Document.GetType()==3,"Create drawing document");
        try { BuildDrawingDocument(Document,Program,ModelPath); return Document; }
        catch(Exception Failure) { CloseAfterFailure(Document,Failure); throw; }
    }

    Dictionary<string,object> MeasureDocument(IModelDoc2 Document,Dictionary<string,object> Parameters,string Label)
    {
        if(TextValue(configuredCase,"document_kind")=="drawing")
            CheckDrawingSources(Document,DrawingDependency(ProgramData(),Parameters),null,null);
        var Reading=TextValue(configuredCase,"document_kind")=="assembly"
            ? AssemblyMeasure(Document,documentConfigurationPath,Parameters,Label)
            : MeasureDrawingDocument(Document);
        Reading.Remove("label");
        return Reading;
    }

    void EditDocument(IModelDoc2 Document,Dictionary<string,object> Before,Dictionary<string,object> After,Dictionary<string,object> Program,string Parameter)
    {
        if(TextValue(configuredCase,"document_kind")=="drawing") {
            if(Parameter=="model")
                ReplaceDrawingSource(Document,DrawingDependency(Program,Before),DrawingDependency(Program,After));
            ApplyDrawingDocument(Document,Program);
            return;
        }
        if(Parameter=="offset_mm") AssemblyOffset(Document,documentConfigurationPath,Before,NumberValue(After,"offset_mm"));
        else if(Parameter=="fixed") SetAssemblyFixed(Document,AssemblyDependency(documentConfigurationPath,After,"second_component"),AssemblyFixedValue(After));
        else if(Parameter=="first_component") AssemblyReplace(Document,documentConfigurationPath,Before,After);
        else throw new InvalidOperationException("Unsupported assembly edit " + Parameter);
    }

    void DocumentFirst()
    {
        string Recipe=TextValue(configuredCase,"recipe"), DirectoryName=DocumentChild(output,Recipe);
        Directory.CreateDirectory(DirectoryName);
        MarkStage("healthy_control_before"); var Observed=Row("healthy_control_before",Control("before"));
        MarkStage("baseline_authoring"); var Program=ProgramData(); var Document=BuildDocument(Program,configuredParams);
        try {
            Observed["baseline"]=MeasureDocument(Document,configuredParams,"as built");
            if(TextValue(configuredCase,"document_kind")=="assembly") Observed["assembly_mate_identity"]=Row("baseline",AssemblyMateIdentity(Document,documentConfigurationPath,configuredParams));
            var Saved=Save(Document,DocumentChild(DirectoryName,Filename(Recipe,"baseline-a")),false);
            Write(DocumentChild(DirectoryName,"first.json"),Row("observations",Observed,"first_save",Saved,"authoring_process_id",app.GetProcessID()));
        } catch(Exception Failure) { CloseAfterFailure(Document,Failure); throw; }
        Close(Document); Check(app.GetDocumentCount()==0,"Document first phase retained a document");
    }

    void DocumentSecond()
    {
        string Recipe=TextValue(configuredCase,"recipe"), DirectoryName=DocumentChild(output,Recipe);
        var First=Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(DocumentChild(DirectoryName,"first.json")));
        Check(Convert.ToInt32(First["authoring_process_id"])!=app.GetProcessID(),"Document reopen requires a fresh process");
        var Observed=MapValue(First["observations"]); var Saves=new List<Dictionary<string,object>> {MapValue(First["first_save"])};
        var Program=ProgramData(); var Cases=new Dictionary<string,Dictionary<string,object>>();
        string A=Filename(Recipe,"baseline-a"), B=Filename(Recipe,"baseline-b"); Cases[A]=configuredParams; Cases[B]=configuredParams;
        Check(Hash(DocumentChild(DirectoryName,A))==TextValue(Saves[0],"sha256"),"Document baseline bytes changed");
        object Status; MarkStage("baseline_reopen"); var Document=Open(DocumentChild(DirectoryName,A),out Status);
        try {
            Observed["fresh_reopen"]=Row("open_status",Status,"measurements",MeasureDocument(Document,configuredParams,"as opened"));
            object ExistingMateIdentity;
            var MateIdentity=TextValue(configuredCase,"document_kind")=="assembly"
                ? (Observed.TryGetValue("assembly_mate_identity",out ExistingMateIdentity)?MapValue(ExistingMateIdentity):Row("baseline",Row("status","held","reason","identity absent from first phase"))) : null;
            if(MateIdentity!=null) Observed["assembly_mate_identity"]=MateIdentity;
            if(MateIdentity!=null) MateIdentity["fresh_reopen"]=AssemblyMateIdentity(Document,documentConfigurationPath,configuredParams);
            Rebuild(Document); Observed["unchanged_rebuild"]=MeasureDocument(Document,configuredParams,"unchanged rebuild");
            if(MateIdentity!=null) MateIdentity["unchanged_rebuild"]=AssemblyMateIdentity(Document,documentConfigurationPath,configuredParams);
            Saves.Add(Save(Document,DocumentChild(DirectoryName,B),true));
            var Edits=new List<object>(); var MateEdits=new List<object>(); MarkStage("edit_generation");
            foreach(var Edit in Array(Program["edits"]).Cast<Dictionary<string,object>>()) {
                string Parameter=TextValue(Edit,"parameter"), FileName=Filename(Recipe,"edit-"+Parameter+"-changed");
                var Changed=MapValue(Edit["parameters"]); var EditedProgram=MapValue(Edit["program"]);
                EditDocument(Document,configuredParams,Changed,EditedProgram,Parameter);
                var Reading=MeasureDocument(Document,Changed,"edited "+Parameter);
                var MateEdited=MateIdentity==null?null:AssemblyMateIdentity(Document,documentConfigurationPath,Changed);
                Saves.Add(Save(Document,DocumentChild(DirectoryName,FileName),true)); Cases[FileName]=Changed;
                EditDocument(Document,Changed,configuredParams,Program,Parameter);
                if(MateIdentity!=null) MateEdits.Add(Row("parameter",Parameter,"edited",MateEdited,"restored",AssemblyMateIdentity(Document,documentConfigurationPath,configuredParams)));
                Edits.Add(Row("parameter",Parameter,"value",Edit["value"],"edited",Reading,"restored",MeasureDocument(Document,configuredParams,"restored "+Parameter),"saved_file",FileName));
            }
            Observed["edits"]=Edits; Observed["variants"]=new object[0];
            if(MateIdentity!=null) MateIdentity["edits"]=MateEdits;
        } finally { Close(Document); }
        MarkStage("saved_file_verification"); var Reopened=new Dictionary<string,object>(); var MateReopened=new Dictionary<string,object>();
        foreach(var Saved in Saves) {
            string Name=TextValue(Saved,"file"), PathValue=DocumentChild(DirectoryName,Name);
            Check(Hash(PathValue)==TextValue(Saved,"sha256"),"Document bytes changed before reopen");
            Document=Open(PathValue,out Status);
            try { Rebuild(Document); var Reading=MeasureDocument(Document,Cases[Name],"reopened and rebuilt"); Reading["open_status"]=Status; Reopened[Name]=Reading; if(TextValue(configuredCase,"document_kind")=="assembly") MateReopened[Name]=AssemblyMateIdentity(Document,documentConfigurationPath,Cases[Name]); }
            finally { Close(Document); }
            Check(Hash(PathValue)==TextValue(Saved,"sha256"),"Document bytes changed on reopen");
        }
        Observed["reopened_files"]=Reopened; if(TextValue(configuredCase,"document_kind")=="assembly") MapValue(Observed["assembly_mate_identity"])["reopened_files"]=MateReopened; MarkStage("healthy_control_after"); Observed["healthy_control_after"]=Control("after");
        MarkStage("receipt_publication"); string Measurements=DocumentChild(DirectoryName,"measurements.json");
        var Binary=System.Diagnostics.Process.GetProcessById(app.GetProcessID()).MainModule.FileVersionInfo.FileVersion;
        Write(Measurements,Row("recipe_id",Recipe,"document_kind",TextValue(configuredCase,"document_kind"),"application","SOLIDWORKS 2026","exact_application_build",app.RevisionNumber(),"executable_file_version",Binary,"specifications_sha256",Hash(DocumentChild(DocumentChild(DocumentChild(repo,"re"),"automation"),"FeatureRecipeSpecs.json")),"authoring_process_id",First["authoring_process_id"],"reopen_process_id",app.GetProcessID(),"observations",Observed,"saves",Saves,"errors",new object[0]));
        Write(DocumentChild(DirectoryName,"receipt.json"),Row("recipe_id",Recipe,"measurements","measurements.json","measurement_receipt_sha256",Hash(Measurements),"native_files",Saves,"errors",0));
        Check(app.GetDocumentCount()==0,"Document second phase retained a document");
    }
}
