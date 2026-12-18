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
    static bool IsPlanarSurfaceProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="planar_surface";
    }
    static void CheckPlanarSurfaceProgram(Dictionary<string,object> Program,double Width,bool Complete)
    {
        var Keys=new[]{"bindings","operation","profile","recipe_sha256","schema","seed"}; if(Complete) Keys=Keys.Concat(new[]{"edits","variants"}).ToArray();
        Check(Program.Keys.OrderBy(Key=>Key).SequenceEqual(Keys.OrderBy(Key=>Key)),"Invalid planar surface program fields");
        var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]); var Bindings=MapValue(Program["bindings"]); var Binding=MapValue(Bindings["width_mm"]);
        Check(Width>=40 && Width<=50 && Program["schema"] is int && (int)Program["schema"]==1 && Program["seed"]==null
            && TextValue(Program,"recipe_sha256")=="ec269ff47bb0db2f6e41b4b7005aaa0a7a3900ca3c28d8e56b75ecfd7ad3fe3e"
            && Profile.Count==3 && TextValue(Profile,"kind")=="rectangle" && NumberValue(Profile,"width_mm")==Width && NumberValue(Profile,"height_mm")==20
            && Op.Count==3 && TextValue(Op,"kind")=="planar_surface" && TextValue(Op,"effect")=="none" && TextValue(Op,"feature_name")=="PlanarSurfaceFeature"
            && Bindings.Count==1 && Binding.Count==2 && TextValue(Binding,"owner")=="SurfaceProfile" && TextValue(Binding,"field")=="profile.width_mm","Invalid planar surface contract");
        if(!Complete) return;
        var Edits=Array(Program["edits"]); Check(Edits.Length==1 && Array(Program["variants"]).Length==0,"Invalid planar surface edit roster");
        var Edit=MapValue(Edits[0]); double Other=NumberValue(Edit,"value"); var Params=MapValue(Edit["parameters"]);
        Check(Edit.Count==4 && TextValue(Edit,"parameter")=="width_mm" && Params.Count==1 && NumberValue(Params,"width_mm")==Other && Other>=40 && Other<=50 && Other!=Width,"Invalid planar surface width edit");
        CheckPlanarSurfaceProgram(MapValue(Edit["program"]),Other,false);
    }
    static void CheckPlanarSurfaceCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Params=MapValue(Case["parameters"]);
        Check(TextValue(Case,"recipe")=="surface-planar" && Params.Count==1 && Options.Count==4 && TextValue(Options,"basis")=="XY"
            && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline","Invalid planar surface scope");
        CheckPlanarSurfaceProgram(MapValue(Options["program"]),NumberValue(Params,"width_mm"),true);
    }
    void PlanarSurfaceBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        var Profile=ProgramProfile(Document,Row("kind","rectangle","support","plane","origin_mm",new[]{0.0,0.0,0.0},
            "width_mm",NumberValue(MapValue(Program["profile"]),"width_mm"),"height_mm",20),"XY","SurfaceProfile",false);
        var Before=new HashSet<string>(Features(Document).Select(Item=>Item.Name)); Document.ClearSelection2(true);
        Check(Profile.Select2(false,1),"Select planar surface boundary sketch with mark one");
        Check(Document.InsertPlanarRefSurface(),"Insert planar surface"); Rebuild(Document);
        var Surfaces=Features(Document).Where(Item=>!Before.Contains(Item.Name) && Item.GetTypeName2()=="PlanarSurface").ToArray();
        Check(Surfaces.Length==1 && Surfaces[0].GetDefinition() is ISurfacePlanarFeatureData,"Find unique typed planar surface");
        Surfaces[0].Name="PlanarSurfaceFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }
    void PlanarSurfaceEdit(IModelDoc2 Document,string Parameter,double Width)
    {
        Check(Parameter=="width_mm" && Width>=40 && Width<=50,"Planar surface width outside supported domain");
        var Profile=Features(Document).Single(Item=>Item.Name=="SurfaceProfile"); var Driver=Dimensions(Profile).Single(Item=>Item.Name=="width_mm");
        Check(Driver.DrivenState==2 && Driver.SetSystemValue3(Width*.001,1,null)==0,"Edit planar surface profile width"); Rebuild(Document);
    }
    Dictionary<string,object> PlanarSurfaceMeasure(IModelDoc2 Document,string Label)
    {
        var Reading=Measure(Document,Label,false); var Part=NativeCast<IPartDoc>(Document);
        var Solids=Array(Part.GetBodies2(0,false)); var Surfaces=Array(Part.GetBodies2(1,false)).Cast<IBody2>().ToArray();
        Check(Solids.Length==0 && Surfaces.Length==1,"Planar surface requires one sheet body"); Reading["surface_body_count"]=1;
        var Body=Surfaces[0]; var Faces=Array(Body.GetFaces()).Cast<IFace2>().ToArray(); var Edges=Array(Body.GetEdges()).Cast<IEdge>().ToArray();
        Check(Faces.Length==1 && Edges.All(Edge=>FilletEndpoints(Edge)!=null),"Planar surface topology differs");
        var Face=Faces[0]; var Surface=NativeCast<ISurface>(Face.GetSurface()); Check(Surface.IsPlane(),"Planar surface face is not planar");
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Profile=Tree.Single(Feature=>Feature.Name=="SurfaceProfile"); var Sketch=NativeCast<ISketch>(Profile.GetSpecificFeature2());
        var Driver=Dimensions(Profile).Single(Item=>Item.Name=="width_mm"); var Owner=Tree.Single(Feature=>Feature.Name=="PlanarSurfaceFeature");
        Reading["surface"]=Row("bounds_mm",MirrorBounds(Body),"face_count",Faces.Length,"edge_count",Edges.Length,"area_mm2",Face.GetArea()*1e6,
            "normal",Face.Normal,"plane_params_m",Surface.PlaneParams,"face_owner_equality",app.IsSame(Face.GetFeature(),Owner),
            "edges",Edges.Select(Edge=>Row("endpoints_mm",FilletEndpoints(Edge).Select(Point=>Point.Select(Value=>Value*1000).ToArray()).ToArray(),"coedge_count",Array(Edge.GetCoEdges()).Length)).ToArray(),
            "profile",Row("fully_defined",Sketch.GetConstrainedStatus()==3,"entities",Array(Sketch.GetSketchSegments()).Select(RelationEntity).ToArray(),"width_mm",Driver.SystemValue*1000,"width_driven_state",Driver.DrivenState));
        var Data=Owner.GetDefinition() as ISurfacePlanarFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access planar surface boundaries");
        try {
            var Boundaries=Array(Data.BoundingEntities); Check(Boundaries.Length==Data.GetBoundingEntitiesCount(),"Planar boundary count differs");
            Reading["planar_boundaries"]=Boundaries.Select(Item=>Row("description",DescribeEntity(Item),"profile_equality",app.IsSame(Item,Profile),"sketch_equality",app.IsSame(Item,Sketch))).ToArray();
        } finally { Data.ReleaseSelectionAccess(); }
        return Reading;
    }
}
