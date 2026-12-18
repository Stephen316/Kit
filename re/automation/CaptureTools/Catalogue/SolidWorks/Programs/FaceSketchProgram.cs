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
    static bool IsFaceSketchProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="face_sketch";
    }
    static void CheckFaceSketchCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]); var Seed=MapValue(Program["seed"]);
        var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        Check(TextValue(Case,"recipe")=="sketch-on-face" && MapValue(Case["parameters"]).Count==0 && Options.Count==4
            && TextValue(Options,"basis")=="XY" && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline"
            && Program.Keys.OrderBy(Key=>Key).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"})
            && Program["schema"] is int && (int)Program["schema"]==1 && TextValue(Program,"recipe_sha256")=="652bdc37f57560b2ba42934462c22b355b2f4bf91ad5d17be39e94a6fd619719"
            && Seed.Count==2 && TextValue(Seed,"kind")=="block" && TextValue(Seed,"source_sha256")=="f08a4a1dea51c0b61ca84e11ff28d1d058eac440fcfaa4d9b27fb9dc25b546dd"
            && Profile.Count==2 && TextValue(Profile,"kind")=="face_seed" && TextValue(Profile,"recipe")=="sketch-on-face"
            && Op.Count==3 && TextValue(Op,"kind")=="face_sketch" && TextValue(Op,"effect")=="keeps" && TextValue(Op,"feature_name")=="FaceSketch"
            && MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0,"Invalid sketch-on-face contract");
    }
    void FaceSketchBuild(IModelDoc2 Document)
    {
        ProgramSeed(Document,Row("kind","block","width_mm",40,"depth_mm",20,"height_mm",10),"XY");
        var Face=ReferenceFace(Document,new[]{0.0,0,1}); var Sketch=BeginSketch(Document,"XY",NativeCast<IEntity>(Face));
        var Center=Transform(new[]{.020,.010,.010},Sketch.ModelToSketchTransform);
        var Segment=Document.SketchManager.CreateCircleByRadius(Center[0],Center[1],0,.003);
        Check(Segment!=null,"Create exact face sketch circle"); SketchRelation(Document,"sgFIXED",Segment);
        EndSketch(Document,Sketch,"FaceSketch"); Document.ClearSelection2(true); Rebuild(Document);
    }
    Dictionary<string,object> FaceSketchMeasure(IModelDoc2 Document,string Label)
    {
        var Reading=Measure(Document,Label,false); var Part=NativeCast<IPartDoc>(Document);
        var Solids=Array(Part.GetBodies2(0,false)).Cast<IBody2>().ToArray(); var Surfaces=Array(Part.GetBodies2(1,false));
        Check(Solids.Length==1 && Surfaces.Length==0,"Sketch-on-face requires one solid seed");
        Reading["result_body"]=MirrorBodyWitness(Solids[0],MirrorMass(Solids[0])); Reading["surface_body_count"]=0;
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Owner=Tree.Single(Feature=>Feature.Name=="FaceSketch"); var Seed=Tree.Single(Feature=>Feature.Name=="SeedFeature");
        var Sketch=NativeCast<ISketch>(Owner.GetSpecificFeature2()); int RefType=0; var Face=Sketch.GetReferenceEntity(ref RefType) as IFace2;
        Check(Face!=null,"Sketch support face missing"); var Surface=NativeCast<ISurface>(Face.GetSurface()); Check(Surface.IsPlane(),"Sketch support must be planar");
        var TransformValue=Sketch.ModelToSketchTransform;
        Reading["face_sketch"]=Row("fully_defined",Sketch.GetConstrainedStatus()==3,"is_3d",Sketch.Is3D(),"reference_type",RefType,
            "entities",Array(Sketch.GetSketchSegments()).Select(RelationEntity).ToArray(),
            "support",Row("normal",Face.Normal,"area_mm2",Face.GetArea()*1e6,"plane_params_m",Surface.PlaneParams,"owner_equality",app.IsSame(Face.GetFeature(),Seed)),
            "world_to_sketch_mm",new[]{new[]{0.0,0.0,.010},new[]{.040,0.0,.010},new[]{0.0,.020,.010},new[]{.020,.010,.010},new[]{0.0,0.0,0.0}}
                .Select(Point=>Transform(Point,TransformValue).Select(Value=>Value*1000).ToArray()).ToArray());
        return Reading;
    }
}
