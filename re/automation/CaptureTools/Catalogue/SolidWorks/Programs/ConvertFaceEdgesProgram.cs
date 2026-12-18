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
    static bool IsConvertFaceEdgesProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="convert_face_edges";
    }
    static void CheckConvertFaceEdgesCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]); var Seed=MapValue(Program["seed"]);
        var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        Check(TextValue(Case,"recipe")=="sk-convert" && MapValue(Case["parameters"]).Count==0 && Options.Count==4
            && TextValue(Options,"basis")=="XY" && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline"
            && Program.Keys.OrderBy(Key=>Key).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"})
            && Program["schema"] is int && (int)Program["schema"]==1 && TextValue(Program,"recipe_sha256")=="39a9136f3472acc109b6865492c720d0d11b42c43da74000b29fb7cfc1c21e39"
            && Seed.Count==2 && TextValue(Seed,"kind")=="block" && TextValue(Seed,"source_sha256")=="f08a4a1dea51c0b61ca84e11ff28d1d058eac440fcfaa4d9b27fb9dc25b546dd"
            && Profile.Count==2 && TextValue(Profile,"kind")=="face_seed" && TextValue(Profile,"recipe")=="sk-convert"
            && Op.Count==3 && TextValue(Op,"kind")=="convert_face_edges" && TextValue(Op,"effect")=="keeps" && TextValue(Op,"feature_name")=="ConvertedSketch"
            && MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0,"Invalid convert face edges contract");
    }
    void ConvertFaceEdgesBuild(IModelDoc2 Document)
    {
        ProgramSeed(Document,Row("kind","block","width_mm",40,"depth_mm",20,"height_mm",10),"XY");
        var Face=ReferenceFace(Document,new[]{0.0,0,1}); var Edges=Array(Face.GetEdges()).Cast<IEdge>().ToArray();
        Check(Edges.Length==4 && Edges.All(Edge=>FilletEndpoints(Edge)!=null),"Select four linear top seed edges");
        var Sketch=BeginSketch(Document,"XY",NativeCast<IEntity>(Face)); Document.ClearSelection2(true);
        foreach(var Edge in Edges) Check(NativeCast<IEntity>(Edge).Select4(true,null),"Select source edge for conversion");
        Check(Document.SketchManager.SketchUseEdge3(false,false),"Convert the selected four source edges");
        EndSketch(Document,Sketch,"ConvertedSketch"); Document.ClearSelection2(true); Rebuild(Document);
    }
    Dictionary<string,object> ConvertFaceEdgesMeasure(IModelDoc2 Document,string Label)
    {
        var Reading=Measure(Document,Label,false); var Part=NativeCast<IPartDoc>(Document);
        var Solids=Array(Part.GetBodies2(0,false)).Cast<IBody2>().ToArray(); Check(Solids.Length==1 && Array(Part.GetBodies2(1,false)).Length==0,"Converted sketch requires one solid seed");
        Reading["result_body"]=MirrorBodyWitness(Solids[0],MirrorMass(Solids[0])); Reading["surface_body_count"]=0;
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Owner=Tree.Single(Feature=>Feature.Name=="ConvertedSketch"); var Seed=Tree.Single(Feature=>Feature.Name=="SeedFeature");
        var Sketch=NativeCast<ISketch>(Owner.GetSpecificFeature2()); int RefType=0; var Face=Sketch.GetReferenceEntity(ref RefType) as IFace2;
        Check(Face!=null,"Converted sketch support face missing"); var Surface=NativeCast<ISurface>(Face.GetSurface()); Check(Surface.IsPlane(),"Converted sketch support must be planar");
        var Edges=Array(Face.GetEdges()).Cast<IEdge>().ToArray(); Check(Edges.Length==4,"Seed face edge roster differs");
        var Relations=Array(Sketch.RelationManager.GetRelations(0)).Cast<ISketchRelation>().ToArray();
        Reading["converted_sketch"]=Row("fully_defined",Sketch.GetConstrainedStatus()==3,"is_3d",Sketch.Is3D(),
            "entities",Array(Sketch.GetSketchSegments()).Select(RelationEntity).ToArray(),"dimensions",SketchDimensionReports(Owner),
            "support",Row("normal",Face.Normal,"area_mm2",Face.GetArea()*1e6,"plane_params_m",Surface.PlaneParams,"owner_equality",app.IsSame(Face.GetFeature(),Seed)),
            "relations",Relations.Select(Relation=> {
                var Members=Array(Relation.GetEntities()); var Definitions=Array(Relation.GetDefinitionEntities2());
                return Row("type",Relation.GetRelationType(),"suppressed",Relation.Suppressed,"entity_types",Relation.GetEntitiesType(),
                    "entities",Members.Select(DescribeEntity).ToArray(),"definition_entities",Definitions.Select(DescribeEntity).ToArray(),
                    "segment_ids",Members.OfType<ISketchSegment>().Select(Segment=>Segment.GetID()).ToArray(),
                    "source_edges",Definitions.OfType<IEdge>().Select(Edge=>Row("endpoints_mm",FilletEndpoints(Edge).Select(Point=>Point.Select(Value=>Value*1000).ToArray()).ToArray(),
                        "seed_equalities",Edges.Select(SeedEdge=>app.IsSame(Edge,SeedEdge)).ToArray(),"body_equality",app.IsSame(Edge.GetBody(),Solids[0]))).ToArray());
            }).ToArray());
        return Reading;
    }
}
