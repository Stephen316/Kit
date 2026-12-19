// SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
//
// This SPDX license identifier and copyright notice must not be
// removed, altered, or obscured. Doing so is a material breach of
// the PolyForm Strict License 1.0.0 and voids all licenses granted
// to you under it immediately and permanently.

using System;
using System.Collections.Generic;
using System.Linq;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    static bool IsCurveProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="reference_curve";
    }
    static void CheckCurveCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        string Recipe=TextValue(Case,"recipe"); string Method=Recipe=="curve-helix"?"helix":Recipe=="curve-spiral"?"spiral":Recipe=="curve-xyz"?"xyz":Recipe=="curve-composite"?"composite":Recipe=="curve-ref-points"?"ref-points":"";
        string Pin=Method=="helix"?"6064e80c45afc9e84f11b9d65ceac5e3b44da5dcaf6cae66dc57f32afcbe6364":Method=="spiral"?"a9a31895b4135b69cb114090bfe51d505f2780ccf7afb3833bd071abb4acdcc3":Method=="xyz"?"efc37ad0db29ef2ad35904b7ad3c4b510d63971ddfb90d38c89d3945ee310ac5":Method=="composite"?"65fb548b9d823afd3e0985ddabf0331ca82c596587aa23a22150b9df409a7b5b":"7d08ba944b6de7e0cc0649529d7b296a173587c7d56af90b1fcb35ebce9fe3bd";
        var Seed=Program["seed"] as Dictionary<string,object>;
        Check(Method!="" && MapValue(Case["parameters"]).Count==0 && Options.Count==4 && TextValue(Options,"basis")=="XY"
            && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline"
            && Program.Keys.OrderBy(Key=>Key).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"})
            && Program["schema"] is int && (int)Program["schema"]==1 && TextValue(Program,"recipe_sha256")==Pin
            && (Method=="helix" ? Seed!=null && Seed.Count==2 && TextValue(Seed,"kind")=="cylinder" && TextValue(Seed,"source_sha256")=="cedfbf9eabcac564ec8966a1c9cde50bb31b30e44eaa442e9c95ce7dbcebbcc1" : Method=="composite" || Method=="ref-points" ? Seed!=null && Seed.Count==2 && TextValue(Seed,"kind")=="block" && TextValue(Seed,"source_sha256")=="f08a4a1dea51c0b61ca84e11ff28d1d058eac440fcfaa4d9b27fb9dc25b546dd" : Program["seed"]==null)
            && Profile.Count==2 && TextValue(Profile,"kind")=="curve_source" && TextValue(Profile,"recipe")==Recipe
            && Op.Count==4 && TextValue(Op,"kind")=="reference_curve" && TextValue(Op,"method")==Method
            && TextValue(Op,"effect")==(Method=="helix" || Method=="composite" || Method=="ref-points"?"keeps":"none") && TextValue(Op,"feature_name")=="CurveFeature"
            && MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0,"Invalid reference curve contract");
    }
    void CurveBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        string Method=TextValue(MapValue(Program["operation"]),"method");
        if(Method=="helix") ProgramSeed(Document,Row("kind","cylinder","diameter_mm",20,"height_mm",10),"XY");
        if(Method=="composite" || Method=="ref-points") {
            ProgramSeed(Document,Row("kind","block","width_mm",40,"depth_mm",20,"height_mm",10),"XY");
            Document.ClearSelection2(true);
            if(Method=="composite") {
                var Edges=CurveSourceEdges(Document);
                for(int Index=0;Index<Edges.Length;Index++) ReferenceSelect(Document,Edges[Index],Index!=0,1);
                Check(Document.InsertCompositeCurve(),"Create composite reference curve");
            } else {
                var Points=CurveSourcePoints(Document);
                for(int Index=0;Index<Points.Length;Index++) ReferenceSelect(Document,Points[Index],Index!=0,1);
                Document.Insert3DSplineCurve(false);
            }
        } else if(Method!="xyz") {
            var Profile=ProgramProfile(Document,Row("kind","circle","support",Method=="helix"?"seed_top_face":"plane",
                "origin_mm",new[]{0.0,0.0,Method=="helix"?10.0:0.0},"diameter_mm",Method=="helix"?20:10),"XY","CurveProfile",false);
            Document.ClearSelection2(true); Check(Profile.Select2(false,0),"Select reference curve circle");
            Document.InsertHelix(false,true,false,false,Method=="helix"?2:3,.010,Method=="helix"?.002:.005,Method=="helix"?5:3,0,0);
        } else {
            Document.InsertCurveFileBegin();
            Check(Document.InsertCurveFilePoint(0,0,0) && Document.InsertCurveFilePoint(.010,.005,.005)
                && Document.InsertCurveFilePoint(.020,0,.010) && Document.InsertCurveFileEnd(),"Create XYZ reference curve");
        }
        Rebuild(Document);
        var Added=Features(Document).Where(Feature=>Feature.GetTypeName2()==(Method=="xyz"?"CurveInFile":Method=="composite"?"CompositeCurve":Method=="ref-points"?"3DSplineCurve":"Helix")).ToArray();
        Check(Added.Length==1 && Added[0].GetSpecificFeature2() is IReferenceCurve,"Create typed reference curve");
        Added[0].Name="CurveFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }
    IEdge[] CurveSourceEdges(IModelDoc2 Document)
    {
        return new[]{ReferenceEdge(Document,new[]{0.0,0.0,.010},new[]{.040,0.0,.010}),
            ReferenceEdge(Document,new[]{.040,0.0,.010},new[]{.040,.020,.010}),
            ReferenceEdge(Document,new[]{.040,.020,.010},new[]{0.0,.020,.010})};
    }
    IVertex[] CurveSourcePoints(IModelDoc2 Document)
    {
        return new[]{ReferenceVertex(Document,0,0,.010),ReferenceVertex(Document,.040,.020,.010)};
    }
    // reference curve features do not all fill the batch array, so the sized and iterated accessors are asked in turn
    static string SegmentKind(object Item) { return Item==null?"null":Item is IEdge?"edge":Item is ICurve?"curve":Item is ISketchSegment?"sketch":Item is IEntity?"entity":Item.GetType().Name; }
    IEdge[] WalkSegments(IReferenceCurve Ref,int Count,List<string> Seen,string Tag)
    {
        var Walked=new List<IEdge>(); if(Ref==null) { Seen.Add(Tag+" none"); return Walked.ToArray(); }
        for(var Edge=Ref.IGetFirstSegment();Edge!=null && Walked.Count<=Count;Edge=Ref.IGetNextSegment()) Walked.Add(Edge);
        Seen.Add(Tag+" typed walk "+Walked.Count); if(Walked.Count==Count) return Walked.ToArray();
        Walked.Clear();
        var Batch=Array(Ref.GetSegments()).OfType<IEdge>().ToArray(); Seen.Add(Tag+" batch "+Batch.Length); if(Batch.Length==Count) return Batch;
        for(var Item=Ref.GetFirstSegment();Item!=null && Walked.Count<=Count;Item=Ref.GetNextSegment()) { var Edge=Item as IEdge; Seen.Add(Tag+" walk "+SegmentKind(Item)); if(Edge==null) break; Walked.Add(Edge); }
        return Walked.ToArray();
    }
    // segment accessors differ by curve kind and document state, so each wrapper is tried, then a reselected feature, then a shown document
    IEdge[] ReferenceSegments(IModelDoc2 Document,IFeature Owner,int Count,List<string> Seen)
    {
        var Ref=NativeCast<IReferenceCurve>(Owner.GetSpecificFeature2());
        // hidden reference curves report a segment count but no segment edges in a background session
        Seen.Add("visible "+Ref.SetVisible(true)); Rebuild(Document);
        var Edges=WalkSegments(Ref,Count,Seen,"typed"); if(Edges.Length==Count) return Edges;
        Edges=WalkSegments(Owner.GetSpecificFeature() as IReferenceCurve,Count,Seen,"legacy"); if(Edges.Length==Count) return Edges;
        Document.ClearSelection2(true);
        if(Document.Extension.SelectByID2(Owner.Name,"REFCURVE",0,0,0,false,0,null,0)) {
            var Picked=NativeCast<ISelectionMgr>(Document.SelectionManager).GetSelectedObject6(1,-1) as IFeature;
            Edges=WalkSegments(Picked==null?null:Picked.GetSpecificFeature2() as IReferenceCurve,Count,Seen,"selected");
            Document.ClearSelection2(true); if(Edges.Length==Count) return Edges;
        } else Seen.Add("select failed");
        // reference curve edges are built with the document graphics, so a hidden document is shown for one redraw
        bool Shown=Document.Visible; Document.Visible=true; Document.GraphicsRedraw2(); Rebuild(Document);
        try { return WalkSegments(NativeCast<IReferenceCurve>(Owner.GetSpecificFeature2()),Count,Seen,"shown "+Shown); }
        finally { Document.Visible=Shown; }
    }
    Dictionary<string,object> CurveMeasure(IModelDoc2 Document,string Label,Dictionary<string,object> Program)
    {
        string Method=TextValue(MapValue(Program["operation"]),"method"); var Reading=Measure(Document,Label,false); var Part=NativeCast<IPartDoc>(Document);
        var Solids=Array(Part.GetBodies2(0,false)).Cast<IBody2>().ToArray(); Check(Solids.Length==(Method=="helix" || Method=="composite" || Method=="ref-points"?1:0) && Array(Part.GetBodies2(1,false)).Length==0,"Reference curve body census differs");
        Reading["surface_body_count"]=0; if(Solids.Length==1) Reading["result_body"]=MirrorBodyWitness(Solids[0],MirrorMass(Solids[0]));
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Owner=Tree.Single(Feature=>Feature.Name=="CurveFeature"); var Ref=NativeCast<IReferenceCurve>(Owner.GetSpecificFeature2());
        int Count=Ref.GetSegmentCount(); var Seen=new List<string>(); var Edges=ReferenceSegments(Document,Owner,Count,Seen);
        Check(Edges.Length>0 && Edges.Length==Count,"Reference curve segment census differs: "+Edges.Length+" segments of "+Count+" for "+Owner.GetTypeName2()+" seen "+string.Join("; ",Seen));
        var Targets=new[]{new[]{0.0,0,0},new[]{.010,.005,.005},new[]{.020,0,.010}};
        Reading["curve_segments"]=Edges.Select(Edge=> {
            var Curve=NativeCast<ICurve>(Edge.GetCurve()); var Param=Edge.GetCurveParams3(); Check(Param!=null && Param.UMaxValue>Param.UMinValue,"Reference curve trim differs");
            return Row("length_mm",Curve.GetLength3(Param.UMinValue,Param.UMaxValue)*1000,
                "samples_mm",Enumerable.Range(0,161).Select(Index=>((double[])Curve.Evaluate2(Param.UMinValue+(Param.UMaxValue-Param.UMinValue)*Index/160.0,0)).Take(3).Select(Value=>Value*1000).ToArray()).ToArray(),
                "closest_mm",Targets.Select(Target=>((double[])Edge.GetClosestPointOn(Target[0],Target[1],Target[2])).Take(3).Select(Value=>Value*1000).ToArray()).ToArray());
        }).ToArray();
        if(Method=="composite") {
            var Expected=CurveSourceEdges(Document); var Data=Owner.GetDefinition() as ICompositeCurveFeatureData;
            Check(Data!=null && Data.AccessSelections(NativeCast<ModelDoc2>(Document),null),"Access composite curve sources");
            try {
                object Types; var Sources=Array(Data.GetEntitiesToJoin(out Types));
                Reading["curve_controls"]=Row("source_count",Data.GetEntitiesToJoinCount(),"source_types",Types,
                    "source_equalities",Sources.Select(Item=>Expected.Select(Target=>app.IsSame(Item,Target)).ToArray()).ToArray());
            } finally { Data.ReleaseSelectionAccess(); }
        } else if(Method=="ref-points") {
            var Expected=CurveSourcePoints(Document); var Data=Owner.GetDefinition() as IReferencePointCurveFeatureData;
            Check(Data!=null && Data.AccessSelections(NativeCast<ModelDoc2>(Document),null),"Access reference point curve sources");
            try {
                object Types; var Sources=Array(Data.GetThroughPoints(out Types));
                Reading["curve_controls"]=Row("source_count",Data.GetThroughPointCount(),"source_types",Types,"closed",Data.ClosedCurve,
                    "source_equalities",Sources.Select(Item=>Expected.Select(Target=>app.IsSame(Item,Target)).ToArray()).ToArray());
            } finally { Data.ReleaseSelectionAccess(); }
        } else if(Method=="xyz") {
            var Data=Owner.GetDefinition() as IFreePointCurveFeatureData; Check(Data!=null,"XYZ point definition missing");
            Reading["curve_controls"]=Row("point_count",Data.GetPointCount(),"points_m",Data.PointArray);
        } else {
            var Data=Owner.GetDefinition() as IHelixFeatureData; Check(Data!=null,"Helix definition missing");
            Reading["curve_controls"]=Row("defined_by",Data.DefinedBy,"height_m",Data.Height,"pitch_m",Data.Pitch,"revolutions",Data.Revolution,
                "start_angle",Data.StartingAngle,"reverse",Data.ReverseDirection,"clockwise",Data.Clockwise,"taper",Data.Taper,"variable_pitch",Data.VariablePitch);
            var Profile=Tree.Single(Feature=>Feature.Name=="CurveProfile"); var Sketch=NativeCast<ISketch>(Profile.GetSpecificFeature2());
            Reading["curve_profile"]=Row("fully_defined",Sketch.GetConstrainedStatus()==3,"segments",Array(Sketch.GetSketchSegments()).Select(RelationEntity).ToArray());
        }
        return Reading;
    }
}
