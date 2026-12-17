// SPDX-License-Identifier: MIT
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    static void CheckCreationOrder(Dictionary<string,object> Request)
    {
        Check(Request.Count==4 && TextValue(Request,"schema")=="kit-sketch-creation-order-request/1"
            && TextValue(Request,"role")=="authoring-control" && TextValue(Request,"recipe")=="P03CreationOrder"
            && Request["reverse_second"] is bool,"Invalid creation-order authoring request");
    }

    static ISketchPoint OrderPoint(ISketchSegment Segment,bool End,bool Reverse)
    {
        var Line=(ISketchLine)Segment;
        return End!=Reverse?Line.IGetEndPoint2():Line.IGetStartPoint2();
    }

    IModelDoc2 BuildCreationOrder(bool Second,bool Reverse,out object Plan,out object Returned)
    {
        IModelDoc2 Document=app.INewDocument2(template,0,0,0);
        Check(Document!=null,"New independent creation-order part");
        try {
            Units(Document,5);
            var Sketch=BeginSketch(Document,"XY",null);
            var Manager=Document.SketchManager;
            var Points=new[]{Vector(.013,.017,0),Vector(.054,.017,0),Vector(.054,.040,0),Vector(.013,.040,0)};
            var Order=Second?new[]{2,0,3,1}:new[]{0,1,2,3};
            var Edges=new ISketchSegment[4];
            var Calls=new List<object>();
            var Identities=new List<object>();
            bool Prior=Manager.AddToDB;
            try {
                Manager.AddToDB=true;
                foreach(int Index in Order) {
                    var Start=Points[Reverse?(Index+1)%4:Index];
                    var End=Points[Reverse?Index:(Index+1)%4];
                    ISketchSegment Edge=Manager.CreateLine(Start[0],Start[1],Start[2],End[0],End[1],End[2]);
                    Check(Edge!=null,"Create independent line");
                    Edges[Index]=Edge;
                    Calls.Add(Row("logical_edge",Index,"call","ISketchManager.CreateLine","arguments_m",Start.Concat(End).ToArray()));
                    Identities.Add(Row("logical_edge",Index,"returned_entity",IdentityEntity(Document,Edge),
                        "returned_start",IdentityEntity(Document,((ISketchLine)Edge).IGetStartPoint2()),
                        "returned_end",IdentityEntity(Document,((ISketchLine)Edge).IGetEndPoint2())));
                }
            } finally { Manager.AddToDB=Prior; }
            Check(!Manager.AddToDB,"Constraint authoring requires normal inference mode");
            for(int Index=0;Index<4;Index++) {
                Document.ClearSelection2(true);
                Select(OrderPoint(Edges[Index],true,Reverse));
                Select(OrderPoint(Edges[(Index+1)%4],false,Reverse),true);
                Document.SketchAddConstraints("sgCOINCIDENT");
            }
            for(int Index=0;Index<4;Index++) {
                Document.ClearSelection2(true);
                Select(Edges[Index]);
                Document.SketchAddConstraints(Index%2==0?"sgHORIZONTAL":"sgVERTICAL");
            }
            Document.ClearSelection2(true);
            Select(OrderPoint(Edges[0],false,Reverse));
            Document.SketchAddConstraints("sgFIXED");
            EdgeDimension(Document,Edges[0],"width_mm",.041);
            EdgeDimension(Document,Edges[1],"height_mm",.023);
            var Profile=EndSketch(Document,Sketch,"RectangleSketch");
            Extrusion(Document,Profile,"BlindBoss",false,.012,false,false);
            Rebuild(Document);
            Plan=Calls;
            Returned=Identities;
            return Document;
        } catch(Exception Failure) { CloseAfterFailure(Document,Failure); throw; }
    }

    static void RunCreationOrder(object Application,string Repository,string Output,string Manifest,Dictionary<string,object> Request)
    {
        CheckCreationOrder(Request);
        var Owned=Application as ISldWorks;
        Check(Owned!=null && Owned.GetDocumentCount()==0,"Creation-order requires empty owned process");
        string Pin=Hash(Manifest),Target=SketchOutputPaths.Child(Output,"SketchIdentity.json");
        var Paths=new[]{SketchOutputPaths.Child(Output,"CreationOrderA.SLDPRT"),SketchOutputPaths.Child(Output,"CreationOrderB.SLDPRT")};
        Check(!File.Exists(Target) && Paths.All(PathName=>!File.Exists(PathName)),"Creation-order requires unused outputs");
        var Run=new SolidWorksCapture(Owned,Repository,Output);
        var Before=Run.Control("before");
        var Results=new List<object>();
        bool Preference=Owned.GetUserPreferenceToggle(10);
        try {
            Owned.SetUserPreferenceToggle(10,false);
            for(int Index=0;Index<2;Index++) {
                bool Reverse=Index==1 && (bool)Request["reverse_second"];
                object Plan,Returned,Status;
                var Document=Run.BuildCreationOrder(Index==1,Reverse,out Plan,out Returned);
                object Saved;
                try { Saved=Run.Save(Document,Paths[Index],false); }
                finally { Run.Close(Document); }
                string SavedPin=Hash(Paths[Index]);
                Document=Run.Open(Paths[Index],out Status,true);
                try {
                    Check(Document.IsOpenedReadOnly(),"Creation-order inventory requires read-only reopen");
                    Rebuild(Document);
                    Results.Add(Row("sample",Index==0?"A":"B","file",Path.GetFileName(Paths[Index]),
                        "source_sha256",SavedPin,"save",Saved,"open_status",Status,
                        "planned_sequence",Plan,"author_returned_identity",Returned,
                        "measurements",Run.Measure(Document,"creation-order",true),"identity",Run.IdentityDocument(Document)));
                } finally { Run.Close(Document); }
                Check(Hash(Paths[Index])==SavedPin,"Creation-order inventory changed authored bytes");
            }
        } finally { Owned.SetUserPreferenceToggle(10,Preference); }
        var After=Run.Control("after");
        Check(Hash(Manifest)==Pin && Owned.GetDocumentCount()==0,"Creation-order input or document ownership changed");
        Write(Target,Row("schema","kit-sketch-identity-observation/1","manifest_sha256",Pin,
            "exact_application_build",Owned.RevisionNumber(),"process_id",Owned.GetProcessID(),
            "healthy_control_before",Before,"healthy_control_after",After,"results",Results,
            "native_to_archive_bijection",false,"native_acceptance","not_established"));
    }
}
