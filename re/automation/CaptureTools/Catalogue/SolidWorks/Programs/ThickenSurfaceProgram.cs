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
    static bool IsThickenSurfaceProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="thicken_surface";
    }
    static void CheckThickenSurfaceProgram(Dictionary<string,object> Program,double Distance,bool Complete)
    {
        var Keys=new[]{"bindings","operation","profile","recipe_sha256","schema","seed"}; if(Complete) Keys=Keys.Concat(new[]{"edits","variants"}).ToArray();
        Check(Program.Keys.OrderBy(Key=>Key).SequenceEqual(Keys.OrderBy(Key=>Key)),"Invalid thicken surface program fields");
        var Seed=MapValue(Program["seed"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        var Bindings=MapValue(Program["bindings"]); var Binding=MapValue(Bindings["thickness_mm"]);
        Check(Distance>=2 && Distance<=3 && Program["schema"] is int && (int)Program["schema"]==1
            && TextValue(Program,"recipe_sha256")=="c161cbde6f9d65d0174863b9fde679ecc3d15f945ca7b450c31299b1ddceca5c"
            && Seed.Count==2 && TextValue(Seed,"kind")=="surface" && TextValue(Seed,"source_sha256")=="f9c04e866725bb469511ba3d2648f66933e3c07590ee8d0a96124d2d32f2a164"
            && Profile.Count==3 && TextValue(Profile,"kind")=="rectangle" && NumberValue(Profile,"width_mm")==40 && NumberValue(Profile,"height_mm")==20
            && Op.Count==4 && TextValue(Op,"kind")=="thicken_surface" && NumberValue(Op,"thickness_mm")==Distance
            && TextValue(Op,"effect")=="none" && TextValue(Op,"feature_name")=="ThickenFeature"
            && Bindings.Count==1 && Binding.Count==2 && TextValue(Binding,"owner")=="ThickenFeature" && TextValue(Binding,"field")=="surface.thickness","Invalid thicken surface contract");
        if(!Complete) return;
        var Edits=Array(Program["edits"]); Check(Edits.Length==1 && Array(Program["variants"]).Length==0,"Invalid thicken surface edit roster");
        var Edit=MapValue(Edits[0]); double Other=NumberValue(Edit,"value"); var Params=MapValue(Edit["parameters"]);
        Check(Edit.Count==4 && TextValue(Edit,"parameter")=="thickness_mm" && Params.Count==1 && NumberValue(Params,"thickness_mm")==Other && Other>=2 && Other<=3 && Other!=Distance,"Invalid thicken surface distance edit");
        CheckThickenSurfaceProgram(MapValue(Edit["program"]),Other,false);
    }
    static void CheckThickenSurfaceCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Params=MapValue(Case["parameters"]);
        Check(TextValue(Case,"recipe")=="thicken" && Params.Count==1 && Options.Count==4 && TextValue(Options,"basis")=="XY"
            && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline","Invalid thicken surface scope");
        CheckThickenSurfaceProgram(MapValue(Options["program"]),NumberValue(Params,"thickness_mm"),true);
    }
    void ThickenSurfaceBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        PlanarSurfaceBuild(Document,Row("profile",Row("width_mm",40)));
        var Seed=Features(Document).Single(Item=>Item.Name=="PlanarSurfaceFeature"); Seed.Name="SeedSurface";
        var Profile=Features(Document).Single(Item=>Item.Name=="SurfaceProfile"); Profile.Name="SeedProfile";
        var Body=Array(NativeCast<IPartDoc>(Document).GetBodies2(1,false)).Cast<IBody2>().Single();
        var Face=Array(Body.GetFaces()).Cast<IFace2>().Single(); var Normal=Face.Normal as double[];
        Check(Normal!=null && Normal.Length==3 && Math.Abs(Normal[0])<1e-8 && Math.Abs(Normal[1])<1e-8 && Math.Abs(Math.Abs(Normal[2])-1)<1e-8,"Seed surface normal differs");
        Document.ClearSelection2(true); Check(Body.Select(false,1),"Select exact seed surface body with mark one");
        var Added=Document.FeatureManager.FeatureBossThicken(NumberValue(MapValue(Program["operation"]),"thickness_mm")*.001,Normal[2]>0?0:1,0,false,false,false,true);
        Check(Added!=null && Added.GetTypeName2()=="Thicken" && Added.GetDefinition() is IThickenFeatureData,"Create typed thicken boss");
        Added.Name="ThickenFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }
    void ThickenSurfaceEdit(IModelDoc2 Document,string Parameter,double Thickness)
    {
        Check(Parameter=="thickness_mm" && Thickness>=2 && Thickness<=3,"Thicken thickness outside supported domain");
        var Owner=Features(Document).Single(Item=>Item.Name=="ThickenFeature"); var Data=Owner.GetDefinition() as IThickenFeatureData;
        Check(Data!=null && Data.AccessSelections(Document,null),"Access thicken surface edit"); bool Access=true;
        try { Data.Thickness=Thickness*.001; bool Modified=Owner.ModifyDefinition(Data,Document,null); Access=false; Check(Modified,"Modify thicken thickness"); }
        finally { if(Access) Data.ReleaseSelectionAccess(); }
        Rebuild(Document);
    }
    Dictionary<string,object> ThickenSurfaceMeasure(IModelDoc2 Document,string Label)
    {
        var Reading=Measure(Document,Label,false); var Part=NativeCast<IPartDoc>(Document);
        var Solids=Array(Part.GetBodies2(0,false)).Cast<IBody2>().ToArray(); var Surfaces=Array(Part.GetBodies2(1,false)).Cast<IBody2>().ToArray();
        Check(Solids.Length==1 && Surfaces.Length<=1,"Thicken result body roster differs"); Reading["surface_body_count"]=Surfaces.Length;
        Reading["result_body"]=MirrorBodyWitness(Solids[0],MirrorMass(Solids[0]));
        Reading["retained_sheets"]=Surfaces.Select(Body=> {
            var Faces=Array(Body.GetFaces()).Cast<IFace2>().ToArray(); Check(Faces.Length==1,"Retained source sheet face count differs");
            return Row("visible",Body.Visible,"bounds_mm",MirrorBounds(Body),"area_mm2",Faces[0].GetArea()*1e6);
        }).ToArray();
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Seed=Tree.Single(Feature=>Feature.Name=="SeedSurface"); var Owner=Tree.Single(Feature=>Feature.Name=="ThickenFeature");
        var Profile=Tree.Single(Feature=>Feature.Name=="SeedProfile"); var Sketch=NativeCast<ISketch>(Profile.GetSpecificFeature2());
        Reading["seed_profile"]=Row("fully_defined",Sketch.GetConstrainedStatus()==3,"entities",Array(Sketch.GetSketchSegments()).Select(RelationEntity).ToArray());
        var Data=Owner.GetDefinition() as IThickenFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access thicken source");
        try {
            var Source=Data.Surface as IBody2; Check(Source!=null,"Thicken source sheet body missing"); var Faces=Array(Source.GetFaces()).Cast<IFace2>().ToArray();
            Check(Faces.Length==1,"Thicken source must have one face"); var Face=Faces[0]; var Plane=NativeCast<ISurface>(Face.GetSurface()); Check(Plane.IsPlane(),"Thicken source must be planar");
            Reading["thicken_surface"]=Row("thickness_m",Data.Thickness,"side",Data.ThicknessSide,"boss",Data.IsBossFeature(),"fill_volume",Data.FillVolume,
                "source",Row("normal",Face.Normal,"area_mm2",Face.GetArea()*1e6,"bounds_mm",MirrorBounds(Source),"plane_params_m",Plane.PlaneParams,
                    "owner_equality",app.IsSame(Face.GetFeature(),Seed)));
        } finally { Data.ReleaseSelectionAccess(); }
        return Reading;
    }
}
