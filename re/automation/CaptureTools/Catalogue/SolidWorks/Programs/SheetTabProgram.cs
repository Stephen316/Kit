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
    static bool IsSheetTabProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="sheet_tab";
    }
    static void CheckSheetTabCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]); var Seed=MapValue(Program["seed"]);
        var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        Check(TextValue(Case,"recipe")=="sm-tab" && MapValue(Case["parameters"]).Count==0 && Options.Count==4
            && TextValue(Options,"basis")=="XY" && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline"
            && Program.Keys.OrderBy(Key=>Key).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"})
            && Program["schema"] is int && (int)Program["schema"]==1 && TextValue(Program,"recipe_sha256")=="4b241c0f592d81645068daf3119db9ef19ad3536d2bb2e948392455dd3aee7d1"
            && Seed.Count==2 && TextValue(Seed,"kind")=="sheet" && TextValue(Seed,"source_sha256")=="1890d8ea4e4ea79b698fecdd53f99a51e73cbf0ad6b13beb3fcfe50376c72bad"
            && Profile.Count==4 && TextValue(Profile,"kind")=="sheet_tab_rectangle" && NumberValue(Profile,"width_mm")==10 && NumberValue(Profile,"height_mm")==10
            && Array(Profile["origin_mm"]).Select(Convert.ToDouble).SequenceEqual(new[]{40.0,5.0,1.0})
            && Op.Count==3 && TextValue(Op,"kind")=="sheet_tab" && TextValue(Op,"effect")=="adds" && TextValue(Op,"feature_name")=="RecipeFeature"
            && MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0,"Invalid sheet tab contract");
    }
    void SheetTabBuild(IModelDoc2 Document)
    {
        SheetBaseBuild(Document,Row("operation",Row("thickness_mm",1)));
        var Tree=Features(Document); Tree.Single(Feature=>Feature.Name=="RecipeFeature").Name="SeedSheet";
        Tree.Single(Feature=>Feature.Name=="RecipeProfile").Name="SeedProfile";
        var Sheet=Tree.Single(Feature=>Feature.GetTypeName2()=="SheetMetal"); var Data=Sheet.GetDefinition() as ISheetMetalFeatureData;
        Check(Data!=null && Data.AccessSelections(Document,null),"Access seed sheet relief"); bool Access=true;
        try { Data.UseAutoRelief=true; Data.AutoReliefType=1; bool Modified=Sheet.ModifyDefinition(Data,Document,null); Access=false; Check(Modified,"Set rectangular seed relief"); }
        finally { if(Access) Data.ReleaseSelectionAccess(); }
        Rebuild(Document);
        var Face=ReferenceFace(Document,new[]{0.0,0,1}); var Sketch=BeginSketch(Document,"XY",NativeCast<IEntity>(Face));
        var Edges=Rectangle(Document,Sketch,"XY",.040,.005,.050,.015,.001);
        foreach(var Edge in Edges) SketchRelation(Document,"sgFIXED",Edge);
        var Profile=EndSketch(Document,Sketch,"RecipeProfile"); bool Flip=IsFrameFlip(Sketch,"XY");
        var Allowance=Document.FeatureManager.CreateCustomBendAllowance(); Check(Allowance!=null,"Create tab bend allowance"); Allowance.Type=2; Allowance.KFactor=.5;
        Document.ClearSelection2(true); Check(Profile.Select2(false,0),"Select exact tab profile");
        var TabFeature=Document.FeatureManager.InsertSheetMetalBaseFlange2(.001,!Flip,.001,0,0,false,0,0,0,Allowance,true,(int)SolidWorks.Interop.swconst.swSheetMetalReliefTypes_e.swSheetMetalReliefRectangular,0,0,0,false,true,false,true);
        Check(TabFeature!=null && TabFeature.GetTypeName2()=="SMBaseFlange" && TabFeature.GetDefinition() is IBaseFlangeFeatureData,"Create typed sheet tab");
        TabFeature.Name="RecipeFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }
    Dictionary<string,object> SheetTabMeasure(IModelDoc2 Document,string Label)
    {
        var Reading=SheetBaseMeasure(Document,Label); var Tree=Features(Document);
        var Owner=Tree.Single(Feature=>Feature.Name=="RecipeFeature"); var Seed=Tree.Single(Feature=>Feature.Name=="SeedSheet");
        var Profile=Tree.Single(Feature=>Feature.Name=="RecipeProfile"); var Sketch=NativeCast<ISketch>(Profile.GetSpecificFeature2());
        var Data=Owner.GetDefinition() as IBaseFlangeFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access tab profile support");
        try {
            int Type=0; var Face=Sketch.GetReferenceEntity(ref Type) as IFace2;
            Check(Face!=null,"Tab support must be a face");
            Reading["tab_support"]=Row("normal",Face.Normal,"area_mm2",Face.GetArea()*1e6,
                "plane_params_m",NativeCast<ISurface>(Face.GetSurface()).PlaneParams,"owner_equality",app.IsSame(Face.GetFeature(),Seed));
        } finally { Data.ReleaseSelectionAccess(); }
        return Reading;
    }
}
