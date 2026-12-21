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
    sealed class SketchCommandSegment
    {
        public readonly int Type;
        public readonly string Id;
        public double[] PickPoint;

        public SketchCommandSegment(ISketchSegment Segment)
        {
            Type=Segment.GetType();
            Id=Json.Serialize(Segment.GetID());
        }
    }

    sealed class SketchCommandRoster
    {
        public readonly IFeature Owner;
        public readonly SketchCommandSegment[] Segments;
        public readonly bool GraphicsPicked;

        public SketchCommandRoster(IFeature Owner,SketchCommandSegment[] Segments,bool GraphicsPicked)
        {
            this.Owner=Owner;
            this.Segments=Segments;
            this.GraphicsPicked=GraphicsPicked;
        }
    }

    T RunSketchCommand<T>(IModelDoc2 Document,string Member,Func<T> Invoke,Func<T,bool> Accepted,
        int? UnmarkedSegments,params object[] Arguments)
    {
        return RunSketchCommandCore(Document,Member,Invoke,Accepted,UnmarkedSegments,null,Arguments);
    }

    T RunSketchCommand<T>(IModelDoc2 Document,ISketchSegment[] Segments,string Member,Func<T> Invoke,
        Func<T,bool> Accepted,params object[] Arguments)
    {
        return RunSelectedSketchCommand(Document,Segments,Member,Invoke,Accepted,Arguments);
    }

    T RunSelectedSketchCommand<T>(IModelDoc2 Document,ISketchSegment[] Segments,string Member,Func<T> Invoke,
        Func<T,bool> Accepted,object[] Arguments,Func<T> Alternate=null,Func<bool> Unchanged=null)
    {
        var View=Document.IActiveView;
        Check(View!=null,"Sketch command requires an active model view");
        bool Graphics=View.EnableGraphicsUpdate;
        var Manager=Document.SketchManager;
        bool Previous=Manager.AddToDB;
        try {
            if(Previous) Manager.AddToDB=false;
            View.EnableGraphicsUpdate=true;
            View.Activate();
            var Roster=SelectSketchSegments(Document,Segments);
            return RunSketchCommandCore(Document,Member,Invoke,Accepted,null,
                ()=>VerifySketchCommandRoster(Document,Roster),Arguments,Alternate,Unchanged);
        } finally {
            try { View.EnableGraphicsUpdate=Graphics; }
            finally { if(Previous) Manager.AddToDB=true; }
        }
    }

    T RunSketchCommandCore<T>(IModelDoc2 Document,string Member,Func<T> Invoke,Func<T,bool> Accepted,
        int? UnmarkedSegments,Func<object> VerifyRoster,object[] Arguments,
        Func<T> Alternate=null,Func<bool> Unchanged=null)
    {
        var Manager=Document.SketchManager;
        bool Previous=Manager.AddToDB;
        var View=Document.IActiveView;
        bool Graphics=View!=null && View.EnableGraphicsUpdate;
        var Selection=(ISelectionMgr)Document.SelectionManager;
        var Picks=Enumerable.Range(1,Selection.GetSelectedObjectCount2(-1)).Select(Index=>new {
            mark=Selection.GetSelectedObjectMark(Index),
            type=(swSelectType_e)Selection.GetSelectedObjectType3(Index,-1)
        }).ToArray();
        var Sketch=Manager.ActiveSketch as ISketch;
        string Result="not called";
        object FinalRoster=null;
        try {
            Check(Sketch!=null,"Sketch is not active");
            Check(app.UserControl && app.Visible && Document.Visible
                && Object.ReferenceEquals(app.IActiveDoc2,Document) && View!=null,
                "Sketch command requires a foreground active document and model view: application_visible="+app.Visible+
                " document_visible="+Document.Visible+" user_control="+app.UserControl+
                " background_control="+app.UserControlBackground);
            View.EnableGraphicsUpdate=true;
            if(VerifyRoster==null) View.Activate();
            Check(View.EnableGraphicsUpdate,"Sketch command requires graphics updates");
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
            if(VerifyRoster!=null) FinalRoster=VerifyRoster();
            var Value=Invoke();
            object Returned=Value;
            Result=Returned==null?"null":Returned is bool?Returned.ToString():
                Returned is System.Array?("array["+((System.Array)Returned).Length+"]"):"object returned";
            if(Returned is bool && !(bool)Returned && Alternate!=null) {
                Check(Unchanged(),"Rejected command changed native state; cannot retry");
                Check(Object.ReferenceEquals(app.IActiveDoc2,Document) && Manager.ActiveSketch!=null
                    && app.IsSame(NativeCast<IFeature>(Manager.ActiveSketch),NativeCast<IFeature>(Sketch))==(int)swObjectEquality.swObjectSame,
                    "Rejected command changed the active sketch");
                if(VerifyRoster!=null) FinalRoster=VerifyRoster();
                Value=Alternate();
                Result+="; native command return="+Value;
            }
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
                (FinalRoster==null?"":" final roster="+Json.Serialize(FinalRoster))+
                " return="+Result+" segments="+Segments+" HRESULT=0x"+Failure.HResult.ToString("X8")+" reason="+Failure.Message,Failure);
        } finally {
            try { if(View!=null) View.EnableGraphicsUpdate=Graphics; }
            finally { if(Previous) Manager.AddToDB=true; }
        }
    }

    void RunVerifiedSketchAction(IModelDoc2 Document,ISketchSegment[] Segments,string Member,int CommandId,
        Func<bool> Invoke,Func<bool> Completed,Func<bool> Unchanged,params object[] Arguments)
    {
        Func<bool,bool> Accepted=Result=> {
            if(!Result) return false;
            Check(Completed(),Member+" native command did not produce the requested state");
            return true;
        };
        Func<bool> Alternate=()=> {
            Check(app.IsCommandEnabled(CommandId),Member+" native command is disabled: "+CommandId);
            return Document.Extension.RunCommand(CommandId,"");
        };
        if(Segments==null)
            RunSketchCommandCore(Document,Member,Invoke,Accepted,null,null,Arguments,Alternate,Unchanged);
        else
            RunSelectedSketchCommand(Document,Segments,Member,Invoke,Accepted,Arguments,Alternate,Unchanged);
    }

    void SetSketchDynamicMirror(IModelDoc2 Document,ISketchSegment Axis,bool Enabled)
    {
        const int DynamicMirrorEntities=529;
        var Manager=Document.SketchManager;
        bool WasEnabled=Manager.GetDynamicMirror();
        if(!Enabled && !WasEnabled) return;
        Check(!Enabled || !WasEnabled,"Disable dynamic mirror before selecting a new axis");
        Check(!Enabled || Axis!=null && OptionalSketchInterface<ISketchLine>(Axis)!=null,
            "Enabling dynamic mirror requires a selected line");
        RunVerifiedSketchAction(Document,Enabled?new[]{Axis}:null,"SetDynamicMirror",DynamicMirrorEntities,
            ()=>Manager.SetDynamicMirror(Enabled),()=>Manager.GetDynamicMirror()==Enabled,
            ()=>Manager.GetDynamicMirror()==WasEnabled,Enabled);
    }

    static string SketchPathMembership(ISketchSegment[] Segments)
    {
        return String.Join(";",Segments.Select(Segment=>Segment.GetType()+":"+Json.Serialize(Segment.GetID()))
            .OrderBy(Identity=>Identity,StringComparer.Ordinal));
    }

    static string[] SketchPathMemberships(ISketch Sketch)
    {
        var Paths=Array(Sketch.GetSketchPaths()).Cast<ISketchPath>().ToArray();
        Check(Paths.Length==Sketch.GetSketchPathCount(),"Sketch path count differs");
        return Paths.Select(Path=> {
            var Members=Array(Path.GetSketchSegments()).Cast<ISketchSegment>().ToArray();
            Check(Members.Length==Path.GetSketchSegmentCount(),"Sketch path segment count differs");
            return SketchPathMembership(Members);
        }).OrderBy(Membership=>Membership,StringComparer.Ordinal).ToArray();
    }

    void MakeVerifiedSketchPath(IModelDoc2 Document,ISketchSegment[] Segments)
    {
        const int SketchCreateChain=617;
        var Manager=Document.SketchManager;
        var Sketch=Manager.ActiveSketch as ISketch;
        Check(Sketch!=null && !Sketch.Is3D() && Segments.Length>0,"Sketch paths require selected entities in an active planar sketch");
        var Before=SketchPathMemberships(Sketch);
        var Expected=Before.Concat(new[]{SketchPathMembership(Segments)}).OrderBy(Membership=>Membership,StringComparer.Ordinal).ToArray();
        RunVerifiedSketchAction(Document,Segments,"MakeSketchChain",SketchCreateChain,
            ()=>Manager.MakeSketchChain(),()=>SketchPathMemberships((ISketch)Manager.ActiveSketch).SequenceEqual(Expected),
            ()=>SketchPathMemberships((ISketch)Manager.ActiveSketch).SequenceEqual(Before));
    }

    object VerifySketchCommandRoster(IModelDoc2 Document,SketchCommandRoster Roster)
    {
        Check(Object.ReferenceEquals(app.IActiveDoc2,Document),"Active document differs before sketch command");
        var Sketch=Document.SketchManager.ActiveSketch as ISketch;
        int Same=(int)swObjectEquality.swObjectSame;
        Check(Sketch!=null && app.IsSame(NativeCast<IFeature>(Sketch),Roster.Owner)==Same,
            "Active sketch differs before sketch command");

        var Selection=(ISelectionMgr)Document.SelectionManager;
        var Actual=Enumerable.Range(1,Selection.GetSelectedObjectCount2(-1)).Select(Index=> {
            var Segment=Selection.GetSelectedObject6(Index,-1) as ISketchSegment;
            var Owner=Segment==null?null:Segment.GetSketch() as ISketch;
            var Feature=Owner==null?null:NativeCast<IFeature>(Owner);
            return new {
                index=Index,
                mark=Selection.GetSelectedObjectMark(Index),
                selection_type=Selection.GetSelectedObjectType3(Index,-1),
                segment_type=Segment==null?(int?)null:Segment.GetType(),
                id=Segment==null?null:Json.Serialize(Segment.GetID()),
                name=Segment==null?null:Segment.GetName(),
                pick_point=Segment==null || Index>Roster.Segments.Length || Roster.Segments[Index-1].PickPoint==null
                    ?null:SketchCommandPickPoint(Selection,Sketch,Index),
                owner=Feature==null?null:Feature.Name,
                same_owner=Feature!=null && app.IsSame(Feature,Roster.Owner)==Same
            };
        }).ToArray();
        if(Actual.Length!=Roster.Segments.Length || !Actual.Select((Pick,Index)=>
            Pick.mark==0 && Pick.selection_type==(int)swSelectType_e.swSelSKETCHSEGS && Pick.same_owner
            && Pick.segment_type==Roster.Segments[Index].Type && Pick.id==Roster.Segments[Index].Id
            && (Roster.Segments[Index].PickPoint==null || SketchCommandPointMatches(Pick.pick_point,Roster.Segments[Index].PickPoint))).All(Matches=>Matches))
            throw new InvalidOperationException("Final ordered sketch selection differs in "+Roster.Owner.Name+
                " expected="+Json.Serialize(Roster.Segments)+" actual="+Json.Serialize(Actual));
        var View=Document.IActiveView;
        Check(View!=null && View.EnableGraphicsUpdate,"Sketch command requires an active graphics view");
        return Row("application_visible",app.Visible,"document_visible",Document.Visible,
            "user_control",app.UserControl,"background_control",app.UserControlBackground,
            "frame_state",app.FrameState,"view_frame_state",View.FrameState,"view_handle",View.GetViewHWndx64(),
            "graphics_update",View.EnableGraphicsUpdate,"add_to_db",Document.SketchManager.AddToDB,
            "graphics_picked",Roster.GraphicsPicked,
            "segments",Actual);
    }

    static double[] SketchCommandPickPoint(ISelectionMgr Selection,ISketch Sketch,int Index)
    {
        return (Sketch.Is3D()?Selection.GetSelectionPoint2(Index,-1):Selection.GetSelectionPointInSketchSpace2(Index,-1)) as double[];
    }

    static bool SketchCommandPointMatches(double[] Actual,double[] Expected)
    {
        return Actual!=null && Actual.Length==3 && Expected.Length==3
            && Actual.Zip(Expected,(A,B)=>Math.Abs(A-B)<1e-8).All(Matches=>Matches);
    }

    static double[] SketchSegmentPickPoint(ISketchSegment Segment)
    {
        var Line=OptionalSketchInterface<ISketchLine>(Segment);
        if(Line!=null) {
            var First=Line.IGetStartPoint2(); var Last=Line.IGetEndPoint2();
            Check(First!=null && Last!=null,"Missing sketch line endpoints: "+Segment.GetName());
            var Start=V(First); var End=V(Last);
            Check(Start.All(CurveFinite) && End.All(CurveFinite) && Segment.GetLength()>0,
                "Invalid sketch line endpoints: "+Segment.GetName());
            return Start.Zip(End,(A,B)=>A+(B-A)/2).ToArray();
        }
        var Curve=Segment.GetCurve() as ICurve;
        if(Curve==null) return null;
        double Lower,Upper; bool Closed,Periodic;
        Check(Curve.GetEndParams(out Lower,out Upper,out Closed,out Periodic)
            && CurveFinite(Lower) && CurveFinite(Upper),"Get command segment parameter range: "+Segment.GetName());
        return CheckedCurveEvaluation(Curve.Evaluate2(Lower+(Upper-Lower)/2,0),0).Take(3).ToArray();
    }

    SketchCommandRoster SelectSketchSegments(IModelDoc2 Document,ISketchSegment[] Segments)
    {
        var Manager=Document.SketchManager;
        var Sketch=Manager.ActiveSketch as ISketch;
        Check(Sketch!=null,"Sketch segment selection requires an active sketch");
        var Identities=Segments.Select(Segment=>new SketchCommandSegment(Segment)).ToArray();
        string SketchName=NativeCast<IFeature>(Sketch).Name;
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
        var View=Document.IActiveView;
        Check(View!=null,"Reopened sketch requires an active model view");
        View.Activate();
        Document.SetPickMode();
        Check(Manager.ActiveSketch!=null && app.IsSame(NativeCast<IFeature>(Manager.ActiveSketch),NativeCast<IFeature>(Current))==(int)swObjectEquality.swObjectSame,
            "Default selection mode changed the active sketch");
        Document.ClearSelection2(true);
        Document.ViewZoomtofit2();
        View.GraphicsRedraw(new int[0]);
        var Selection=(ISelectionMgr)Document.SelectionManager;
        for(int Index=0;Index<Resolved.Length;Index++)
            Identities[Index].PickPoint=SketchSegmentPickPoint(Resolved[Index]);
        var ModelPoints=Identities.Select(Identity=>Identity.PickPoint==null?null:Current.Is3D()?Identity.PickPoint:
            Transform(Identity.PickPoint,Current.ModelToSketchTransform.IInverse())).ToArray();
        bool GraphicsPicked=ModelPoints.All(Point=>Point!=null);
        if(GraphicsPicked) {
            for(int Index=0;Index<Resolved.Length;Index++) {
                var Point=ModelPoints[Index];
                if(!Document.Extension.SelectByID2("","SKETCHSEGMENT",Point[0],Point[1],Point[2],Index!=0,0,null,
                    (int)swSelectOption_e.swSelectOptionDefault)
                    || !MatchesSketchCommandSelection(Selection,Index+1,Identities[Index],SketchName)) {
                    GraphicsPicked=false;
                    break;
                }
            }
        }
        if(!GraphicsPicked) Document.ClearSelection2(true);
        for(int Index=0;Index<Resolved.Length;Index++) {
            var Segment=Resolved[Index];
            string Name=Segment.GetName();
            Check(!String.IsNullOrEmpty(Name),"Command sketch segment has no selection name");
            var Point=Identities[Index].PickPoint;
            var ModelPoint=ModelPoints[Index];
            if(!GraphicsPicked) {
                var Data=Selection.CreateSelectData();
                Check(Data!=null,"Create command segment selection data: "+Name);
                Data.Mark=0;
                if(ModelPoint!=null) {
                    Data.X=ModelPoint[0]; Data.Y=ModelPoint[1]; Data.Z=ModelPoint[2];
                }
                Check(Segment.Select4(Index!=0,Data),"Select command sketch segment with native pick data: "+Name);
                Check(MatchesSketchCommandSelection(Selection,Index+1,Identities[Index],SketchName),
                    "Command sketch segment selection identity differs: "+Name);
            }
            if(Point!=null) {
                var ActualPoint=SketchCommandPickPoint(Selection,Current,Index+1);
                if(!SketchCommandPointMatches(ActualPoint,Point)) {
                    Check(Selection.SetSelectionPoint2(Index+1,-1,ModelPoint[0],ModelPoint[1],ModelPoint[2]),
                        "Set command sketch segment model-space pick point: "+Name);
                    ActualPoint=SketchCommandPickPoint(Selection,Current,Index+1);
                }
                Check(SketchCommandPointMatches(ActualPoint,Point),"Command sketch segment pick point differs: "+Name
                    +" expected="+Json.Serialize(Point)+" actual="+Json.Serialize(ActualPoint));
            }
        }
        return new SketchCommandRoster(NativeCast<IFeature>(Current),Identities,GraphicsPicked);
    }

    static bool MatchesSketchCommandSelection(ISelectionMgr Selection,int Index,SketchCommandSegment Identity,string SketchName)
    {
        if(Selection.GetSelectedObjectCount2(-1)!=Index || Selection.GetSelectedObjectMark(Index)!=0
            || Selection.GetSelectedObjectType3(Index,-1)!=(int)swSelectType_e.swSelSKETCHSEGS) return false;
        var Selected=Selection.GetSelectedObject6(Index,-1) as ISketchSegment;
        return Selected!=null && Selected.GetType()==Identity.Type
            && Json.Serialize(Selected.GetID())==Identity.Id
            && NativeCast<IFeature>(Selected.GetSketch()).Name==SketchName;
    }
}
