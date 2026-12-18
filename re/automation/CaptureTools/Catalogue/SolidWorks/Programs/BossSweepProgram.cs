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
    static bool IsBossSweepProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="boss_sweep";
    }
    static void CheckBossSweepProgram(Dictionary<string,object> Program,double Diameter,bool Complete)
    {
        var Keys=new[]{"bindings","operation","profile","recipe_sha256","schema","seed"}; if(Complete) Keys=Keys.Concat(new[]{"edits","variants"}).ToArray();
        Check(Program.Keys.OrderBy(Key=>Key).SequenceEqual(Keys.OrderBy(Key=>Key)),"Invalid boss sweep program fields");
        var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]); var Bindings=MapValue(Program["bindings"]); var Binding=MapValue(Bindings["diameter_mm"]);
        Check(Diameter>=4 && Diameter<=6 && Program["schema"] is int && (int)Program["schema"]==1 && Program["seed"]==null
            && TextValue(Program,"recipe_sha256")=="becffd3a316eafaa330c0886a98d9dcf2c9c0e356ecaaf2c8903e154bf74dc67"
            && Profile.Count==3 && TextValue(Profile,"kind")=="sweep_circle" && NumberValue(Profile,"diameter_mm")==Diameter && NumberValue(Profile,"path_length_mm")==30
            && Op.Count==3 && TextValue(Op,"kind")=="boss_sweep" && TextValue(Op,"effect")=="none" && TextValue(Op,"feature_name")=="SweepFeature"
            && Bindings.Count==1 && Binding.Count==2 && TextValue(Binding,"owner")=="SweepProfile" && TextValue(Binding,"field")=="profile.diameter_mm","Invalid boss sweep contract");
        if(!Complete) return;
        var Edits=Array(Program["edits"]); Check(Edits.Length==1 && Array(Program["variants"]).Length==0,"Invalid boss sweep edit roster");
        var Edit=MapValue(Edits[0]); double Other=NumberValue(Edit,"value"); var Params=MapValue(Edit["parameters"]);
        Check(Edit.Count==4 && TextValue(Edit,"parameter")=="diameter_mm" && Params.Count==1 && NumberValue(Params,"diameter_mm")==Other && Other>=4 && Other<=6 && Other!=Diameter,"Invalid boss sweep diameter edit");
        CheckBossSweepProgram(MapValue(Edit["program"]),Other,false);
    }
    static void CheckBossSweepCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Params=MapValue(Case["parameters"]);
        Check(TextValue(Case,"recipe")=="sweep-boss" && Params.Count==1 && Options.Count==4 && TextValue(Options,"basis")=="XY"
            && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline","Invalid boss sweep scope");
        CheckBossSweepProgram(MapValue(Options["program"]),NumberValue(Params,"diameter_mm"),true);
    }
    void BossSweepBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        var PathSketch=BeginSketch(Document,"XY",null); var Start=Transform(new[]{0.0,0.0,0.0},PathSketch.ModelToSketchTransform);
        var End=Transform(new[]{.030,0.0,0.0},PathSketch.ModelToSketchTransform); var Line=Document.SketchManager.CreateLine(Start[0],Start[1],0,End[0],End[1],0);
        Check(Line!=null,"Create straight sweep path"); SketchRelation(Document,"sgFIXED",Line); var Path=EndSketch(Document,PathSketch,"SweepPath");
        var Profile=ProgramProfile(Document,Row("kind","circle","support","plane","origin_mm",new[]{0.0,0.0,0.0},"diameter_mm",NumberValue(MapValue(Program["profile"]),"diameter_mm")),"YZ","SweepProfile",false);
        Document.ClearSelection2(true); Check(Profile.Select2(false,1) && Path.Select2(true,4),"Select sweep profile and path with exact marks");
        var Added=Document.FeatureManager.InsertProtrusionSwept4(false,false,0,false,false,0,0,false,0,0,0,0,false,false,true,0,false,false,0,0);
        Check(Added!=null && Added.GetTypeName2()=="Sweep" && Added.GetDefinition() is ISweepFeatureData,"Create typed sweep boss");
        Added.Name="SweepFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }
    void BossSweepEdit(IModelDoc2 Document,string Parameter,double Diameter)
    {
        Check(Parameter=="diameter_mm" && Diameter>=4 && Diameter<=6,"Sweep diameter outside supported domain");
        var Profile=Features(Document).Single(Item=>Item.Name=="SweepProfile"); var Driver=Dimensions(Profile).Single(Item=>Item.Name=="diameter_mm");
        Check(Driver.DrivenState==2 && Driver.SetSystemValue3(Diameter*.001,1,null)==0,"Edit sweep profile diameter"); Rebuild(Document);
    }
    Dictionary<string,object> BossSweepMeasure(IModelDoc2 Document,string Label)
    {
        var Reading=Measure(Document,Label,false); var Part=NativeCast<IPartDoc>(Document);
        var Solids=Array(Part.GetBodies2(0,false)).Cast<IBody2>().ToArray(); Check(Solids.Length==1 && Array(Part.GetBodies2(1,false)).Length==0,"Sweep boss requires one solid");
        var Body=Solids[0]; Reading["result_body"]=MirrorBodyWitness(Body,MirrorMass(Body)); Reading["surface_body_count"]=0;
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Profile=Tree.Single(Feature=>Feature.Name=="SweepProfile"); var Path=Tree.Single(Feature=>Feature.Name=="SweepPath"); var Owner=Tree.Single(Feature=>Feature.Name=="SweepFeature");
        var ProfileSketch=NativeCast<ISketch>(Profile.GetSpecificFeature2()); var PathSketch=NativeCast<ISketch>(Path.GetSpecificFeature2());
        var ProfileSegments=Array(ProfileSketch.GetSketchSegments()).Cast<ISketchSegment>().ToArray(); var PathSegments=Array(PathSketch.GetSketchSegments()).Cast<ISketchSegment>().ToArray();
        var Driver=Dimensions(Profile).Single(Item=>Item.Name=="diameter_mm");
        Reading["sweep_profiles"]=Row("profile_fully_defined",ProfileSketch.GetConstrainedStatus()==3,"profile",ProfileSegments.Select(RelationEntity).ToArray(),
            "path_fully_defined",PathSketch.GetConstrainedStatus()==3,"path",PathSegments.Select(RelationEntity).ToArray(),"diameter_mm",Driver.SystemValue*1000,"diameter_driven_state",Driver.DrivenState);
        var Faces=Array(Body.GetFaces()).Cast<IFace2>().ToArray();
        Reading["sweep_faces"]=Faces.Select(Face=> {
            var Surface=NativeCast<ISurface>(Face.GetSurface()); var Result=Row("area_mm2",Face.GetArea()*1e6,"owner_equality",app.IsSame(Face.GetFeature(),Owner));
            if(Surface.IsCylinder()) { var P=(double[])Surface.CylinderParams; Result["kind"]="cylinder"; Result["axis_point_mm"]=P.Take(3).Select(Value=>Value*1000).ToArray(); Result["axis"]=P.Skip(3).Take(3).ToArray(); Result["radius_mm"]=P[6]*1000; }
            else if(Surface.IsPlane()) { Result["kind"]="plane"; Result["normal"]=Face.Normal; Result["plane_params_m"]=Surface.PlaneParams; }
            else Result["kind"]="other";
            return Result;
        }).ToArray();
        var Data=Owner.GetDefinition() as ISweepFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access sweep source selections");
        try {
            object ProfileSource=Data.Profile, PathSource=Data.Path; var PathItems=PathSource is System.Array?Array(PathSource):new[]{PathSource};
            Reading["sweep"]=Row("circular_profile",Data.CircularProfile,"thin",Data.IsThinFeature(),"twist_type",Data.TwistControlType,"twist_angle",Data.GetTwistAngle(),
                "profile_equalities",new[]{app.IsSame(ProfileSource,Profile),app.IsSame(ProfileSource,ProfileSketch)},
                "path_equalities",PathItems.Where(Item=>Item!=null).Select(Item=>new[]{app.IsSame(Item,Path),app.IsSame(Item,PathSketch)}.Concat(PathSegments.Select(Segment=>app.IsSame(Item,Segment))).ToArray()).ToArray());
        } finally { Data.ReleaseSelectionAccess(); }
        return Reading;
    }
}
