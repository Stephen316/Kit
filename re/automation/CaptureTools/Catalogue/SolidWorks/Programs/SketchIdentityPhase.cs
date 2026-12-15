// SPDX-License-Identifier: MIT
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    public static void CheckSketchIdentity(string Manifest)
    {
        var Value=Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(Manifest));
        if(TextValue(Value,"schema")=="kit-sketch-creation-order-request/1") {
            CheckCreationOrder(Value);
            return;
        }
        Check(Value.Count==4 && TextValue(Value,"schema")=="kit-sketch-identity-request/1"
            && TextValue(Value,"role")=="discovery" && TextValue(Value,"split_receipt_sha256").Length==64,
            "Sketch identity requires a discovery selection receipt");
        var Samples=Array(Value["samples"]);
        Check(Samples.Length>0 && Samples.Length<=2,"Sketch identity supports one or two retained discovery inputs");
        var Seen=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach(var Sample in Samples.Select(MapValue)) {
            string Source=TextValue(Sample,"path");
            Check(Sample.Count==4 && TextValue(Sample,"role")=="discovery" && new[]{"P01","P03","P04"}.Contains(TextValue(Sample,"recipe")) && Path.IsPathRooted(Source)
                && Path.GetExtension(Source).Equals(".SLDPRT",StringComparison.OrdinalIgnoreCase)
                && Seen.Add(Path.GetFullPath(Source)) && Hash(Source)==TextValue(Sample,"sha256"),
                "Sketch identity input differs from retained discovery selection");
        }
    }

    public static void RunSketchIdentity(object Application,string Repository,string Output,string Manifest)
    {
        CheckSketchIdentity(Manifest);
        var Request=Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(Manifest));
        if(TextValue(Request,"schema")=="kit-sketch-creation-order-request/1") {
            RunCreationOrder(Application,Repository,Output,Manifest,Request);
            return;
        }
        var Owned=Application as ISldWorks;
        Check(Owned!=null && Owned.GetDocumentCount()==0,"Sketch identity requires an empty owned process");
        string Pin=Hash(Manifest), Target=SketchOutputPaths.Child(Output,"SketchIdentity.json");
        Check(!File.Exists(Target),"Sketch identity output already exists");
        var Run=new SolidWorksCapture(Owned,Repository,Output);
        var Before=Run.Control("before");
        var Results=new List<object>();
        foreach(var Sample in Array(Request["samples"]).Select(MapValue)) {
            string Source=TextValue(Sample,"path"); object Status;
            Check(Hash(Source)==TextValue(Sample,"sha256"),"Sketch identity source changed before open");
            var Document=Run.Open(Source,out Status,true);
            try {
                Check(Document.IsOpenedReadOnly(),"Sketch identity requires read-only open");
                Results.Add(Row("source_sha256",Hash(Source),"open_status",Status,
                    "identity",Run.IdentityDocument(Document)));
            } finally { Run.Close(Document); }
            Check(Hash(Source)==TextValue(Sample,"sha256"),"Sketch identity changed retained bytes");
        }
        var After=Run.Control("after");
        Check(Hash(Manifest)==Pin && Owned.GetDocumentCount()==0,"Sketch identity input or document ownership changed");
        Write(Target,Row("schema","kit-sketch-identity-observation/1","manifest_sha256",Pin,
            "exact_application_build",Owned.RevisionNumber(),
            "process_id",Owned.GetProcessID(),"healthy_control_before",Before,"healthy_control_after",After,
            "results",Results,"native_to_archive_bijection",false,"native_acceptance","not_established"));
    }
}
