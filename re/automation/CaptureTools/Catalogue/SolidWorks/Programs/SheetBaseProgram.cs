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
using SolidWorks.Interop.swconst;

public sealed partial class SolidWorksCapture
{
    static bool IsSheetBaseProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="sheet_base";
    }
    static void CheckSheetBaseProgram(Dictionary<string,object> Program,double Thickness,bool Complete)
    {
        var Keys=new[]{"bindings","operation","profile","recipe_sha256","schema","seed"}; if(Complete) Keys=Keys.Concat(new[]{"edits","variants"}).ToArray();
        Check(Program.Keys.OrderBy(Key=>Key).SequenceEqual(Keys.OrderBy(Key=>Key)),"Invalid sheet program fields");
        var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]); var Bindings=MapValue(Program["bindings"]); var Binding=MapValue(Bindings["thickness_mm"]);
        Check(Thickness>=1 && Thickness<=2 && Program["schema"] is int && (int)Program["schema"]==1 && Program["seed"]==null
            && TextValue(Program,"recipe_sha256")=="0049551d57efc49770364e1cdd4a46aac6cd2975b65788507a474b43f62a9bb2"
            && Profile.Count==3 && TextValue(Profile,"kind")=="sheet_rectangle" && NumberValue(Profile,"width_mm")==40 && NumberValue(Profile,"height_mm")==20
            && Op.Count==6 && TextValue(Op,"kind")=="sheet_base" && NumberValue(Op,"thickness_mm")==Thickness && NumberValue(Op,"radius_mm")==1
            && NumberValue(Op,"k_factor")==.5 && TextValue(Op,"effect")=="none" && TextValue(Op,"feature_name")=="RecipeFeature"
            && Bindings.Count==1 && Binding.Count==2 && TextValue(Binding,"owner")=="RecipeFeature" && TextValue(Binding,"field")=="sheet.thickness","Invalid sheet base contract");
        if(!Complete) return;
        var Edits=Array(Program["edits"]); Check(Edits.Length==1 && Array(Program["variants"]).Length==0,"Invalid sheet edit roster");
        var Edit=MapValue(Edits[0]); double Other=NumberValue(Edit,"value"); var Params=MapValue(Edit["parameters"]);
        Check(Edit.Count==4 && TextValue(Edit,"parameter")=="thickness_mm" && Params.Count==1 && NumberValue(Params,"thickness_mm")==Other && Other>=1 && Other<=2 && Other!=Thickness,"Invalid sheet edit");
        CheckSheetBaseProgram(MapValue(Edit["program"]),Other,false);
    }
    static void CheckSheetBaseCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Params=MapValue(Case["parameters"]);
        Check(TextValue(Case,"recipe")=="sm-base-flange" && Params.Count==1 && Options.Count==4 && TextValue(Options,"basis")=="XY"
            && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline","Invalid sheet base scope");
        CheckSheetBaseProgram(MapValue(Options["program"]),NumberValue(Params,"thickness_mm"),true);
    }
    void SheetBaseBuild(IModelDoc2 Document,Dictionary<string,object> Program,double Radius=.001,double KFactor=.5)
    {
        var Profile=Row("kind","rectangle","support","plane","origin_mm",new[]{0.0,0.0,0.0},"width_mm",40,"height_mm",20);
        var Sketch=ProgramProfile(Document,Profile,"XY","RecipeProfile",false);
        bool ReverseThickness=IsFrameFlip(NativeCast<ISketch>(Sketch.GetSpecificFeature2()),"XY");
        double Thickness=NumberValue(MapValue(Program["operation"]),"thickness_mm");
        const double Tolerance=1e-6;
        int Blind=(int)swEndConditions_e.swEndCondBlind;
        var Allowance=Document.FeatureManager.CreateCustomBendAllowance(); Check(Allowance!=null,"Create sheet bend allowance");
        Allowance.Type=(int)swBendAllowanceTypes_e.swBendAllowanceKFactor; Allowance.KFactor=KFactor;
        Document.ClearSelection2(true); Check(Sketch.Select2(false,0),"Select exact base flange profile");
        var Feature=Document.FeatureManager.InsertSheetMetalBaseFlange2(
            Thickness*.001,ThickenDir:ReverseThickness,Radius:Radius,ExtrudeDist1:0,ExtrudeDist2:0,
            FlipExtruDir:false,EndCondition1:Blind,EndCondition2:Blind,DirToUse:Blind,PCBA:Allowance,
            UseDefaultRelief:true,ReliefType:(int)swSheetMetalReliefTypes_e.swSheetMetalReliefRectangular,
            ReliefWidth:0,ReliefDepth:0,ReliefRatio:0,UseReliefRatio:false,Merge:false,UseFeatScope:false,UseAutoSelect:false);
        Check(Feature!=null && Feature.GetTypeName2()=="SMBaseFlange","Create typed sheet base flange");
        Feature.Name="RecipeFeature"; Document.ClearSelection2(true); Rebuild(Document);

        var Data=Feature.GetDefinition() as IBaseFlangeFeatureData;
        Check(Data!=null,"Read typed sheet base flange definition");
        var Bounds=SheetBaseBounds(Document);
        bool InitialThickness=Data.ReverseThickness, InitialDirection=Data.ReverseDirection;
        // Both insertion polarities failed earlier captures. Retain the native definition correction used by the positive-side controls.
        foreach(var Flags in new[]{
            new { Thickness=!InitialThickness, Direction=InitialDirection },
            new { Thickness=!InitialThickness, Direction=!InitialDirection },
            new { Thickness=InitialThickness, Direction=!InitialDirection }
        }) {
            if(!(Bounds[2]<-Tolerance)) break;
            EditDefinition<IBaseFlangeFeatureData>(Document,Feature,"Set sheet base flange side",
                (DataToEdit,Doc,Component)=>DataToEdit.AccessSelections(Doc,Component),DataToEdit=>DataToEdit.ReleaseSelectionAccess(),
                DataToEdit=>{ DataToEdit.ReverseThickness=Flags.Thickness; DataToEdit.ReverseDirection=Flags.Direction; },
                Saved=>new object[]{Saved.ReverseThickness,Saved.ReverseDirection},new object[]{Flags.Thickness,Flags.Direction});
            Bounds=SheetBaseBounds(Document);
        }
        Check(Math.Abs(Bounds[2])<=Tolerance,"Sheet base must thicken along +Z from XY: measured floor "+Bounds[2]+" mm, expected 0 mm");
        // Direction edits can restore the sheet's default thickness.
        if(Math.Abs(Bounds[5]-Bounds[2]-Thickness)>Tolerance) {
            SetSheetThickness(Document,Thickness);
            Bounds=SheetBaseBounds(Document);
        }
        double MeasuredThickness=Bounds[5]-Bounds[2];
        Check(Math.Abs(Bounds[2])<=Tolerance && Math.Abs(MeasuredThickness-Thickness)<=Tolerance,
            "Sheet base +Z readback: measured floor "+Bounds[2]+" mm and thickness "+MeasuredThickness+" mm, expected floor 0 mm and thickness "+Thickness+" mm");
    }
    double[] SheetBaseBounds(IModelDoc2 Document)
    {
        var Bodies=Array(NativeCast<IPartDoc>(Document).GetBodies2((int)swBodyType_e.swSolidBody,false));
        Check(Bodies.Length==1,"Sheet base readback requires one solid body; measured "+Bodies.Length);
        return MirrorBounds((IBody2)Bodies[0]);
    }
    double SheetBodyVolume(IModelDoc2 Document)
    {
        return (Array(NativeCast<IPartDoc>(Document).GetBodies2(0,false)).Cast<IBody2>().Single().GetMassProperties(1.0) as double[])[3]*1e9;
    }
    double SheetBodyThickness(IModelDoc2 Document)
    {
        var Box=SheetBaseBounds(Document); return Box[5]-Box[2];
    }
    void SetSheetThickness(IModelDoc2 Document,double Thickness)
    {
        var Tree=Features(Document);
        var Flange=Tree.Single(Item=>Item.Name=="RecipeFeature");
        var Sheet=Tree.Single(Item=>Item.GetTypeName2()=="SheetMetal");
        double Requested=Thickness*.001;
        EditSheetThickness(Document,Sheet,Flange,()=>SheetBodyThickness(Document)*.001,Requested);
        VerifyDefinitionValues("Sheet, flange and body thickness",
            new object[]{Requested,Requested,Requested},new object[]{
                NativeCast<ISheetMetalFeatureData>(Sheet.GetDefinition()).Thickness,
                NativeCast<IBaseFlangeFeatureData>(Flange.GetDefinition()).Thickness,SheetBodyThickness(Document)*.001});
    }
    static void EditSheetThickness(IModelDoc2 Document,IFeature Sheet,IFeature Owner,Func<double> Read,double Requested)
    {
        EditDefinitionDimension(Document,new[]{Sheet,Owner},"Set sheet thickness",
            Read,Requested,
            "Thickness",()=>{
                if(Owner.GetDefinition() is IBaseFlangeFeatureData) {
                    EditDefinition<IBaseFlangeFeatureData>(Document,Owner,"Set base flange thickness",
                        (Data,Doc,Component)=>Data.AccessSelections(Doc,Component),Data=>Data.ReleaseSelectionAccess(),
                        Data=>{
                            if(!Data.UseGaugeTable)
                                Check(!Data.UseMaterialSheetMetalParameters,"Base flange thickness is controlled by material parameters");
                            Data.OverrideDefaultSheetMetalParameters=true;
                            if(Data.UseGaugeTable) Data.OverrideThickness=true;
                            Data.Thickness=Requested;
                        },
                        Data=>new object[]{Data.Thickness},new object[]{Requested});
                    return;
                }
                EditDefinition<ISheetMetalFeatureData>(Document,Sheet,"Set sheet parameter thickness",
                (Data,Doc,Component)=>Data.AccessSelections(Doc,Component),Data=>Data.ReleaseSelectionAccess(),
                Data=>Data.Thickness=Requested,
                Data=>new object[]{Data.Thickness},new object[]{Requested});
            });
        VerifyDefinitionValues("Sheet and feature thickness",
            new object[]{Requested,Requested},new object[]{
                NativeCast<ISheetMetalFeatureData>(Sheet.GetDefinition()).Thickness,
                Read()});
    }
    void SheetBaseEdit(IModelDoc2 Document,string Parameter,double Value)
    {
        Check(Parameter=="thickness_mm" && Value>=1 && Value<=2,"Sheet thickness outside supported domain");
        SetSheetThickness(Document,Value);
    }
    Dictionary<string,object> SheetBaseMeasure(IModelDoc2 Document,string Label)
    {
        var Reading=Measure(Document,Label,false); var Part=NativeCast<IPartDoc>(Document);
        var Bodies=Array(Part.GetBodies2(0,false)).Cast<IBody2>().ToArray(); Check(Bodies.Length==1 && Array(Part.GetBodies2(1,false)).Length==0,"Sheet base must be one solid");
        Reading["result_body"]=MirrorBodyWitness(Bodies[0],MirrorMass(Bodies[0])); Reading["surface_body_count"]=0;
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Owner=Tree.Single(Feature=>Feature.Name=="RecipeFeature");
        var Profile=Tree.Single(Feature=>Feature.Name=="RecipeProfile"); var Sketch=NativeCast<ISketch>(Profile.GetSpecificFeature2());
        Reading["profile"]=Row("fully_defined",Sketch.GetConstrainedStatus()==3,"entities",Array(Sketch.GetSketchSegments()).Select(RelationEntity).ToArray());
        var Sheet=Tree.Where(Feature=>Feature.GetTypeName2()=="SheetMetal").ToArray();
        Check(Sheet.Length==1,"Sheet parameter owner must be unique");
        var Base=Owner.GetDefinition() as IBaseFlangeFeatureData; var Params=Sheet[0].GetDefinition() as ISheetMetalFeatureData;
        Check(Base!=null && Params!=null,"Read typed base and sheet parameters");
        var Allowance=Params.GetCustomBendAllowance(); Check(Allowance!=null,"Read sheet bend allowance");
        var Faces=Array(Bodies[0].GetFaces()).Cast<IFace2>().ToArray();
        Reading["sheet"]=Row("parameter_owner",Sheet[0].Name,"base_thickness_m",Base.Thickness,"sheet_thickness_m",Params.Thickness,"bend_radius_m",Params.BendRadius,
            "allowance_type",Allowance.Type,"k_factor",Allowance.KFactor,"auto_relief",Params.UseAutoRelief,"relief_type",Params.AutoReliefType,"is_sheet_metal",Bodies[0].IsSheetMetal(),
            "cylindrical_face_count",Faces.Count(Face=>NativeCast<ISurface>(Face.GetSurface()).IsCylinder()));
        return Reading;
    }
}
