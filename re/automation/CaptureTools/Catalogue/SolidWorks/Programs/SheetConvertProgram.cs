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
    static bool IsSheetConvertProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="sheet_convert";
    }
    static void CheckSheetConvertCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        Check(TextValue(Case,"recipe")=="sm-convert" && MapValue(Case["parameters"]).Count==0 && Options.Count==4
            && TextValue(Options,"basis")=="XY" && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline"
            && Program.Keys.OrderBy(Key=>Key).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"})
            && Program["schema"] is int && (int)Program["schema"]==1 && Program["seed"]==null
            && TextValue(Program,"recipe_sha256")=="6dfe2b39da9e43ce1a7056812e12919a2c2a0497febf9c4300e7fcf5750f90b9"
            && Profile.Count==4 && TextValue(Profile,"kind")=="plate_rectangle" && NumberValue(Profile,"width_mm")==40 && NumberValue(Profile,"height_mm")==20 && NumberValue(Profile,"depth_mm")==1
            && Op.Count==3 && TextValue(Op,"kind")=="sheet_convert" && TextValue(Op,"effect")=="none" && TextValue(Op,"feature_name")=="RecipeFeature"
            && MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0,"Invalid sheet conversion contract");
    }
    static Type SheetConvertInterface()
    {
        var Contract=typeof(IModelDoc2).Assembly.GetType("SolidWorks.Interop.sldworks.IConvertSolidFeatureData",false);
        Check(Contract!=null,"Sheet conversion definition is unavailable in this interop version");
        return Contract;
    }
    static object SheetConvertCall(Type Contract,object Data,string Name,params object[] Arguments)
    {
        var Method=Contract.GetMethod(Name); Check(Method!=null,"Sheet conversion method is unavailable: "+Name);
        return Method.Invoke(Data,Arguments);
    }
    static object SheetConvertProperty(Type Contract,object Data,string Name)
    {
        var Property=Contract.GetProperty(Name); Check(Property!=null,"Sheet conversion property is unavailable: "+Name);
        return Property.GetValue(Data,null);
    }
    void SheetConvertBuild(IModelDoc2 Document)
    {
        var Contract=SheetConvertInterface();
        var Profile=Row("kind","rectangle","support","plane","origin_mm",new[]{0.0,0.0,0.0},"width_mm",40,"height_mm",20);
        var Sketch=ProgramProfile(Document,Profile,"XY","SeedProfile",false);
        bool Flip=IsFrameFlip(NativeCast<ISketch>(Sketch.GetSpecificFeature2()),"XY");
        Extrusion(Document,Sketch,"SeedFeature",Flip,.001,false,false); Rebuild(Document);
        var Before=new HashSet<string>(Features(Document).Select(Feature=>Feature.Name));
        var Face=ReferenceFace(Document,new[]{0.0,0,-1}); Document.ClearSelection2(true);
        Check(NativeCast<IEntity>(Face).Select4(false,null),"Select exact bottom fixed face");
        Check(Document.FeatureManager.InsertConvertToSheetMetal2(.001,false,false,.001,.001,1,.5,1,.5,false),"Convert plate to sheet metal");
        var Created=Features(Document).Where(Feature=>!Before.Contains(Feature.Name) && Feature.GetTypeName2()=="SolidToSheetMetal").ToArray();
        Check(Created.Length==1 && Contract.IsInstanceOfType(Created[0].GetDefinition()),"Find typed sheet conversion");
        Created[0].Name="RecipeFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }
    Dictionary<string,object> SheetConvertMeasure(IModelDoc2 Document,string Label)
    {
        var Reading=Measure(Document,Label,false); var Part=NativeCast<IPartDoc>(Document);
        var Bodies=Array(Part.GetBodies2(0,false)).Cast<IBody2>().ToArray(); Check(Bodies.Length==1 && Array(Part.GetBodies2(1,false)).Length==0,"Sheet conversion must yield one solid");
        Reading["result_body"]=MirrorBodyWitness(Bodies[0],MirrorMass(Bodies[0])); Reading["surface_body_count"]=0;
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Profile=Tree.Single(Feature=>Feature.Name=="SeedProfile"); var Sketch=NativeCast<ISketch>(Profile.GetSpecificFeature2());
        Reading["profile"]=Row("fully_defined",Sketch.GetConstrainedStatus()==3,"entities",Array(Sketch.GetSketchSegments()).Select(RelationEntity).ToArray());
        var Sheets=Tree.Where(Feature=>Feature.GetTypeName2()=="SheetMetal").ToArray(); Check(Sheets.Length==1,"Sheet parameter owner must be unique");
        var Sheet=Sheets[0].GetDefinition() as ISheetMetalFeatureData; Check(Sheet!=null,"Read sheet parameter owner");
        var Allowance=Sheet.GetCustomBendAllowance(); Check(Allowance!=null,"Read sheet bend allowance");
        Reading["sheet"]=Row("sheet_thickness_m",Sheet.Thickness,"bend_radius_m",Sheet.BendRadius,"allowance_type",Allowance.Type,"k_factor",Allowance.KFactor,
            "is_sheet_metal",Bodies[0].IsSheetMetal(),"cylindrical_face_count",Array(Bodies[0].GetFaces()).Cast<IFace2>().Count(Face=>NativeCast<ISurface>(Face.GetSurface()).IsCylinder()));
        var Owner=Tree.Single(Feature=>Feature.Name=="RecipeFeature"); var Seed=Tree.Single(Feature=>Feature.Name=="SeedFeature");
        var SeedData=Seed.GetDefinition() as IExtrudeFeatureData2; Check(SeedData!=null,"Read source extrusion definition");
        Reading["seed_depth_m"]=SeedData.GetDepth(true);
        var Contract=SheetConvertInterface(); var Data=Owner.GetDefinition();
        Check(Data!=null && Contract.IsInstanceOfType(Data) && (bool)SheetConvertCall(Contract,Data,"AccessSelections",Document,null),"Access sheet conversion references");
        try {
            var Face=SheetConvertCall(Contract,Data,"GetFixedFace") as IFace2; Check(Face!=null,"Sheet conversion fixed face missing");
            Reading["conversion"]=Row("thickness_m",SheetConvertProperty(Contract,Data,"SheetThickness"),"keep_body",SheetConvertProperty(Contract,Data,"KeepBody"),"bend_edge_count",SheetConvertCall(Contract,Data,"GetBendEdgesCount"),
                "rip_sketch_count",Array(SheetConvertProperty(Contract,Data,"RipSketches")).Length,"fixed_face",Row("normal",Face.Normal,"area_mm2",Face.GetArea()*1e6,
                "plane_params_m",NativeCast<ISurface>(Face.GetSurface()).PlaneParams,"owner_equality",app.IsSame(Face.GetFeature(),Seed)));
        } finally { SheetConvertCall(Contract,Data,"ReleaseSelectionAccess"); }
        return Reading;
    }
}
