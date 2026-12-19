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
    static bool IsSheetParametersProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="sheet_parameters";
    }
    static void CheckSheetParametersProgram(Dictionary<string,object> Program,double Thickness,bool Complete)
    {
        var Keys=new[]{"bindings","operation","profile","recipe_sha256","schema","seed"}; if(Complete) Keys=Keys.Concat(new[]{"edits","variants"}).ToArray();
        Check(Program.Keys.OrderBy(Key=>Key).SequenceEqual(Keys.OrderBy(Key=>Key)),"Invalid sheet parameter program fields");
        var Seed=MapValue(Program["seed"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        var Bindings=MapValue(Program["bindings"]); var Binding=MapValue(Bindings["thickness_mm"]);
        Check(Thickness>=1 && Thickness<=2 && Program["schema"] is int && (int)Program["schema"]==1
            && TextValue(Program,"recipe_sha256")=="5c61dddb2a083dc59d0749969b3f15115435a6e0dcce1985002c976ac9b75111"
            && Seed.Count==2 && TextValue(Seed,"kind")=="sheet" && TextValue(Seed,"source_sha256")=="1890d8ea4e4ea79b698fecdd53f99a51e73cbf0ad6b13beb3fcfe50376c72bad"
            && Profile.Count==3 && TextValue(Profile,"kind")=="sheet_rectangle" && NumberValue(Profile,"width_mm")==40 && NumberValue(Profile,"height_mm")==20
            && Op.Count==6 && TextValue(Op,"kind")=="sheet_parameters" && NumberValue(Op,"thickness_mm")==Thickness && NumberValue(Op,"radius_mm")==2
            && NumberValue(Op,"k_factor")==.4 && TextValue(Op,"effect")=="keeps" && TextValue(Op,"feature_name")=="RecipeSheetParameters"
            && Bindings.Count==1 && Binding.Count==2 && TextValue(Binding,"owner")=="RecipeSheetParameters" && TextValue(Binding,"field")=="sheet.thickness","Invalid sheet parameter contract");
        if(!Complete) return;
        var Edits=Array(Program["edits"]); Check(Edits.Length==1 && Array(Program["variants"]).Length==0,"Invalid sheet parameter edits");
        var Edit=MapValue(Edits[0]); double Other=NumberValue(Edit,"value"); var Params=MapValue(Edit["parameters"]);
        Check(Edit.Count==4 && TextValue(Edit,"parameter")=="thickness_mm" && Params.Count==1 && NumberValue(Params,"thickness_mm")==Other && Other>=1 && Other<=2 && Other!=Thickness,"Invalid sheet parameter edit");
        CheckSheetParametersProgram(MapValue(Edit["program"]),Other,false);
    }
    static void CheckSheetParametersCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Params=MapValue(Case["parameters"]);
        Check(TextValue(Case,"recipe")=="sm-parameters" && Params.Count==1 && Options.Count==4 && TextValue(Options,"basis")=="XY"
            && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline","Invalid sheet parameter scope");
        CheckSheetParametersProgram(MapValue(Options["program"]),NumberValue(Params,"thickness_mm"),true);
    }
    void SetSheetParameters(IModelDoc2 Document,double Thickness)
    {
        Check(Thickness>=1 && Thickness<=2,"Sheet parameter thickness outside supported domain");
        var Feature=Features(Document).Single(Item=>Item.Name=="RecipeSheetParameters"); var Data=Feature.GetDefinition() as ISheetMetalFeatureData;
        double Old=SheetBodyThickness(Document)*.001;
        Check(Data!=null && Data.AccessSelections(Document,null),"Access sheet parameters"); bool Access=true;
        try {
            var Allowance=Data.GetCustomBendAllowance(); Check(Allowance!=null,"Access custom bend allowance");
            Allowance.Type=2; Allowance.KFactor=.4; Data.SetCustomBendAllowance(Allowance); Data.BendRadius=.002; Data.Thickness=Thickness*.001;
            Data.UseAutoRelief=true; Data.AutoReliefType=1;
            bool Modified=Feature.ModifyDefinition(Data,Document,null); Access=false; Check(Modified,"Modify native sheet parameters");
        } finally { if(Access) Data.ReleaseSelectionAccess(); }
        Rebuild(Document);
        EnsureFeatureLength(Document,new[]{Feature,Features(Document).Single(Item=>Item.Name=="RecipeFeature")},()=>SheetBodyThickness(Document)*.001,Old,Thickness*.001,"Modify native sheet parameters thickness");
    }
    void SheetParametersBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        SheetBaseBuild(Document,Row("operation",Row("thickness_mm",1)));
        var Sheets=Features(Document).Where(Feature=>Feature.GetTypeName2()=="SheetMetal").ToArray();
        Check(Sheets.Length==1 && Sheets[0].GetDefinition() is ISheetMetalFeatureData,"Find unique native sheet parameters");
        Sheets[0].Name="RecipeSheetParameters";
        SheetBaseOwnsParameters(Document,false,0);
        SetSheetParameters(Document,NumberValue(MapValue(Program["operation"]),"thickness_mm"));
    }
}
