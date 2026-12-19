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
    static bool IsOffsetSurfaceProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="offset_surface";
    }
    static void CheckOffsetSurfaceProgram(Dictionary<string,object> Program,double Distance,bool Complete)
    {
        var Keys=new[]{"bindings","operation","profile","recipe_sha256","schema","seed"}; if(Complete) Keys=Keys.Concat(new[]{"edits","variants"}).ToArray();
        Check(Program.Keys.OrderBy(Key=>Key).SequenceEqual(Keys.OrderBy(Key=>Key)),"Invalid offset surface program fields");
        var Seed=MapValue(Program["seed"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        var Bindings=MapValue(Program["bindings"]); var Binding=MapValue(Bindings["distance_mm"]);
        Check(Distance>=5 && Distance<=8 && Program["schema"] is int && (int)Program["schema"]==1
            && TextValue(Program,"recipe_sha256")=="435940b3922c4fd6e924241d39cf7c3146229f317834fca32e4448cfbc2fbbc6"
            && Seed.Count==2 && TextValue(Seed,"kind")=="surface" && TextValue(Seed,"source_sha256")=="f9c04e866725bb469511ba3d2648f66933e3c07590ee8d0a96124d2d32f2a164"
            && Profile.Count==3 && TextValue(Profile,"kind")=="rectangle" && NumberValue(Profile,"width_mm")==40 && NumberValue(Profile,"height_mm")==20
            && Op.Count==4 && TextValue(Op,"kind")=="offset_surface" && NumberValue(Op,"distance_mm")==Distance
            && TextValue(Op,"effect")=="none" && TextValue(Op,"feature_name")=="OffsetSurfaceFeature"
            && Bindings.Count==1 && Binding.Count==2 && TextValue(Binding,"owner")=="OffsetSurfaceFeature" && TextValue(Binding,"field")=="surface.distance","Invalid offset surface contract");
        if(!Complete) return;
        var Edits=Array(Program["edits"]); Check(Edits.Length==1 && Array(Program["variants"]).Length==0,"Invalid offset surface edit roster");
        var Edit=MapValue(Edits[0]); double Other=NumberValue(Edit,"value"); var Params=MapValue(Edit["parameters"]);
        Check(Edit.Count==4 && TextValue(Edit,"parameter")=="distance_mm" && Params.Count==1 && NumberValue(Params,"distance_mm")==Other && Other>=5 && Other<=8 && Other!=Distance,"Invalid offset surface distance edit");
        CheckOffsetSurfaceProgram(MapValue(Edit["program"]),Other,false);
    }
    static void CheckOffsetSurfaceCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Params=MapValue(Case["parameters"]);
        Check(TextValue(Case,"recipe")=="surface-offset" && Params.Count==1 && Options.Count==4 && TextValue(Options,"basis")=="XY"
            && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline","Invalid offset surface scope");
        CheckOffsetSurfaceProgram(MapValue(Options["program"]),NumberValue(Params,"distance_mm"),true);
    }
    void OffsetSurfaceBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        PlanarSurfaceBuild(Document,Row("profile",Row("width_mm",40)));
        var Seed=Features(Document).Single(Item=>Item.Name=="PlanarSurfaceFeature"); Seed.Name="SeedSurface";
        var Profile=Features(Document).Single(Item=>Item.Name=="SurfaceProfile"); Profile.Name="SeedProfile";
        var Body=Array(NativeCast<IPartDoc>(Document).GetBodies2(1,false)).Cast<IBody2>().Single();
        var Face=Array(Body.GetFaces()).Cast<IFace2>().Single(); var Normal=Face.Normal as double[];
        Check(Normal!=null && Normal.Length==3 && Math.Abs(Normal[0])<1e-8 && Math.Abs(Normal[1])<1e-8 && Math.Abs(Math.Abs(Normal[2])-1)<1e-8,"Seed surface normal differs");
        var Before=new HashSet<string>(Features(Document).Select(Item=>Item.Name)); Document.ClearSelection2(true);
        Check(NativeCast<IEntity>(Face).Select4(false,null),"Select exact seed surface face");
        Document.InsertOffsetSurface(NumberValue(MapValue(Program["operation"]),"distance_mm")*.001,Normal[2]<0); Rebuild(Document);
        var Added=Features(Document).Where(Item=>!Before.Contains(Item.Name)).ToArray();
        var FeaturesAdded=Added.Where(Item=>Item.GetTypeName2()=="OffsetRefSurface").ToArray();
        Check(FeaturesAdded.Length==1 && FeaturesAdded[0].GetDefinition() is ISurfaceOffsetFeatureData,"Find unique typed offset surface among "
            +string.Join(",",Added.Select(Item=>Item.Name+":"+Item.GetTypeName2()+":"+(Item.GetDefinition()==null?"none":Item.GetDefinition().GetType().Name))));
        FeaturesAdded[0].Name="OffsetSurfaceFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }
    void OffsetSurfaceEdit(IModelDoc2 Document,string Parameter,double Distance)
    {
        Check(Parameter=="distance_mm" && Distance>=5 && Distance<=8,"Offset surface distance outside supported domain");
        var Owner=Features(Document).Single(Item=>Item.Name=="OffsetSurfaceFeature"); var Data=Owner.GetDefinition() as ISurfaceOffsetFeatureData;
        Check(Data!=null,"Read OffsetSurfaceFeature definition"); double Old=Data.Distance;
        Check(Data!=null && Data.AccessSelections(Document,null),"Access offset surface edit"); bool Access=true;
        try { Data.Distance=Distance*.001; bool Modified=Owner.ModifyDefinition(Data,Document,null); Access=false; Check(Modified,"Modify offset surface distance"); }
        finally { if(Access) Data.ReleaseSelectionAccess(); }
        Rebuild(Document);
        EnsureFeatureLength(Document,new[]{Owner},()=>((ISurfaceOffsetFeatureData)Owner.GetDefinition()).Distance,Old,Distance*.001,"Modify offset surface distance");
    }
    Dictionary<string,object> OffsetSurfaceMeasure(IModelDoc2 Document,string Label)
    {
        var Reading=Measure(Document,Label,false); var Part=NativeCast<IPartDoc>(Document);
        var Solids=Array(Part.GetBodies2(0,false)); var Surfaces=Array(Part.GetBodies2(1,false)).Cast<IBody2>().ToArray();
        Check(Solids.Length==0 && Surfaces.Length==2,"Offset surface requires two sheet bodies"); Reading["surface_body_count"]=2;
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Seed=Tree.Single(Feature=>Feature.Name=="SeedSurface"); var Owner=Tree.Single(Feature=>Feature.Name=="OffsetSurfaceFeature");
        Reading["sheet_bodies"]=Surfaces.Select(Body=> {
            var Faces=Array(Body.GetFaces()).Cast<IFace2>().ToArray(); var Edges=Array(Body.GetEdges()).Cast<IEdge>().ToArray();
            Check(Faces.Length==1 && Edges.All(Edge=>FilletEndpoints(Edge)!=null),"Surface body topology differs"); var Face=Faces[0]; var Plane=NativeCast<ISurface>(Face.GetSurface());
            Check(Plane.IsPlane(),"Offset result must be planar"); var Feature=Face.GetFeature() as IFeature;
            return Row("bounds_mm",MirrorBounds(Body),"face_count",Faces.Length,"edge_count",Edges.Length,"area_mm2",Face.GetArea()*1e6,
                "normal",Face.Normal,"plane_params_m",Plane.PlaneParams,"face_owner",Feature==null?null:Feature.Name,
                "edges",Edges.Select(Edge=>Row("endpoints_mm",FilletEndpoints(Edge).Select(Point=>Point.Select(Value=>Value*1000).ToArray()).ToArray(),"coedge_count",Array(Edge.GetCoEdges()).Length)).ToArray());
        }).ToArray();
        var Profile=Tree.Single(Feature=>Feature.Name=="SeedProfile"); var Sketch=NativeCast<ISketch>(Profile.GetSpecificFeature2());
        Reading["seed_profile"]=Row("fully_defined",Sketch.GetConstrainedStatus()==3,"entities",Array(Sketch.GetSketchSegments()).Select(RelationEntity).ToArray());
        var Data=Owner.GetDefinition() as ISurfaceOffsetFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access offset surface source");
        try {
            var Faces=Array(Data.Faces).Cast<IFace2>().ToArray(); Check(Faces.Length==Data.GetFacesCount(),"Offset source face count differs");
            Reading["offset_surface"]=Row("distance_m",Data.Distance,"flip",Data.Flip,"sources",Faces.Select(Face=>Row("normal",Face.Normal,"area_mm2",Face.GetArea()*1e6,
                "plane_params_m",NativeCast<ISurface>(Face.GetSurface()).PlaneParams,"owner_equality",app.IsSame(Face.GetFeature(),Seed))).ToArray());
        } finally { Data.ReleaseSelectionAccess(); }
        return Reading;
    }
}
