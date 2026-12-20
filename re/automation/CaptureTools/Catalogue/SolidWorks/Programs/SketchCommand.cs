// SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
//
// This SPDX license identifier and copyright notice must not be
// removed, altered, or obscured. Doing so is a material breach of
// the PolyForm Strict License 1.0.0 and voids all licenses granted
// to you under it immediately and permanently.

using System;
using System.Linq;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public sealed partial class SolidWorksCapture
{
    static T RunSketchCommand<T>(IModelDoc2 Document,string Member,Func<T> Invoke,Func<T,bool> Accepted,
        int? UnmarkedSegments,params object[] Arguments)
    {
        var Manager=Document.SketchManager;
        bool Previous=Manager.AddToDB;
        var Selection=(ISelectionMgr)Document.SelectionManager;
        var Picks=Enumerable.Range(1,Selection.GetSelectedObjectCount2(-1)).Select(Index=>new {
            mark=Selection.GetSelectedObjectMark(Index),
            type=(swSelectType_e)Selection.GetSelectedObjectType3(Index,-1)
        }).ToArray();
        var Sketch=Manager.ActiveSketch as ISketch;
        string Result="not called";
        try {
            Check(Sketch!=null,"Sketch is not active");
            if(Previous) Manager.AddToDB=false;
            if(UnmarkedSegments.HasValue) {
                Check(Picks.Length==UnmarkedSegments.Value && Picks.All(Pick=>
                    Pick.type==swSelectType_e.swSelSKETCHSEGS),"Unexpected sketch segment selection");
                for(int Index=1;Index<=Picks.Length;Index++) {
                    if(Selection.GetSelectedObjectMark(Index)!=0)
                        Check(Selection.SetSelectedObjectMark(Index,0,(int)swSelectionMarkAction_e.swSelectionMarkSet),
                            "Set unmarked sketch segment selection");
                    Check(Selection.GetSelectedObjectMark(Index)==0,"Sketch segment selection mark differs");
                }
            }
            var Value=Invoke();
            object Returned=Value;
            Result=Returned==null?"null":Returned is bool?Returned.ToString():
                Returned is System.Array?("array["+((System.Array)Returned).Length+"]"):"object returned";
            Check(Accepted(Value),"Command returned a rejected result");
            return Value;
        } catch(Exception Failure) {
            string Segments="unavailable";
            try {
                if(Sketch!=null) Segments=Json.Serialize(Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>()
                    .Select(Segment=>Row("id",Segment.GetID(),"type",(swSketchSegments_e)Segment.GetType(),
                        "construction",Segment.ConstructionGeometry)).ToArray());
            } catch(System.Runtime.InteropServices.COMException) {}
            throw new InvalidOperationException(Member+" arguments="+Json.Serialize(Arguments)+
                " active sketch="+(Sketch!=null)+" selection="+Json.Serialize(Picks.Select(Pick=>
                    Row("mark",Pick.mark,"type",Pick.type.ToString(),"type_code",(int)Pick.type)).ToArray())+
                " return="+Result+" segments="+Segments+" HRESULT=0x"+Failure.HResult.ToString("X8")+" reason="+Failure.Message,Failure);
        } finally { if(Previous) Manager.AddToDB=true; }
    }

    static void SelectSketchSegments(IModelDoc2 Document,ISketchSegment[] Segments)
    {
        var Manager=Document.SketchManager;
        var Sketch=Manager.ActiveSketch as ISketch;
        Check(Sketch!=null,"Sketch segment selection requires an active sketch");
        var Identities=Segments.Select(Segment=>new {
            Type=Segment.GetType(), Id=Json.Serialize(Segment.GetID())
        }).ToArray();
        string SketchName=NativeCast<IFeature>(Sketch).Name;
        bool Previous=Manager.AddToDB;
        try {
            if(Previous) Manager.AddToDB=false;
            if(!Sketch.Is3D()) {
                Document.ClearSelection2(true);
                Manager.InsertSketch(true);
                Check(Manager.ActiveSketch==null,"Close sketch before command selection");
                Check(Document.Extension.SelectByID2(SketchName,"SKETCH",0,0,0,false,0,null,0),
                    "Select sketch for command edit session");
                Document.EditSketch();
            }
            var Current=Manager.ActiveSketch as ISketch;
            Check(Current!=null && NativeCast<IFeature>(Current).Name==SketchName,
                "Sketch segment selection changed owning sketch");
            var Available=Array(Current.GetSketchSegments()).Cast<ISketchSegment>().ToArray();
            var Resolved=Identities.Select(Identity=> {
                var Matches=Available.Where(Segment=>Segment.GetType()==Identity.Type
                    && Json.Serialize(Segment.GetID())==Identity.Id).ToArray();
                Check(Matches.Length==1,"Command segment identity must resolve uniquely in the active sketch");
                return Matches[0];
            }).ToArray();
            Document.ClearSelection2(true);
            var Selection=(ISelectionMgr)Document.SelectionManager;
            for(int Index=0;Index<Resolved.Length;Index++) {
                var Segment=Resolved[Index];
                string Name=Segment.GetName();
                Check(!String.IsNullOrEmpty(Name),"Command sketch segment has no selection name");
                var Point=new double[3];
                var Curve=Segment.GetCurve() as ICurve;
                if(Curve!=null) {
                    double Start,End; bool Closed,Periodic;
                    Check(Curve.GetEndParams(out Start,out End,out Closed,out Periodic)
                        && CurveFinite(Start) && CurveFinite(End),"Get command segment parameter range: "+Name);
                    Point=CheckedCurveEvaluation(Curve.Evaluate2(Start+(End-Start)/2,0),0);
                }
                Check(Document.Extension.SelectByID2(Name,"SKETCHSEGMENT",Point[0],Point[1],Point[2],Index!=0,0,null,0),
                    "Select command sketch segment by name: "+Name);
                var Selected=Selection.GetSelectedObject6(Index+1,-1) as ISketchSegment;
                Check(Selection.GetSelectedObjectCount2(-1)==Index+1
                    && Selection.GetSelectedObjectMark(Index+1)==0
                    && Selected!=null && Selected.GetType()==Identities[Index].Type
                    && Json.Serialize(Selected.GetID())==Identities[Index].Id
                    && NativeCast<IFeature>(Selected.GetSketch()).Name==SketchName,
                    "Command sketch segment selection identity differs: "+Name);
            }
        } finally { if(Previous) Manager.AddToDB=true; }
    }
}
