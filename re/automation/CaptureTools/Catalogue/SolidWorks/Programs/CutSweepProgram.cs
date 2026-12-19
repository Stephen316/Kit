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
    static bool IsCutSweepProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="cut_sweep";
    }
    static void CheckCutSweepCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]); var Seed=MapValue(Program["seed"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        Check(TextValue(Case,"recipe")=="sweep-cut" && MapValue(Case["parameters"]).Count==0 && Options.Count==4
            && TextValue(Options,"basis")=="XY" && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline"
            && Program.Keys.OrderBy(Key=>Key).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"})
            && Program["schema"] is int && (int)Program["schema"]==1 && TextValue(Program,"recipe_sha256")=="e6907e69d421713f78b3e9069dfd3868c31c4748b5f13d0c70b1bacbcdc49a89"
            && Seed.Count==2 && TextValue(Seed,"kind")=="block" && TextValue(Seed,"source_sha256")=="f08a4a1dea51c0b61ca84e11ff28d1d058eac440fcfaa4d9b27fb9dc25b546dd"
            && Profile.Count==3 && TextValue(Profile,"kind")=="sweep_cut_circle" && NumberValue(Profile,"diameter_mm")==4 && NumberValue(Profile,"path_length_mm")==40
            && Op.Count==3 && TextValue(Op,"kind")=="cut_sweep" && TextValue(Op,"effect")=="removes" && TextValue(Op,"feature_name")=="CutSweepFeature"
            && MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0,"Invalid cut sweep contract");
    }
    void CutSweepBuild(IModelDoc2 Document)
    {
        ProgramSeed(Document,Row("kind","block","width_mm",40,"depth_mm",20,"height_mm",10),"XY");
        var Face=ReferenceFace(Document,new[]{0.0,0,1}); var PathSketch=BeginSketch(Document,"XY",NativeCast<IEntity>(Face));
        var Start=Transform(new[]{0.0,.010,.010},PathSketch.ModelToSketchTransform); var End=Transform(new[]{.040,.010,.010},PathSketch.ModelToSketchTransform);
        var Line=ExactLine(Document,Start[0],Start[1],End[0],End[1]);
        Check(Line!=null,"Create top-face sweep path"); FixSegment(Document,Line); var Path=EndSketch(Document,PathSketch,"SweepPath");
        var Profile=ProgramProfile(Document,Row("kind","circle","support","plane","origin_mm",new[]{10.0,10.0,0.0},"diameter_mm",4),"YZ","SweepProfile",false);
        InsertSketchSweep(Document,Profile,Path,"CutSweepFeature",true,0);
    }
    Dictionary<string,object> CutSweepMeasure(IModelDoc2 Document,string Label)
    {
        var Reading=Measure(Document,Label,false); var Part=NativeCast<IPartDoc>(Document);
        var Solids=Array(Part.GetBodies2(0,false)).Cast<IBody2>().ToArray(); Check(Solids.Length==1 && Array(Part.GetBodies2(1,false)).Length==0,"Sweep cut requires one solid");
        var Body=Solids[0]; Reading["result_body"]=MirrorBodyWitness(Body,MirrorMass(Body)); Reading["surface_body_count"]=0;
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Profile=Tree.Single(Feature=>Feature.Name=="SweepProfile"); var Path=Tree.Single(Feature=>Feature.Name=="SweepPath"); var Owner=Tree.Single(Feature=>Feature.Name=="CutSweepFeature"); var Seed=Tree.Single(Feature=>Feature.Name=="SeedFeature");
        var ProfileSketch=NativeCast<ISketch>(Profile.GetSpecificFeature2()); var PathSketch=NativeCast<ISketch>(Path.GetSpecificFeature2());
        var ProfileSegments=Array(ProfileSketch.GetSketchSegments()).Cast<ISketchSegment>().ToArray(); var PathSegments=Array(PathSketch.GetSketchSegments()).Cast<ISketchSegment>().ToArray();
        Reading["sweep_profiles"]=Row("profile_fully_defined",ProfileSketch.GetConstrainedStatus()==3,"profile",ProfileSegments.Select(RelationEntity).ToArray(),
            "path_fully_defined",PathSketch.GetConstrainedStatus()==3,"path",PathSegments.Select(RelationEntity).ToArray());
        Reading["cut_cylinders"]=Array(Body.GetFaces()).Cast<IFace2>().Select(Face=>new { Face, Surface=NativeCast<ISurface>(Face.GetSurface()) }).Where(Item=>Item.Surface.IsCylinder()).Select(Item=> {
            var P=(double[])Item.Surface.CylinderParams; return Row("area_mm2",Item.Face.GetArea()*1e6,"owner_equality",app.IsSame(Item.Face.GetFeature(),Owner),
                "axis_point_mm",P.Take(3).Select(Value=>Value*1000).ToArray(),"axis",P.Skip(3).Take(3).ToArray(),"radius_mm",P[6]*1000);
        }).ToArray();
        var Data=Owner.GetDefinition() as ISweepFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access sweep cut source selections");
        try {
            int RefType=0; var Face=PathSketch.GetReferenceEntity(ref RefType) as IFace2; Check(Face!=null,"Sweep cut path support missing"); var Plane=NativeCast<ISurface>(Face.GetSurface()); Check(Plane.IsPlane(),"Sweep cut support must be planar");
            var Sweep=SweepDefinitionReading(Data,Profile,Path,true);
            Sweep["path_support"]=Row("normal",Face.Normal,"area_mm2",Face.GetArea()*1e6,
                "plane_params_m",Plane.PlaneParams,"owner_equality",app.IsSame(Face.GetFeature(),Seed));
            Reading["sweep"]=Sweep;
        } finally { Data.ReleaseSelectionAccess(); }
        return Reading;
    }
}
