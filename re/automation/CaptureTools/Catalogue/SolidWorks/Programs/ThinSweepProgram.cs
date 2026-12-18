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
    static bool IsThinSweepProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="thin_sweep";
    }
    static void CheckThinSweepCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        Check(TextValue(Case,"recipe")=="sweep-thin" && MapValue(Case["parameters"]).Count==0 && Options.Count==4
            && TextValue(Options,"basis")=="XY" && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline"
            && Program.Keys.OrderBy(Key=>Key).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"})
            && Program["schema"] is int && (int)Program["schema"]==1 && Program["seed"]==null
            && TextValue(Program,"recipe_sha256")=="c9165b5edc9467422c578af1af3d3de21587fadeb4dff13a8d7e45400c712d18"
            && Profile.Count==3 && TextValue(Profile,"kind")=="sweep_lines" && NumberValue(Profile,"profile_length_mm")==10 && NumberValue(Profile,"path_length_mm")==30
            && Op.Count==4 && NumberValue(Op,"thickness_mm")==1 && TextValue(Op,"kind")=="thin_sweep" && TextValue(Op,"effect")=="none" && TextValue(Op,"feature_name")=="ThinSweepFeature"
            && MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0,"Invalid thin sweep contract");
    }
    void ThinSweepBuild(IModelDoc2 Document)
    {
        var PathSketch=BeginSketch(Document,"XY",null); var Start=Transform(new[]{0.0,0.0,0.0},PathSketch.ModelToSketchTransform);
        var End=Transform(new[]{.030,0.0,0.0},PathSketch.ModelToSketchTransform); var PathLine=Document.SketchManager.CreateLine(Start[0],Start[1],0,End[0],End[1],0);
        Check(PathLine!=null,"Create straight thin sweep path"); SketchRelation(Document,"sgFIXED",PathLine); var Path=EndSketch(Document,PathSketch,"SweepPath");
        var ProfileSketch=BeginSketch(Document,"YZ",null); Start=Transform(new[]{0.0,0.0,0.0},ProfileSketch.ModelToSketchTransform);
        End=Transform(new[]{0.0,.010,0.0},ProfileSketch.ModelToSketchTransform); var ProfileLine=Document.SketchManager.CreateLine(Start[0],Start[1],0,End[0],End[1],0);
        Check(ProfileLine!=null,"Create open thin sweep profile"); SketchRelation(Document,"sgFIXED",ProfileLine); var Profile=EndSketch(Document,ProfileSketch,"SweepProfile");
        Document.ClearSelection2(true); Check(Profile.Select2(false,1) && Path.Select2(true,4),"Select thin sweep profile and path with exact marks");
        var Added=Document.FeatureManager.InsertProtrusionSwept4(false,false,0,false,false,0,0,true,.001,0,0,0,false,false,true,0,false,false,0,0);
        Check(Added!=null && Added.GetTypeName2()=="Sweep" && Added.GetDefinition() is ISweepFeatureData,"Create typed thin sweep");
        Added.Name="ThinSweepFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }
    Dictionary<string,object> ThinSweepMeasure(IModelDoc2 Document,string Label)
    {
        var Reading=Measure(Document,Label,false); var Part=NativeCast<IPartDoc>(Document);
        var Solids=Array(Part.GetBodies2(0,false)).Cast<IBody2>().ToArray(); var Surfaces=Array(Part.GetBodies2(1,false));
        Check(Solids.Length==1 && Surfaces.Length==0,"Thin sweep requires one solid body"); Reading["surface_body_count"]=0;
        var Body=Solids[0]; Reading["result_body"]=MirrorBodyWitness(Body,MirrorMass(Body));
        Reading["solid_faces"]=Array(Body.GetFaces()).Cast<IFace2>().Select(Face=> {
            var Plane=NativeCast<ISurface>(Face.GetSurface()); Check(Plane.IsPlane(),"Thin sweep face must be planar");
            return Row("normal",Face.Normal,"area_mm2",Face.GetArea()*1e6,"plane_params_m",Plane.PlaneParams);
        }).ToArray();
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Profile=Tree.Single(Feature=>Feature.Name=="SweepProfile"); var Path=Tree.Single(Feature=>Feature.Name=="SweepPath"); var Owner=Tree.Single(Feature=>Feature.Name=="ThinSweepFeature");
        var ProfileSketch=NativeCast<ISketch>(Profile.GetSpecificFeature2()); var PathSketch=NativeCast<ISketch>(Path.GetSpecificFeature2());
        var ProfileSegments=Array(ProfileSketch.GetSketchSegments()).Cast<ISketchSegment>().ToArray(); var PathSegments=Array(PathSketch.GetSketchSegments()).Cast<ISketchSegment>().ToArray();
        Reading["sweep_profiles"]=Row("profile_fully_defined",ProfileSketch.GetConstrainedStatus()==3,"profile",ProfileSegments.Select(RelationEntity).ToArray(),
            "path_fully_defined",PathSketch.GetConstrainedStatus()==3,"path",PathSegments.Select(RelationEntity).ToArray());
        var Data=Owner.GetDefinition() as ISweepFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access thin sweep source selections");
        try {
            object ProfileSource=Data.Profile, PathSource=Data.Path; var PathItems=PathSource is System.Array?Array(PathSource):new[]{PathSource};
            Reading["sweep"]=Row("circular_profile",Data.CircularProfile,"thin",Data.IsThinFeature(),"thin_type",Data.ThinWallType,"thickness_m",Data.GetWallThickness(true),"twist_type",Data.TwistControlType,"twist_angle",Data.GetTwistAngle(),
                "profile_equalities",new[]{app.IsSame(ProfileSource,Profile),app.IsSame(ProfileSource,ProfileSketch)}.Concat(ProfileSegments.Select(Segment=>app.IsSame(ProfileSource,Segment))).ToArray(),
                "path_equalities",PathItems.Where(Item=>Item!=null).Select(Item=>new[]{app.IsSame(Item,Path),app.IsSame(Item,PathSketch)}.Concat(PathSegments.Select(Segment=>app.IsSame(Item,Segment))).ToArray()).ToArray());
        } finally { Data.ReleaseSelectionAccess(); }
        return Reading;
    }
}
