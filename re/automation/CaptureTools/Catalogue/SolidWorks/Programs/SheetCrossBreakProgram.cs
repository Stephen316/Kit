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
    static bool IsSheetCrossBreakProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="sheet_cross_break";
    }
    static void CheckSheetCrossBreakCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]); var Seed=MapValue(Program["seed"]);
        var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        Check(TextValue(Case,"recipe")=="sm-cross-break" && MapValue(Case["parameters"]).Count==0 && Options.Count==4
            && TextValue(Options,"basis")=="XY" && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline"
            && Program.Keys.OrderBy(Key=>Key).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"})
            && Program["schema"] is int && (int)Program["schema"]==1 && TextValue(Program,"recipe_sha256")=="62cbdd7a39bedda7ea2d516304d8228f213a7b2d637707528d853fe0721f95ce"
            && Seed.Count==2 && TextValue(Seed,"kind")=="sheet" && TextValue(Seed,"source_sha256")=="1890d8ea4e4ea79b698fecdd53f99a51e73cbf0ad6b13beb3fcfe50376c72bad"
            && Profile.Count==3 && TextValue(Profile,"kind")=="sheet_rectangle" && NumberValue(Profile,"width_mm")==40 && NumberValue(Profile,"height_mm")==20
            && Op.Count==4 && TextValue(Op,"kind")=="sheet_cross_break" && NumberValue(Op,"angle_deg")==1 && TextValue(Op,"effect")=="keeps" && TextValue(Op,"feature_name")=="CrossBreakFeature"
            && MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0,"Invalid cross-break contract");
    }
    void SheetCrossBreakBuild(IModelDoc2 Document)
    {
        SheetBaseBuild(Document,Row("operation",Row("thickness_mm",1)));
        var Sheet=Features(Document).Single(Feature=>Feature.GetTypeName2()=="SheetMetal"); var Data=Sheet.GetDefinition() as ISheetMetalFeatureData;
        Check(Data!=null && Data.AccessSelections(Document,null),"Access seed sheet relief"); bool Access=true;
        try { Data.UseAutoRelief=true; Data.AutoReliefType=1; bool Modified=Sheet.ModifyDefinition(Data,Document,null); Access=false; Check(Modified,"Set rectangular seed relief"); }
        finally { if(Access) Data.ReleaseSelectionAccess(); }
        Rebuild(Document);
        var Face=ReferenceFace(Document,new[]{0.0,0,1}); Document.ClearSelection2(true);
        Check(NativeCast<IEntity>(Face).Select4(false,null),"Select exact cross-break seed face");
        var Cross=Document.FeatureManager.InsertCrossBreak(Math.PI/180,.001);
        Check(Cross!=null && Cross.GetTypeName2()=="CrossBreak" && Cross.GetDefinition() is ICrossBreakFeatureData,"Create typed cross break");
        Cross.Name="CrossBreakFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }
    Dictionary<string,object> SheetCrossBreakMeasure(IModelDoc2 Document,string Label)
    {
        var Reading=SheetBaseMeasure(Document,Label); var Tree=Features(Document);
        var Owner=Tree.Single(Feature=>Feature.Name=="CrossBreakFeature"); var Seed=Tree.Single(Feature=>Feature.Name=="RecipeFeature");
        var Data=Owner.GetDefinition() as ICrossBreakFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access cross-break source");
        try {
            var Face=Data.Face as IFace2; Check(Face!=null,"Cross-break source face missing");
            var Children=new List<IFeature>(); Collect(Owner,Children,new HashSet<string>());
            var Sketches=Children.Where(Feature=>Feature.GetTypeName2()=="ProfileFeature").Select(Feature=>NativeCast<ISketch>(Feature.GetSpecificFeature2())).ToArray();
            Reading["cross_break"]=Row("angle_rad",Data.BreakAngle,"radius_m",Data.BreakRadius,"reverse",Data.ReverseDirection,
                "face",Row("normal",Face.Normal,"area_mm2",Face.GetArea()*1e6,"plane_params_m",NativeCast<ISurface>(Face.GetSurface()).PlaneParams,
                    "owner_equality",app.IsSame(Face.GetFeature(),Seed)),
                "sketches",Sketches.Select(Sketch=>Array(Sketch.GetSketchSegments()).Select(RelationEntity).ToArray()).ToArray());
        } finally { Data.ReleaseSelectionAccess(); }
        return Reading;
    }
}
