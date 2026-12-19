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
    static bool IsExtendSurfaceProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="extend_surface";
    }
    static void CheckExtendSurfaceProgram(Dictionary<string,object> Program,double Distance,bool Complete)
    {
        var Keys=new[]{"bindings","operation","profile","recipe_sha256","schema","seed"}; if(Complete) Keys=Keys.Concat(new[]{"edits","variants"}).ToArray();
        Check(Program.Keys.OrderBy(Key=>Key).SequenceEqual(Keys.OrderBy(Key=>Key)),"Invalid surface extension program fields");
        var Seed=MapValue(Program["seed"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        var Bindings=MapValue(Program["bindings"]); var Binding=MapValue(Bindings["distance_mm"]);
        Check(Distance>=10 && Distance<=20 && Program["schema"] is int && (int)Program["schema"]==1
            && TextValue(Program,"recipe_sha256")=="eb7c7e67af2e4e8d1e014c944698721496f0faf0965a9256699320d20048cd42"
            && Seed.Count==2 && TextValue(Seed,"kind")=="surface" && TextValue(Seed,"source_sha256")=="f9c04e866725bb469511ba3d2648f66933e3c07590ee8d0a96124d2d32f2a164"
            && Profile.Count==3 && TextValue(Profile,"kind")=="rectangle" && NumberValue(Profile,"width_mm")==40 && NumberValue(Profile,"height_mm")==20
            && Op.Count==4 && TextValue(Op,"kind")=="extend_surface" && NumberValue(Op,"distance_mm")==Distance
            && TextValue(Op,"effect")=="none" && TextValue(Op,"feature_name")=="ExtendSurfaceFeature"
            && Bindings.Count==1 && Binding.Count==2 && TextValue(Binding,"owner")=="ExtendSurfaceFeature" && TextValue(Binding,"field")=="surface.distance","Invalid surface extension contract");
        if(!Complete) return;
        var Edits=Array(Program["edits"]); Check(Edits.Length==1 && Array(Program["variants"]).Length==0,"Invalid surface extension edit roster");
        var Edit=MapValue(Edits[0]); double Other=NumberValue(Edit,"value"); var Params=MapValue(Edit["parameters"]);
        Check(Edit.Count==4 && TextValue(Edit,"parameter")=="distance_mm" && Params.Count==1 && NumberValue(Params,"distance_mm")==Other && Other>=10 && Other<=20 && Other!=Distance,"Invalid surface extension distance edit");
        CheckExtendSurfaceProgram(MapValue(Edit["program"]),Other,false);
    }
    static void CheckExtendSurfaceCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Params=MapValue(Case["parameters"]);
        Check(TextValue(Case,"recipe")=="surface-extend" && Params.Count==1 && Options.Count==4 && TextValue(Options,"basis")=="XY"
            && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline","Invalid surface extension scope");
        CheckExtendSurfaceProgram(MapValue(Options["program"]),NumberValue(Params,"distance_mm"),true);
    }
    void ExtendSurfaceBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        PlanarSurfaceBuild(Document,Row("profile",Row("width_mm",40)));
        var Seed=Features(Document).Single(Item=>Item.Name=="PlanarSurfaceFeature"); Seed.Name="SeedSurface";
        var Profile=Features(Document).Single(Item=>Item.Name=="SurfaceProfile"); Profile.Name="SeedProfile";
        var Body=Array(NativeCast<IPartDoc>(Document).GetBodies2(1,false)).Cast<IBody2>().Single();
        var Edges=Array(Body.GetEdges()).Cast<IEdge>().Where(Edge=> {
            var Ends=FilletEndpoints(Edge); return Ends!=null && ((FilletPoint(Ends[0],new[]{.040,0.0,0.0}) && FilletPoint(Ends[1],new[]{.040,.020,0.0})) ||
                (FilletPoint(Ends[1],new[]{.040,0.0,0.0}) && FilletPoint(Ends[0],new[]{.040,.020,0.0})));
        }).ToArray();
        Check(Edges.Length==1,"Select unique x=40 seed edge"); var Before=new HashSet<string>(Features(Document).Select(Item=>Item.Name)); Document.ClearSelection2(true);
        Check(NativeCast<IEntity>(Edges[0]).Select4(false,null),"Select exact seed surface edge");
        Document.InsertExtendSurface(false,0,NumberValue(MapValue(Program["operation"]),"distance_mm")*.001); Rebuild(Document);
        var Added=Features(Document).Where(Item=>!Before.Contains(Item.Name) && Item.GetTypeName2()=="ExtendRefSurface").ToArray();
        Check(Added.Length==1 && Added[0].GetDefinition() is ISurfaceExtendFeatureData,"Find unique typed surface extension");
        Added[0].Name="ExtendSurfaceFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }
    void ExtendSurfaceEdit(IModelDoc2 Document,string Parameter,double Distance)
    {
        Check(Parameter=="distance_mm" && Distance>=10 && Distance<=20,"Surface extension distance outside supported domain");
        var Owner=Features(Document).Single(Item=>Item.Name=="ExtendSurfaceFeature"); var Data=Owner.GetDefinition() as ISurfaceExtendFeatureData;
        Check(Data!=null,"Read ExtendSurfaceFeature definition"); double Old=Data.Distance;
        Check(Data!=null && Data.AccessSelections(Document,null),"Access surface extension edit"); bool Access=true;
        try { Data.Distance=Distance*.001; bool Modified=Owner.ModifyDefinition(Data,Document,null); Access=false; Check(Modified,"Modify surface extension distance"); }
        finally { if(Access) Data.ReleaseSelectionAccess(); }
        Rebuild(Document);
        EnsureFeatureLength(Document,new[]{Owner},()=>((ISurfaceExtendFeatureData)Owner.GetDefinition()).Distance,Old,Distance*.001,"Modify surface extension distance");
    }
    Dictionary<string,object> ExtendSurfaceMeasure(IModelDoc2 Document,string Label)
    {
        var Reading=Measure(Document,Label,false); var Part=NativeCast<IPartDoc>(Document);
        var Solids=Array(Part.GetBodies2(0,false)); var Surfaces=Array(Part.GetBodies2(1,false)).Cast<IBody2>().ToArray();
        Check(Solids.Length==0 && Surfaces.Length==1,"Extended surface requires one sheet body"); Reading["surface_body_count"]=1;
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Seed=Tree.Single(Feature=>Feature.Name=="SeedSurface"); var Owner=Tree.Single(Feature=>Feature.Name=="ExtendSurfaceFeature"); var Body=Surfaces[0];
        var Faces=Array(Body.GetFaces()).Cast<IFace2>().ToArray(); var Edges=Array(Body.GetEdges()).Cast<IEdge>().ToArray();
        Check(Faces.Length==1 && Edges.All(Edge=>FilletEndpoints(Edge)!=null),"Extended surface topology differs"); var Face=Faces[0]; var Plane=NativeCast<ISurface>(Face.GetSurface());
        Check(Plane.IsPlane(),"Extended result must be planar"); var FaceOwner=Face.GetFeature() as IFeature;
        Reading["sheet_body"]=Row("bounds_mm",MirrorBounds(Body),"face_count",Faces.Length,"edge_count",Edges.Length,"area_mm2",Face.GetArea()*1e6,
            "normal",Face.Normal,"plane_params_m",Plane.PlaneParams,"face_owner",FaceOwner==null?null:FaceOwner.Name,
            "edges",Edges.Select(Edge=>Row("endpoints_mm",FilletEndpoints(Edge).Select(Point=>Point.Select(Value=>Value*1000).ToArray()).ToArray(),"coedge_count",Array(Edge.GetCoEdges()).Length)).ToArray());
        var Profile=Tree.Single(FeatureItem=>FeatureItem.Name=="SeedProfile"); var Sketch=NativeCast<ISketch>(Profile.GetSpecificFeature2());
        Reading["seed_profile"]=Row("fully_defined",Sketch.GetConstrainedStatus()==3,"entities",Array(Sketch.GetSketchSegments()).Select(RelationEntity).ToArray());
        var Data=Owner.GetDefinition() as ISurfaceExtendFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access surface extension source");
        try {
            var Items=Array(Data.Items); Check(Items.Length==Data.GetItemsCount(),"Extension source count differs");
            Reading["extend_surface"]=Row("distance_m",Data.Distance,"type",Data.Type,"end_condition",Data.EndCondition,"items",Items.Select(Item=> {
                var Edge=Item as IEdge; Check(Edge!=null,"Extension source must be an edge"); var Original=NativeCast<IBody2>(Edge.GetBody());
                var Adjacent=Array(Original.GetFaces()).Cast<IFace2>().ToArray(); Check(Adjacent.Length==1,"Extension source body must have one face");
                return Row("endpoints_mm",FilletEndpoints(Edge).Select(Point=>Point.Select(Value=>Value*1000).ToArray()).ToArray(),
                    "seed_owner_equality",app.IsSame(Adjacent[0].GetFeature(),Seed),"seed_bounds_mm",MirrorBounds(Original),"seed_area_mm2",Adjacent[0].GetArea()*1e6);
            }).ToArray());
        } finally { Data.ReleaseSelectionAccess(); }
        return Reading;
    }
}
