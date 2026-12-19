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
    static bool IsFaceEditProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="face_edit";
    }
    static void CheckFaceEditProgram(Dictionary<string,object> Program,string Recipe,double Value,bool Complete)
    {
        var Keys=new[]{"bindings","operation","profile","recipe_sha256","schema","seed"};
        if(Complete) Keys=Keys.Concat(new[]{"edits","variants"}).ToArray();
        Check(Program.Keys.OrderBy(Key=>Key).SequenceEqual(Keys.OrderBy(Key=>Key)),"Invalid face edit program fields");
        if(Recipe=="rotate-face") {
            var RS=MapValue(Program["seed"]); var RP=MapValue(Program["profile"]); var RO=MapValue(Program["operation"]);
            Check(Complete && Program["schema"] is int && (int)Program["schema"]==1 && TextValue(Program,"recipe_sha256")=="5c23edd0cea753a64f92f2ba92ce6d536b9ad5c8124fa497ab7dc26b25e03fe8"
                && RS.Count==2 && TextValue(RS,"kind")=="block" && TextValue(RS,"source_sha256")=="f08a4a1dea51c0b61ca84e11ff28d1d058eac440fcfaa4d9b27fb9dc25b546dd"
                && RP.Count==2 && TextValue(RP,"kind")=="face_seed" && TextValue(RP,"recipe")==Recipe
                && RO.Count==4 && TextValue(RO,"kind")=="face_edit" && TextValue(RO,"method")=="rotate" && TextValue(RO,"effect")=="adds" && TextValue(RO,"feature_name")=="RecipeFeature"
                && MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0,"Invalid rotate-face contract");
            return;
        }
        bool Move=Recipe=="move-face"; Check(Move || Recipe=="offset-face","Unsupported face edit");
        string Name=Move?"dx_mm":"distance_mm", Pin=Move?"dce1f4518c399cd0e1d24623288b99fc9a5b3253cebd261c5a3ba8b264a92caf":"89c1e8588057e031ca8309e767b52bd026f4c4fa7a5ccfc929b0dc8361d71394";
        var Seed=MapValue(Program["seed"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]); var Bindings=MapValue(Program["bindings"]);
        Check(Value>=1 && Value<=10 && Program["schema"] is int && (int)Program["schema"]==1 && TextValue(Program,"recipe_sha256")==Pin
            && Seed.Count==2 && TextValue(Seed,"kind")=="block" && TextValue(Seed,"source_sha256")=="f08a4a1dea51c0b61ca84e11ff28d1d058eac440fcfaa4d9b27fb9dc25b546dd"
            && Profile.Count==2 && TextValue(Profile,"kind")=="face_seed" && TextValue(Profile,"recipe")==Recipe
            && Op.Count==5 && TextValue(Op,"kind")=="face_edit" && TextValue(Op,"method")== (Move?"translate":"offset")
            && NumberValue(Op,"value_mm")==Value && TextValue(Op,"effect")=="adds" && TextValue(Op,"feature_name")=="RecipeFeature", "Invalid face edit identity");
        var Binding=MapValue(Bindings[Name]);
        Check(Bindings.Count==1 && Binding.Count==2 && TextValue(Binding,"owner")=="RecipeFeature" && TextValue(Binding,"field")=="face.distance","Invalid face edit binding");
        if(!Complete) return;
        var Edits=Array(Program["edits"]); Check(Edits.Length==1 && Array(Program["variants"]).Length==0,"Invalid face edits");
        var Edit=MapValue(Edits[0]); double Other=NumberValue(Edit,"value"); var Params=MapValue(Edit["parameters"]);
        Check(Edit.Count==4 && TextValue(Edit,"parameter")==Name && Params.Count==1 && NumberValue(Params,Name)==Other && Other>=1 && Other<=10 && Other!=Value,"Invalid face edit challenge");
        CheckFaceEditProgram(MapValue(Edit["program"]),Recipe,Other,false);
    }
    static void CheckFaceEditCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Params=MapValue(Case["parameters"]); string Recipe=TextValue(Case,"recipe"); string Name=Recipe=="move-face"?"dx_mm":"distance_mm";
        bool Rotate=Recipe=="rotate-face";
        Check(Params.Count==(Rotate?0:1) && Options.Count==4 && TextValue(Options,"basis")=="XY" && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline","Invalid face edit scope");
        CheckFaceEditProgram(MapValue(Options["program"]),Recipe,Rotate?0:NumberValue(Params,Name),true);
    }
    void FaceEditBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        ProgramSeed(Document,Row("kind","block","width_mm",40,"depth_mm",20,"height_mm",10),"XY");
        var Op=MapValue(Program["operation"]); string Method=TextValue(Op,"method"); bool Move=Method=="translate", Rotate=Method=="rotate";
        double Value=Rotate?0:NumberValue(Op,"value_mm")*.001;
        var Face=ReferenceFace(Document,Move || Rotate?new[]{1.0,0,0}:new[]{0.0,0,1});
        Document.ClearSelection2(true); var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager).CreateSelectData(); Selection.Mark=1;
        Check(NativeCast<IEntity>(Face).Select4(false,Selection),"Select exact seed face");
        if(Rotate) {
            var Body=Array(NativeCast<IPartDoc>(Document).GetBodies2(0,false)).Cast<IBody2>().Single();
            var Edges=Array(Body.GetEdges()).Cast<IEdge>().Where(Edge=> {
                var Ends=FilletEndpoints(Edge); return Ends!=null && ((FilletPoint(Ends[0],new[]{.040,0.0,0.0}) && FilletPoint(Ends[1],new[]{.040,.020,0.0})) ||
                    (FilletPoint(Ends[1],new[]{.040,0.0,0.0}) && FilletPoint(Ends[0],new[]{.040,.020,0.0})));
            }).ToArray();
            Check(Edges.Length==1,"Select unique bottom rotation edge"); var Axis=NativeCast<ISelectionMgr>(Document.SelectionManager).CreateSelectData(); Axis.Mark=4;
            Check(NativeCast<IEntity>(Edges[0]).Select4(true,Axis),"Select exact face rotation axis");
        }
        var Feature=Document.FeatureManager.InsertMoveFace3(Rotate?2:Move?1:0,false,0,Move || Rotate?0:Value,Move?new[]{Value,0.0,0.0}:null,
            Rotate?new[]{.040,0.0,0.0,0.0,Math.PI/36,0.0}:null,0,0) as IFeature;
        Check(Feature!=null && Feature.GetTypeName2()=="MoveFace" && Feature.GetDefinition() is IMoveFaceFeatureData,"Create typed native face edit");
        Feature.Name="RecipeFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }
    void FaceEditEdit(IModelDoc2 Document,Dictionary<string,object> Program,string Parameter,double Value)
    {
        bool Move=TextValue(MapValue(Program["operation"]),"method")=="translate";
        Check(Parameter==(Move?"dx_mm":"distance_mm") && Value>=1 && Value<=10,"Face edit outside supported domain");
        var Feature=Features(Document).Single(Item=>Item.Name=="RecipeFeature");
        if(!Move) {
            var Driver=Feature.Parameter("D1") as IDimension; Check(Driver!=null,"Face offset driver missing");
            Check(Driver.SetSystemValue3(Value*.001,1,null)==0,"Set face offset driver"); Rebuild(Document);
            var Applied=Feature.GetDefinition() as IMoveFaceFeatureData;
            Check(Applied!=null && Math.Abs(Applied.Distance-Value*.001)<1e-12,"Face offset driver not applied"); return;
        }
        var translation=new[]{Value*.001,0.0,0.0};
        EditDefinition<IMoveFaceFeatureData>(Document,Feature,"Modify native face edit",
            (Data,Doc,Component)=>Data.AccessSelections(NativeCast<ModelDoc2>(Doc),(Component2)Component),Data=>Data.ReleaseSelectionAccess(),
            Data=>{
                Check(Data.MoveType==(Move?1:0) && !Data.ReverseDirection,"Face edit mode differs");
                if(Move) Data.TriadTranslationParameters=translation; else Data.Distance=Value*.001;
            },Data=>new object[]{Move ? Data.TriadTranslationParameters : (object)Data.Distance},new object[]{Move ? translation : (object)(Value*.001)});
    }
    Dictionary<string,object> FaceEditMeasure(IModelDoc2 Document,string Label,Dictionary<string,object> Program)
    {
        var Reading=Measure(Document,Label,false); var Bodies=Array(NativeCast<IPartDoc>(Document).GetBodies2(0,false)).Cast<IBody2>().ToArray();
        Check(Bodies.Length==1 && Array(NativeCast<IPartDoc>(Document).GetBodies2(1,false)).Length==0,"Face edit must yield one solid");
        Reading["result_body"]=MirrorBodyWitness(Bodies[0],MirrorMass(Bodies[0])); Reading["surface_body_count"]=0;
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Owner=Tree.Single(Feature=>Feature.Name=="RecipeFeature"); var Seed=Tree.Single(Feature=>Feature.Name=="SeedFeature");
        var Data=Owner.GetDefinition() as IMoveFaceFeatureData; Check(Data!=null && Data.AccessSelections(NativeCast<ModelDoc2>(Document),null),"Access native face edit source");
        try {
            var Faces=Array(Data.Faces).Cast<IFace2>().ToArray(); Check(Faces.Length==Data.GetFacesCount(),"Face edit source count differs");
            int DirectionType=0; var Axis=Data.MoveType==2?Data.GetDirectionReference(out DirectionType) as IEdge:null;
            Reading["face_edit"]=Row("move_type",Data.MoveType,"reverse",Data.ReverseDirection,"distance_m",Data.Distance,"translation_m",Data.TriadTranslationParameters,
                "rotation",Data.MoveType==2?Data.TriadRotationParameters:null,"axis_endpoints_mm",Axis==null?null:FilletEndpoints(Axis).Select(Point=>Point.Select(Value=>Value*1000).ToArray()).ToArray(),
                "faces",Faces.Select(Face=>Row("normal",Face.Normal,"area_mm2",Face.GetArea()*1e6,"plane_params_m",NativeCast<ISurface>(Face.GetSurface()).PlaneParams,
                    "owner_equality",app.IsSame(Face.GetFeature(),Seed))).ToArray());
        } finally { Data.ReleaseSelectionAccess(); }
        return Reading;
    }
}
