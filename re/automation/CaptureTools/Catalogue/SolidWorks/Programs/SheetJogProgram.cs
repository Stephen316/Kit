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
    static bool IsSheetJogProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="sheet_jog";
    }
    static void CheckSheetJogCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]); var Seed=MapValue(Program["seed"]);
        var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        Check(TextValue(Case,"recipe")=="sm-jog" && MapValue(Case["parameters"]).Count==0 && Options.Count==4
            && TextValue(Options,"basis")=="XY" && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline"
            && Program.Keys.OrderBy(Key=>Key).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"})
            && Program["schema"] is int && (int)Program["schema"]==1 && TextValue(Program,"recipe_sha256")=="bdcb6ed021934c7f193d2193867f4ee7c248ce9bd41624c79af96a7d7b53a2fb"
            && Seed.Count==2 && TextValue(Seed,"kind")=="sheet" && TextValue(Seed,"source_sha256")=="1890d8ea4e4ea79b698fecdd53f99a51e73cbf0ad6b13beb3fcfe50376c72bad"
            && Profile.Count==3 && TextValue(Profile,"kind")=="sheet_rectangle" && NumberValue(Profile,"width_mm")==40 && NumberValue(Profile,"height_mm")==20
            && Op.Count==5 && TextValue(Op,"kind")=="sheet_jog" && NumberValue(Op,"angle_deg")==90 && NumberValue(Op,"offset_mm")==5
            && TextValue(Op,"effect")=="adds" && TextValue(Op,"feature_name")=="JogFeature"
            && MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0,"Invalid jog contract");
    }
    void SheetJogBuild(IModelDoc2 Document)
    {
        SheetBaseBuild(Document,Row("operation",Row("thickness_mm",1)));
        var Sheet=Features(Document).Single(Item=>Item.GetTypeName2()=="SheetMetal"); var Data=Sheet.GetDefinition() as ISheetMetalFeatureData;
        Check(Data!=null && Data.AccessSelections(Document,null),"Access sheet seed relief"); bool Access=true;
        try { Data.UseAutoRelief=true; Data.AutoReliefType=1; bool Modified=Sheet.ModifyDefinition(Data,Document,null); Access=false; Check(Modified,"Set rectangular seed relief"); }
        finally { if(Access) Data.ReleaseSelectionAccess(); }
        Rebuild(Document);
        var Face=ReferenceFace(Document,new[]{0.0,0,1}); var Sketch=BeginSketch(Document,"XY",NativeCast<IEntity>(Face));
        var First=Transform(new[]{.020,0.0,.001},Sketch.ModelToSketchTransform); var Last=Transform(new[]{.020,.020,.001},Sketch.ModelToSketchTransform);
        var Segment=Document.SketchManager.CreateLine(First[0],First[1],0,Last[0],Last[1],0);
        Check(Segment!=null,"Create sketched bend line"); SketchRelation(Document,"sgFIXED",Segment);
        var Profile=EndSketch(Document,Sketch,"BendProfile"); Document.ClearSelection2(true);
        Check(Profile.Select2(false,0),"Select exact bend line sketch");
        Check(Document.Extension.SelectByRay(.010,.010,.010,0,0,-1,.00001,2,true,0,0),"Select fixed sheet side at x less than bend line");
        Document.InsertSheetMetalJog(Math.PI/2,.001,.005,false,false,3,1);
        var Jogs=Features(Document).Where(Item=>Item.GetTypeName2()=="Jog").ToArray();
        Check(Jogs.Length==1 && Jogs[0].GetDefinition() is IJogFeatureData,"Create unique typed jog");
        Jogs[0].Name="JogFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }
    Dictionary<string,object> SheetJogMeasure(IModelDoc2 Document,string Label)
    {
        var Reading=SheetBaseMeasure(Document,Label); var Tree=Features(Document);
        var Owner=Tree.Single(Item=>Item.Name=="JogFeature"); var Profile=Tree.Single(Item=>Item.Name=="BendProfile");
        var Sketch=NativeCast<ISketch>(Profile.GetSpecificFeature2());
        Reading["bend_profile"]=Row("fully_defined",Sketch.GetConstrainedStatus()==3,"entities",Array(Sketch.GetSketchSegments()).Select(RelationEntity).ToArray());
        var Data=Owner.GetDefinition() as IJogFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access jog references");
        try {
            var Face=Data.FixedFace as IFace2; Check(Face!=null,"Jog fixed face missing"); var Surface=NativeCast<ISurface>(Face.GetSurface()); Check(Surface.IsPlane(),"Fixed face must be planar");
            var Parent=Face.GetFeature() as IFeature; var Point=Data.FixedPoint as double[]; Check(Point!=null && Point.Length==3,"Jog fixed point missing");
            Reading["jog"]=Row("angle_rad",Data.JogAngle,"position_type",Data.JogPositionType,"reverse",Data.ReverseDirection,
                "default_radius",Data.UseDefaultBendRadius,"radius_m",Data.BendRadius,"default_allowance",Data.UseDefaultBendAllowance,
                "offset_m",Data.OffsetDistance,"offset_type",Data.OffsetType,"dimension_position",Data.DimensionPositionType,"fixed_projected_length",Data.FixProjectedLength,
                "fixed_point_mm",Point.Select(Value=>Value*1000).ToArray(),"fixed_normal",Face.Normal,"fixed_plane_m",Surface.PlaneParams,"fixed_owner",Parent==null?null:Parent.Name);
        } finally { Data.ReleaseSelectionAccess(); }
        var Body=Array(NativeCast<IPartDoc>(Document).GetBodies2(0,false)).Cast<IBody2>().Single();
        Reading["bend_cylinders"]=Array(Body.GetFaces()).Cast<IFace2>().Select(Face=>new { Face, Surface=NativeCast<ISurface>(Face.GetSurface()) }).Where(Item=>Item.Surface.IsCylinder()).Select(Item=> {
            var Params=(double[])Item.Surface.CylinderParams; return Row("axis_point_mm",Params.Take(3).Select(Value=>Value*1000).ToArray(),"axis_direction",Params.Skip(3).Take(3).ToArray(),"radius_mm",Params[6]*1000,"area_mm2",Item.Face.GetArea()*1e6);
        }).ToArray();
        return Reading;
    }
}
