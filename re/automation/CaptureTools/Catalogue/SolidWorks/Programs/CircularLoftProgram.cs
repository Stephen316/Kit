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
    static bool IsCircularLoftProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="circular_loft";
    }
    static void CheckCircularLoftCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        string Recipe=TextValue(Case,"recipe"); string Method=Recipe=="loft-thin"?"thin":Recipe=="loft-centerline"?"centerline":"";
        string Pin=Method=="thin"?"0744fa9a06bd847b4cc2e995a89e1e4a44c9336bf96f0df1c90d61da3f0bd94c":"32cce03eb73e9f4d7cc58352735bc79a39199993f8bc0b83f3c937ce31f6bca5";
        Check(Method!="" && MapValue(Case["parameters"]).Count==0 && Options.Count==4 && TextValue(Options,"basis")=="XY"
            && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline"
            && Program.Keys.OrderBy(Key=>Key).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"})
            && Program["schema"] is int && (int)Program["schema"]==1 && TextValue(Program,"recipe_sha256")==Pin && Program["seed"]==null
            && Profile.Count==2 && TextValue(Profile,"kind")=="loft_circles" && TextValue(Profile,"recipe")==Recipe
            && Op.Count==4 && TextValue(Op,"kind")=="circular_loft" && TextValue(Op,"method")==Method
            && TextValue(Op,"effect")=="none" && TextValue(Op,"feature_name")=="CircularLoftFeature"
            && MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0,"Invalid circular loft contract");
    }
    IFeature CircularLoftCircle(IModelDoc2 Document,IFeature Plane,string Name,double Z,double Radius)
    {
        Document.ClearSelection2(true);
        if(Plane==null) Check(Document.Extension.SelectByID2("Front Plane","PLANE",0,0,0,false,0,null,0),"Select circle base plane");
        else Check(Plane.Select2(false,0),"Select circle offset plane");
        Document.SketchManager.InsertSketch(true); var Sketch=Document.SketchManager.ActiveSketch as ISketch; Check(Sketch!=null,"Enter circular loft sketch");
        var Center=Transform(new[]{0.0,0.0,Z*.001},Sketch.ModelToSketchTransform); Check(Math.Abs(Center[2])<1e-8,"Circle plane differs");
        var Segment=Document.SketchManager.CreateCircleByRadius(Center[0],Center[1],0,Radius*.001); Check(Segment!=null,"Create loft source circle");
        SketchRelation(Document,"sgFIXED",Segment); return EndSketch(Document,Sketch,Name);
    }
    void CircularLoftBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        bool Thin=TextValue(MapValue(Program["operation"]),"method")=="thin";
        var First=CircularLoftCircle(Document,null,"CircularProfileA",0,10);
        Document.ClearSelection2(true); Check(Document.Extension.SelectByID2("Front Plane","PLANE",0,0,0,false,0,null,0),"Select circle plane origin");
        var Plane=Document.FeatureManager.InsertRefPlane(8,.010,0,0,0,0) as IFeature; Check(Plane!=null && Plane.GetTypeName2()=="RefPlane","Create circle offset plane"); Plane.Name="CircularLoftPlane";
        var Second=CircularLoftCircle(Document,Plane,"CircularProfileB",10,Thin?10:5); IFeature Centerline=null;
        if(!Thin) {
            var Sketch=BeginRelation3D(Document); var Segment=Document.SketchManager.CreateLine(0,0,0,0,0,.010); Check(Segment!=null,"Create loft centerline");
            SketchRelation(Document,"sgFIXED",Segment); int Status=Sketch.GetConstrainedStatus(); FixFreePoints(Document,Sketch,ref Status);
            Check(Status==3,"Fully define loft centerline status "+Status); EndRelation3D(Document,Sketch,"CircularCenterline"); Centerline=NativeCast<IFeature>(Sketch);
        }
        Document.ClearSelection2(true); Check(First.Select2(false,1) && Second.Select2(true,1),"Select ordered loft circles");
        if(Centerline!=null) Check(Centerline.Select2(true,4),"Select exact loft centerline");
        var Created=Document.FeatureManager.InsertProtrusionBlend2(false,false,false,1,0,0,1,1,false,false,Thin,Thin?.001:0,0,0,false,false,true,0);
        Check(Created!=null && Created.GetTypeName2()=="Blend" && Created.GetDefinition() is ILoftFeatureData,"Create typed circular loft");
        Created.Name="CircularLoftFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }
    // the loft wall accessor can read zero for a built thin loft, so the feature's only dimension, its wall, is read when it does
    static double LoftWallThickness(ILoftFeatureData Data,IFeature Owner)
    {
        double Forward=Data.GetWallThickness(true), Reverse=Data.GetWallThickness(false); if(Forward!=0 || Reverse!=0) return Forward!=0?Forward:Reverse;
        var Walls=Dimensions(Owner).ToArray(); Check(Walls.Length==1,"Circular loft wall has "+Walls.Length+" dimensions");
        return Walls[0].SystemValue;
    }
    Dictionary<string,object> CircularLoftMeasure(IModelDoc2 Document,string Label,Dictionary<string,object> Program)
    {
        bool Thin=TextValue(MapValue(Program["operation"]),"method")=="thin"; var Reading=Measure(Document,Label,false); var Part=NativeCast<IPartDoc>(Document);
        var Solids=Array(Part.GetBodies2(0,false)).Cast<IBody2>().ToArray(); Check(Solids.Length==1 && Array(Part.GetBodies2(1,false)).Length==0,"Circular loft requires one solid");
        var Body=Solids[0]; Reading["result_body"]=MirrorBodyWitness(Body,MirrorMass(Body)); Reading["surface_body_count"]=0;
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Owner=Tree.Single(Feature=>Feature.Name=="CircularLoftFeature"); var Profiles=new[]{Tree.Single(Feature=>Feature.Name=="CircularProfileA"),Tree.Single(Feature=>Feature.Name=="CircularProfileB")};
        var Sketches=Profiles.Select(Profile=>NativeCast<ISketch>(Profile.GetSpecificFeature2())).ToArray();
        Reading["circular_profiles"]=Sketches.Select(Sketch=>Row("fully_defined",Sketch.GetConstrainedStatus()==3,"segments",Array(Sketch.GetSketchSegments()).Select(RelationEntity).ToArray())).ToArray();
        var Faces=Array(Body.GetFaces()).Cast<IFace2>().ToArray();
        Reading["circular_geometry"]=Row("face_kinds",Faces.Select(Face=> { var Surface=NativeCast<ISurface>(Face.GetSurface()); return Surface.IsPlane()?"plane":Surface.IsCylinder()?"cylinder":Surface.IsCone()?"cone":"other"; }).ToArray(),
            "face_owner_equalities",Faces.Select(Face=>app.IsSame(Face.GetFeature(),Owner)).ToArray(),
            "circles",Array(Body.GetEdges()).Cast<IEdge>().Select(Edge=>NativeCast<ICurve>(Edge.GetCurve())).Where(Curve=>Curve.IsCircle()).Select(Curve=> {
                var P=(double[])Curve.CircleParams; Check(P!=null && P.Length>=7,"Circular loft edge parameters missing");
                return Row("center_mm",P.Take(3).Select(Value=>Value*1000).ToArray(),"axis",P.Skip(3).Take(3).ToArray(),"radius_mm",P[6]*1000); }).ToArray());
        var Data=Owner.GetDefinition() as ILoftFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access circular loft controls");
        try {
            var Sources=Array(Data.Profiles); var Controls=Row("profile_count",Data.GetProfileCount(),"source_equalities",Sources.Select(Item=>Profiles.Select(Profile=>app.IsSame(Item,Profile)).ToArray()).ToArray(),
                "guide_count",Data.GetGuideCurvesCount(),"closed",Data.Close,"thin",Data.IsThinFeature(),"thin_type",Thin?(object)Data.ThinWallType:null,"thickness_m",Thin?(object)LoftWallThickness(Data,Owner):null,"wall_api_m",Thin?(object)new[]{Data.GetWallThickness(true),Data.GetWallThickness(false)}:null,
                "start_tangency",Data.StartTangencyType,"end_tangency",Data.EndTangencyType,"centerline_present",Data.Centerline!=null);
            if(!Thin) {
                var Centerline=Tree.Single(Feature=>Feature.Name=="CircularCenterline"); var CenterSketch=NativeCast<ISketch>(Centerline.GetSpecificFeature2());
                var CenterSegments=Array(CenterSketch.GetSketchSegments()).Cast<ISketchSegment>().ToArray(); var Native=Data.Centerline;
                Controls["centerline_equalities"]=new[]{app.IsSame(Native,Centerline),app.IsSame(Native,CenterSketch)}.Concat(CenterSegments.Select(Segment=>app.IsSame(Native,Segment))).ToArray();
                Reading["centerline"]=Row("is_3d",CenterSketch.Is3D(),"fully_defined",CenterSketch.GetConstrainedStatus()==3,"segments",CenterSegments.Select(RelationEntity).ToArray());
            }
            Reading["circular_controls"]=Controls;
        } finally { Data.ReleaseSelectionAccess(); }
        return Reading;
    }
}
