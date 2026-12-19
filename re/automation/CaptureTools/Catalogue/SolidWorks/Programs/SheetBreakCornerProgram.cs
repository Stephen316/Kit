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
    static bool IsSheetBreakCornerProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="sheet_break_corner";
    }
    static void CheckSheetBreakCornerProgram(Dictionary<string,object> Program,double Distance,bool Complete)
    {
        var Keys=new[]{"bindings","operation","profile","recipe_sha256","schema","seed"}; if(Complete) Keys=Keys.Concat(new[]{"edits","variants"}).ToArray();
        Check(Program.Keys.OrderBy(Key=>Key).SequenceEqual(Keys.OrderBy(Key=>Key)),"Invalid break corner program fields");
        var Seed=MapValue(Program["seed"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        var Bindings=MapValue(Program["bindings"]); var Binding=MapValue(Bindings["distance_mm"]);
        Check(Distance>=4 && Distance<=5 && Program["schema"] is int && (int)Program["schema"]==1
            && TextValue(Program,"recipe_sha256")=="c2fbc3d64adb09c2f8e426923fe0d96f5b478554cf458288cd14fc21855fd2d5"
            && Seed.Count==2 && TextValue(Seed,"kind")=="sheet" && TextValue(Seed,"source_sha256")=="1890d8ea4e4ea79b698fecdd53f99a51e73cbf0ad6b13beb3fcfe50376c72bad"
            && Profile.Count==3 && TextValue(Profile,"kind")=="sheet_rectangle" && NumberValue(Profile,"width_mm")==40 && NumberValue(Profile,"height_mm")==20
            && Op.Count==4 && TextValue(Op,"kind")=="sheet_break_corner" && NumberValue(Op,"distance_mm")==Distance
            && TextValue(Op,"effect")=="removes" && TextValue(Op,"feature_name")=="BreakCornerFeature"
            && Bindings.Count==1 && Binding.Count==2 && TextValue(Binding,"owner")=="BreakCornerFeature" && TextValue(Binding,"field")=="corner.distance","Invalid break corner contract");
        if(!Complete) return;
        var Edits=Array(Program["edits"]); Check(Edits.Length==1 && Array(Program["variants"]).Length==0,"Invalid break corner edit roster");
        var Edit=MapValue(Edits[0]); double Other=NumberValue(Edit,"value"); var Params=MapValue(Edit["parameters"]);
        Check(Edit.Count==4 && TextValue(Edit,"parameter")=="distance_mm" && Params.Count==1 && NumberValue(Params,"distance_mm")==Other && Other>=4 && Other<=5 && Other!=Distance,"Invalid break corner edit");
        CheckSheetBreakCornerProgram(MapValue(Edit["program"]),Other,false);
    }
    static void CheckSheetBreakCornerCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Params=MapValue(Case["parameters"]);
        Check(TextValue(Case,"recipe")=="sm-break-corner" && Params.Count==1 && Options.Count==4 && TextValue(Options,"basis")=="XY"
            && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline","Invalid break corner scope");
        CheckSheetBreakCornerProgram(MapValue(Options["program"]),NumberValue(Params,"distance_mm"),true);
    }
    void SheetBreakCornerBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        SheetBaseBuild(Document,Row("operation",Row("thickness_mm",1)));
        var Sheet=Features(Document).Single(Item=>Item.GetTypeName2()=="SheetMetal"); var SheetData=Sheet.GetDefinition() as ISheetMetalFeatureData;
        Check(SheetData!=null && SheetData.AccessSelections(Document,null),"Access sheet seed relief"); bool Access=true;
        try { SheetData.UseAutoRelief=true; SheetData.AutoReliefType=1; bool Modified=Sheet.ModifyDefinition(SheetData,Document,null); Access=false; Check(Modified,"Set rectangular seed relief"); }
        finally { if(Access) SheetData.ReleaseSelectionAccess(); }
        Rebuild(Document);
        var Face=ReferenceFace(Document,new[]{0.0,0,1}); Document.ClearSelection2(true);
        Check(NativeCast<IEntity>(Face).Select4(false,null),"Select exact seed flange face");
        double Before=SheetBodyVolume(Document);
        Document.InsertSheetMetalBreakCorner(1,NumberValue(MapValue(Program["operation"]),"distance_mm")*.001);
        var Matches=Features(Document).Where(Item=>Item.GetTypeName2()=="BreakCorner").ToArray();
        Check(Matches.Length==1 && Matches[0].GetDefinition() is IBreakCornerFeatureData,"Create unique typed break corner");
        Matches[0].Name="BreakCornerFeature"; Document.ClearSelection2(true); Rebuild(Document);
        // a face-sourced break corner defaults to internal corners only, which a plain flange outline does not have
        var Corner=Matches[0].GetDefinition() as IBreakCornerFeatureData; bool Internal=false;
        if(SheetBodyVolume(Document)>=Before-1e-3 && Corner!=null && Corner.AccessSelections(Document,null)) {
            bool Open=true;
            try { Internal=Corner.InternalCornersOnly; Corner.InternalCornersOnly=false; bool Modified=Matches[0].ModifyDefinition(Corner,Document,null); Open=false; Check(Modified,"Include external break corners"); }
            finally { if(Open) Corner.ReleaseSelectionAccess(); }
            Rebuild(Document);
        }
        bool Warning; int Error=Matches[0].GetErrorCode2(out Warning);
        Check(SheetBodyVolume(Document)<Before-1e-3,"Break corner removed no material from "+Before+" mm3, error "+Error+" warning "+Warning+" internal only "+Internal);
    }
    void SheetBreakCornerEdit(IModelDoc2 Document,string Parameter,double Distance)
    {
        Check(Parameter=="distance_mm" && Distance>=4 && Distance<=5,"Break corner distance outside supported domain");
        var Feature=Features(Document).Single(Item=>Item.Name=="BreakCornerFeature"); var Data=Feature.GetDefinition() as IBreakCornerFeatureData;
        Check(Data!=null && Data.AccessSelections(Document,null),"Access break corner edit"); bool Access=true;
        try { Data.Distance=Distance*.001; bool Modified=Feature.ModifyDefinition(Data,Document,null); Access=false; Check(Modified,"Modify break corner distance"); }
        finally { if(Access) Data.ReleaseSelectionAccess(); }
        Rebuild(Document);
    }
    Dictionary<string,object> SheetBreakCornerMeasure(IModelDoc2 Document,string Label)
    {
        var Reading=SheetBaseMeasure(Document,Label); var Tree=Features(Document);
        var Owner=Tree.Single(Item=>Item.Name=="BreakCornerFeature"); var Seed=Tree.Single(Item=>Item.Name=="RecipeFeature");
        var Data=Owner.GetDefinition() as IBreakCornerFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access break corner selection");
        try {
            var Entities=Array(Data.Entities); Check(Entities.Length==1 && Entities[0] is IFace2,"Break corner requires one source face");
            var Face=(IFace2)Entities[0]; var Surface=NativeCast<ISurface>(Face.GetSurface()); Check(Surface.IsPlane(),"Break corner source must be planar");
            Reading["break_corner"]=Row("type",Data.BreakType,"distance_m",Data.Distance,"centered_on_bend_lines",Data.CenteredOnBendLines,
                "internal_corners_only",Data.InternalCornersOnly,"source_normal",Face.Normal,"source_plane_m",Surface.PlaneParams,"source_owner_equality",app.IsSame(Face.GetFeature(),Seed));
        } finally { Data.ReleaseSelectionAccess(); }
        var Part=NativeCast<IPartDoc>(Document); var Body=Array(Part.GetBodies2(0,false)).Cast<IBody2>().Single();
        Reading["break_corner_faces"]=Array(Body.GetFaces()).Cast<IFace2>().Where(Face=>NativeCast<ISurface>(Face.GetSurface()).IsPlane()).Select(Face=>Row("normal",Face.Normal,"area_mm2",Face.GetArea()*1e6,"plane_params_m",NativeCast<ISurface>(Face.GetSurface()).PlaneParams)).ToArray();
        return Reading;
    }
}
