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
        var Selection=(ISelectionMgr)Document.SelectionManager;
        var Picks=Enumerable.Range(1,Selection.GetSelectedObjectCount2(-1)).Select(Index=>new {
            mark=Selection.GetSelectedObjectMark(Index),
            type=(swSelectType_e)Selection.GetSelectedObjectType3(Index,-1)
        }).ToArray();
        var Sketch=Document.SketchManager.ActiveSketch as ISketch;
        string Result="not called";
        try {
            Check(Sketch!=null,"Sketch is not active");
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
        }
    }

    static void SelectSketchSegments(IModelDoc2 Document,ISketchSegment[] Segments)
    {
        Document.ClearSelection2(true);
        foreach(var Segment in Segments) Select(Segment,true);
    }
}
