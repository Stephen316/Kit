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
    static bool IsSurfaceSweepProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="surface_sweep";
    }
    static void CheckSurfaceSweepCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        Check(TextValue(Case,"recipe")=="sweep-surface" && MapValue(Case["parameters"]).Count==0 && Options.Count==4
            && TextValue(Options,"basis")=="XY" && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline"
            && Program.Keys.OrderBy(Key=>Key).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"})
            && Program["schema"] is int && (int)Program["schema"]==1 && Program["seed"]==null
            && TextValue(Program,"recipe_sha256")=="817cf952d9b4382e266928e9d3be6a4a435bea58bcdada565306fb5f33fba799"
            && Profile.Count==3 && TextValue(Profile,"kind")=="sweep_lines" && NumberValue(Profile,"profile_length_mm")==10 && NumberValue(Profile,"path_length_mm")==30
            && Op.Count==3 && TextValue(Op,"kind")=="surface_sweep" && TextValue(Op,"effect")=="none" && TextValue(Op,"feature_name")=="SurfaceSweepFeature"
            && MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0,"Invalid surface sweep contract");
    }
    void SurfaceSweepBuild(IModelDoc2 Document)
    {
        var PathSketch=BeginSketch(Document,"XY",null); var Start=Transform(new[]{0.0,0.0,0.0},PathSketch.ModelToSketchTransform);
        var End=Transform(new[]{.030,0.0,0.0},PathSketch.ModelToSketchTransform); var PathLine=Document.SketchManager.CreateLine(Start[0],Start[1],0,End[0],End[1],0);
        Check(PathLine!=null,"Create straight surface sweep path"); SketchRelation(Document,"sgFIXED",PathLine); var Path=EndSketch(Document,PathSketch,"SweepPath");
        var ProfileSketch=BeginSketch(Document,"YZ",null); Start=Transform(new[]{0.0,0.0,0.0},ProfileSketch.ModelToSketchTransform);
        End=Transform(new[]{0.0,.010,0.0},ProfileSketch.ModelToSketchTransform); var ProfileLine=Document.SketchManager.CreateLine(Start[0],Start[1],0,End[0],End[1],0);
        Check(ProfileLine!=null,"Create open surface sweep profile"); SketchRelation(Document,"sgFIXED",ProfileLine); var Profile=EndSketch(Document,ProfileSketch,"SweepProfile");
        Document.ClearSelection2(true); Check(Profile.Select2(false,1) && Path.Select2(true,4),"Select surface sweep profile and path with exact marks");
        var Added=Document.FeatureManager.InsertSweepSurface3(false,0,false,false,0,0,0,false,true,0,false,false,0,0);
        Check(Added!=null && Added.GetTypeName2()=="SweepRefSurface" && Added.GetDefinition() is ISweepFeatureData,"Create typed surface sweep");
        Added.Name="SurfaceSweepFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }
    Dictionary<string,object> SurfaceSweepMeasure(IModelDoc2 Document,string Label)
    {
        var Reading=Measure(Document,Label,false); var Part=NativeCast<IPartDoc>(Document);
        var Solids=Array(Part.GetBodies2(0,false)); var Surfaces=Array(Part.GetBodies2(1,false)).Cast<IBody2>().ToArray();
        Check(Solids.Length==0 && Surfaces.Length==1,"Surface sweep requires one sheet body"); Reading["surface_body_count"]=1;
        var Body=Surfaces[0]; var Faces=Array(Body.GetFaces()).Cast<IFace2>().ToArray(); var Edges=Array(Body.GetEdges()).Cast<IEdge>().ToArray();
        Check(Faces.Length==1 && Edges.All(Edge=>FilletEndpoints(Edge)!=null),"Surface sweep topology differs");
        var Face=Faces[0]; var Plane=NativeCast<ISurface>(Face.GetSurface()); Check(Plane.IsPlane(),"Surface sweep face must be planar");
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Profile=Tree.Single(Feature=>Feature.Name=="SweepProfile"); var Path=Tree.Single(Feature=>Feature.Name=="SweepPath"); var Owner=Tree.Single(Feature=>Feature.Name=="SurfaceSweepFeature");
        var ProfileSketch=NativeCast<ISketch>(Profile.GetSpecificFeature2()); var PathSketch=NativeCast<ISketch>(Path.GetSpecificFeature2());
        var ProfileSegments=Array(ProfileSketch.GetSketchSegments()).Cast<ISketchSegment>().ToArray(); var PathSegments=Array(PathSketch.GetSketchSegments()).Cast<ISketchSegment>().ToArray();
        Reading["sweep_profiles"]=Row("profile_fully_defined",ProfileSketch.GetConstrainedStatus()==3,"profile",ProfileSegments.Select(RelationEntity).ToArray(),
            "path_fully_defined",PathSketch.GetConstrainedStatus()==3,"path",PathSegments.Select(RelationEntity).ToArray());
        Reading["surface"]=Row("bounds_mm",MirrorBounds(Body),"face_count",Faces.Length,"edge_count",Edges.Length,"area_mm2",Face.GetArea()*1e6,
            "normal",Face.Normal,"plane_params_m",Plane.PlaneParams,"face_owner_equality",app.IsSame(Face.GetFeature(),Owner),
            "edges",Edges.Select(Edge=>Row("endpoints_mm",FilletEndpoints(Edge).Select(Point=>Point.Select(Value=>Value*1000).ToArray()).ToArray(),"coedge_count",Array(Edge.GetCoEdges()).Length)).ToArray());
        var Data=Owner.GetDefinition() as ISweepFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access surface sweep source selections");
        try {
            object ProfileSource=Data.Profile, PathSource=Data.Path; var PathItems=PathSource is System.Array?Array(PathSource):new[]{PathSource};
            Reading["sweep"]=Row("circular_profile",Data.CircularProfile,"twist_type",Data.TwistControlType,"twist_angle",Data.GetTwistAngle(),
                "profile_equalities",new[]{app.IsSame(ProfileSource,Profile),app.IsSame(ProfileSource,ProfileSketch)}.Concat(ProfileSegments.Select(Segment=>app.IsSame(ProfileSource,Segment))).ToArray(),
                "path_equalities",PathItems.Where(Item=>Item!=null).Select(Item=>new[]{app.IsSame(Item,Path),app.IsSame(Item,PathSketch)}.Concat(PathSegments.Select(Segment=>app.IsSame(Item,Segment))).ToArray()).ToArray());
        } finally { Data.ReleaseSelectionAccess(); }
        return Reading;
    }
}
