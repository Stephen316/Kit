using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    static readonly string[] ReferenceRecipes={"ref-plane-three-points","ref-axis","ref-point","ref-csys","ref-com","ref-bounding-box","ref-mate-reference",
        "plane-coincident","plane-offset","plane-mid","plane-angle","plane-parallel","plane-perpendicular","plane-tangent","plane-projected","plane-view"};

    public static void CheckReferenceManifest(string Manifest)
    {
        var Root=Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(Manifest));
        Check(Root.Count==2 && Root.ContainsKey("cases") && Root.ContainsKey("schema_version") && Convert.ToInt32(Root["schema_version"])==1,"Invalid reference manifest");
        var Cases=Array(Root["cases"]); Check(Cases.Length>0 && Cases.Length<=128,"Reference batch size outside bounded domain");
        var Seen=new HashSet<string>();
        foreach(var Value in Cases) {
            var Case=MapValue(Value); string Id=TextValue(Case,"id"), Recipe=TextValue(Case,"recipe");
            Check(Case.Count==5 && Case.ContainsKey("parameters") && Case.ContainsKey("edit") && Case.ContainsKey("split"),"Invalid reference case fields");
            Check(System.Text.RegularExpressions.Regex.IsMatch(Id,"^[A-Za-z0-9_-]{1,48}$") && Seen.Add(Id),"Invalid reference case identity");
            Check(ReferenceRecipes.Contains(Recipe) && new[]{"discovery","holdout"}.Contains(TextValue(Case,"split")),"Unbound reference recipe or split");
            var Params=MapValue(Case["parameters"]); var Names=new List<string> {"seed_width_mm","seed_depth_mm","seed_height_mm"};
            if(Recipe=="plane-tangent" || Recipe=="plane-projected") Names=new List<string>{"seed_radius_mm","seed_height_mm"};
            if(Recipe=="plane-offset") Names.Add("offset_mm"); if(Recipe=="plane-angle") Names.Add("angle_deg");
            Check(Params.Keys.OrderBy(Name=>Name).SequenceEqual(Names.OrderBy(Name=>Name)),"Unexpected reference parameter fields");
            var Edit=MapValue(Case["edit"]); Check(Edit.Count==2 && Edit.ContainsKey("parameter") && Edit.ContainsKey("value"),"Invalid reference edit fields");
            string Edited=TextValue(Edit,"parameter"); Check(Params.ContainsKey(Edited),"Reference edit has no native owner");
            Check(Recipe!="plane-projected" || Edited=="seed_radius_mm","Projected plane edit requires the cylinder radius");
            foreach(var Name in Names) {
                foreach(var Number in Name==Edited?new[]{NumberValue(Params,Name),NumberValue(Edit,"value")}:new[]{NumberValue(Params,Name)}) {
                    double Lower=Name=="offset_mm"?.0001:.01, Upper=Name=="angle_deg"?179.99:1000;
                    Check((Name=="offset_mm"?Math.Abs(Number):Number)>=Lower && (Name=="offset_mm"?Math.Abs(Number):Number)<=Upper,"Reference input outside bounded domain");
                }
            }
            Check(NumberValue(Params,Edited)!=NumberValue(Edit,"value"),"Reference edit did not change input");
            if(Edited=="offset_mm") Check(NumberValue(Params,Edited)*NumberValue(Edit,"value")>0,"Reference offset sign edit is unsupported");
        }
    }

    Dictionary<string,object> ReferenceSave(IModelDoc2 Document,string DirectoryName,string Name,string Role)
    {
        var Saved=Save(Document,Path.Combine(DirectoryName,Name),Role!="baseline-a");
        Saved["role"]=Role; Saved["writer_process_id"]=app.GetProcessID();
        return Saved;
    }

    static void ReferenceRehash(string DirectoryName,IEnumerable<Dictionary<string,object>> Saves)
    {
        foreach(var Saved in Saves) {
            string FileName=Path.Combine(DirectoryName,TextValue(Saved,"file"));
            Saved["sha256"]=Hash(FileName); Saved["size_bytes"]=new FileInfo(FileName).Length;
        }
    }

    void ReferenceFirst(Dictionary<string,object> Case,string ManifestPin)
    {
        string DirectoryName=Path.Combine(output,TextValue(Case,"id"));
        Check(!Directory.Exists(DirectoryName),"Reference case output already exists"); Directory.CreateDirectory(DirectoryName);
        var Document=BuildReference(Case); var Saves=new List<Dictionary<string,object>>();
        Dictionary<string,object> Reading;
        try {
            Saves.Add(ReferenceSave(Document,DirectoryName,"A.SLDPRT","baseline-a"));
            Reading=MeasureReference(Document,TextValue(Case,"recipe"),"as built");
            Saves.Add(ReferenceSave(Document,DirectoryName,"A.step","baseline-step"));
            Saves.Add(ReferenceSave(Document,DirectoryName,"A.x_t","baseline-parasolid"));
        } finally { Close(Document); }
        ReferenceRehash(DirectoryName,Saves);
        Write(Path.Combine(DirectoryName,"first.json"),Row("case",Case,"manifest_sha256",ManifestPin,"observations",Row("baseline",Reading),"saves",Saves,
            "api_calls",referenceCalls,"authoring_process_id",app.GetProcessID()));
    }

    void ReferenceSecond(Dictionary<string,object> Case,string ManifestPin)
    {
        string DirectoryName=Path.Combine(output,TextValue(Case,"id"));
        var First=Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(Path.Combine(DirectoryName,"first.json")));
        Check(TextValue(First,"manifest_sha256")==ManifestPin && Json.Serialize(First["case"])==Json.Serialize(Case),"Reference inputs changed after authoring");
        Check(Convert.ToInt32(First["authoring_process_id"])!=app.GetProcessID(),"Reference reopen requires fresh process");
        var Saves=Array(First["saves"]).Cast<Dictionary<string,object>>().ToList();
        foreach(var Saved in Saves) Check(Hash(Path.Combine(DirectoryName,TextValue(Saved,"file")))==TextValue(Saved,"sha256"),"Reference baseline bytes changed");
        var Observations=MapValue(First["observations"]); string Recipe=TextValue(Case,"recipe");
        object Status; var Document=Open(Path.Combine(DirectoryName,"A.SLDPRT"),out Status);
        try {
            Observations["fresh_reopen"]=Row("open_status",Status,"measurements",MeasureReference(Document,Recipe,"fresh reopen"));
            Rebuild(Document); Observations["unchanged_rebuild"]=MeasureReference(Document,Recipe,"unchanged rebuild");
            var Edit=MapValue(Case["edit"]); string Name=TextValue(Edit,"parameter"), NativeName=Name=="seed_radius_mm"?"seed_diameter_mm":Name;
            var Dimension=Features(Document).SelectMany(Feature=>Dimensions(Feature)).Single(Found=>Found.Name==NativeName);
            Check(Dimension.DrivenState==2,"Reference parameter is not a native driving dimension");
            double Initial=Dimension.SystemValue;
            double Requested=NumberValue(Edit,"value")*(Name=="angle_deg"?Math.PI/180:Name=="seed_radius_mm"?.002:.001);
            if(Name=="offset_mm") Requested=Math.Abs(Requested);
            SetDrivingDimension(Document,Dimension,"Reference driving edit",Requested);
            Check(Math.Abs(Dimension.SystemValue-Requested)<1e-10,"Reference driving edit readback differs");
            Observations["edited"]=MeasureReference(Document,Recipe,"edited");
            Saves.Add(ReferenceSave(Document,DirectoryName,"E.SLDPRT","edited"));
            Saves.Add(ReferenceSave(Document,DirectoryName,"E.step","edited-step"));
            Saves.Add(ReferenceSave(Document,DirectoryName,"E.x_t","edited-parasolid"));
            SetDrivingDimension(Document,Dimension,"Reference driving restore",Initial);
            Observations["restored"]=MeasureReference(Document,Recipe,"restored");
            Saves.Add(ReferenceSave(Document,DirectoryName,"B.SLDPRT","baseline-b"));
            var Target=Features(Document).Single(Feature=>Feature.Name=="RecipeFeature");
            Check(Target.SetSuppression2(0,1,null),"Suppress reference feature"); Rebuild(Document);
            Observations["suppressed"]=Measure(Document,"suppressed",true);
            Check(Target.IsSuppressed(),"Reference suppression did not persist");
            Check(Target.SetSuppression2(1,1,null),"Unsuppress reference feature"); Rebuild(Document);
            Observations["unsuppressed"]=MeasureReference(Document,Recipe,"unsuppressed");
            Observations["native_edit"]=Row("parameter",Name,"full_name",Dimension.FullName,"initial_system_value",Initial,"edited_system_value",Requested,"restored_system_value",Dimension.SystemValue);
        } finally { Close(Document); }
        ReferenceRehash(DirectoryName,Saves);
        string Binary;
        using(var Owner=System.Diagnostics.Process.GetProcessById(app.GetProcessID()))
            Binary=System.Diagnostics.FileVersionInfo.GetVersionInfo(SolidOwner.ReadImage(Owner)).FileVersion;
        Write(Path.Combine(DirectoryName,"measurements.json"),Row("case",Case,"manifest_sha256",ManifestPin,"observations",Observations,"saves",Saves,
            "api_calls",First["api_calls"],"authoring_process_id",First["authoring_process_id"],"reopen_process_id",app.GetProcessID(),"application_build",app.RevisionNumber(),
            "executable_file_version",Binary));
    }

    void ReferenceThird(Dictionary<string,object> Case,string ManifestPin)
    {
        string DirectoryName=Path.Combine(output,TextValue(Case,"id")), PathName=Path.Combine(DirectoryName,"measurements.json");
        var Report=Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(PathName));
        Check(TextValue(Report,"manifest_sha256")==ManifestPin,"Reference inputs changed before archive reopen");
        Check(Convert.ToInt32(Report["authoring_process_id"])!=app.GetProcessID() && Convert.ToInt32(Report["reopen_process_id"])!=app.GetProcessID(),"Archive verification requires third fresh process");
        var Reopened=new Dictionary<string,object>();
        foreach(var Saved in Array(Report["saves"]).Cast<Dictionary<string,object>>()) {
            string FileName=TextValue(Saved,"file"), SavedPath=Path.Combine(DirectoryName,FileName);
            Check(Hash(SavedPath)==TextValue(Saved,"sha256"),"Reference artifact bytes changed before reopen");
            if(!FileName.EndsWith(".SLDPRT",StringComparison.Ordinal)) continue;
            Check(Convert.ToInt32(Saved["writer_process_id"])!=app.GetProcessID(),"Archive writer cannot verify its own output");
            object Status; var Document=Open(SavedPath,out Status);
            try {
                Rebuild(Document); var Reading=MeasureReference(Document,TextValue(Case,"recipe"),"archive reopen and rebuild");
                Reading["open_status"]=Status; Reading["role"]=Saved["role"]; Reading["process_id"]=app.GetProcessID();
                Reopened[FileName]=Reading;
            } finally { Close(Document); }
            Check(Hash(SavedPath)==TextValue(Saved,"sha256"),"Reference archive changed during verification");
        }
        MapValue(Report["observations"])["reopened_files"]=Reopened; Report["archive_reopen_process_id"]=app.GetProcessID();
        Write(PathName,Report);
        Write(Path.Combine(DirectoryName,"receipt.json"),Row("id",Case["id"],"measurement_receipt_sha256",Hash(PathName),"native_files",Report["saves"],"errors",0));
    }

    public static void RunReference(object Application,string Repository,string Output,string Manifest,string Phase)
    {
        CheckReferenceManifest(Manifest); Check(new[]{"first","second","third"}.Contains(Phase),"Invalid reference phase"); string Pin=Hash(Manifest);
        var Root=Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(Manifest));
        var Capture=new SolidWorksCapture((ISldWorks)Application,Repository,Output);
        Check(Capture.app.GetDocumentCount()==0,"Reference phase requires empty owned application");
        bool Preference=Capture.app.GetUserPreferenceToggle(10); Capture.app.SetUserPreferenceToggle(10,false);
        try {
            var Before=Capture.Control("before");
            foreach(var Case in Array(Root["cases"]).Cast<Dictionary<string,object>>()) {
                try {
                    if(Phase=="first") Capture.ReferenceFirst(Case,Pin);
                    else if(Phase=="second") Capture.ReferenceSecond(Case,Pin);
                    else Capture.ReferenceThird(Case,Pin);
                } catch(Exception Error) {
                    Directory.CreateDirectory(Output);
                    Write(Path.Combine(Output,Phase+"-failure.json"),Row("case_id",Case["id"],"manifest_sha256",Pin,"pid",Capture.app.GetProcessID(),"error",Error.ToString()));
                    throw;
                }
                Check(Capture.app.GetDocumentCount()==0 && Hash(Manifest)==Pin,"Reference phase changed input or document ownership");
                GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect(); GC.WaitForPendingFinalizers();
            }
            var After=Capture.Control("after");
            Write(Path.Combine(Output,Phase+"-controls.json"),Row("before",Before,"after",After,"application_build",Capture.app.RevisionNumber(),"pid",Capture.app.GetProcessID()));
        } finally { Capture.app.SetUserPreferenceToggle(10,Preference); }
    }
}
