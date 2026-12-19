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
    static bool IsMassReferenceProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="center_of_mass_reference";
    }
    static void CheckMassReferenceProgram(Dictionary<string,object> Program,double Width,bool Complete)
    {
        var Keys=new[]{"bindings","operation","profile","recipe_sha256","schema","seed"}; if(Complete) Keys=Keys.Concat(new[]{"edits","variants"}).ToArray();
        Check(Program.Keys.OrderBy(Key=>Key).SequenceEqual(Keys.OrderBy(Key=>Key)),"Invalid mass reference program fields");
        var Seed=MapValue(Program["seed"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        var Bindings=MapValue(Program["bindings"]); var Binding=MapValue(Bindings["seed_width_mm"]);
        Check(Width>=40 && Width<=60 && Program["schema"] is int && (int)Program["schema"]==1
            && TextValue(Program,"recipe_sha256")=="97589acc23cb0027c081b9d6741f59c2f72d0afcf8abe2c5e8b3d73c24bbdbe7"
            && Seed.Count==2 && TextValue(Seed,"kind")=="block" && TextValue(Seed,"source_sha256")=="f08a4a1dea51c0b61ca84e11ff28d1d058eac440fcfaa4d9b27fb9dc25b546dd"
            && Profile.Count==2 && TextValue(Profile,"kind")=="face_seed" && TextValue(Profile,"recipe")=="ref-com"
            && Op.Count==4 && TextValue(Op,"kind")=="center_of_mass_reference" && NumberValue(Op,"width_mm")==Width
            && TextValue(Op,"effect")=="keeps" && TextValue(Op,"feature_name")=="MassReference"
            && Bindings.Count==1 && Binding.Count==2 && TextValue(Binding,"owner")=="SeedProfile" && TextValue(Binding,"field")=="profile.width_mm","Invalid mass reference contract");
        if(!Complete) return;
        var Edits=Array(Program["edits"]); Check(Edits.Length==1 && Array(Program["variants"]).Length==0,"Invalid mass reference edit roster");
        var Edit=MapValue(Edits[0]); double Other=NumberValue(Edit,"value"); var Params=MapValue(Edit["parameters"]);
        Check(Edit.Count==4 && TextValue(Edit,"parameter")=="seed_width_mm" && Params.Count==1 && NumberValue(Params,"seed_width_mm")==Other && Other>=40 && Other<=60 && Other!=Width,"Invalid mass reference width edit");
        CheckMassReferenceProgram(MapValue(Edit["program"]),Other,false);
    }
    static void CheckMassReferenceCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Params=MapValue(Case["parameters"]);
        Check(TextValue(Case,"recipe")=="ref-com" && Params.Count==1 && Options.Count==4 && TextValue(Options,"basis")=="XY"
            && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline","Invalid mass reference scope");
        CheckMassReferenceProgram(MapValue(Options["program"]),NumberValue(Params,"seed_width_mm"),true);
    }
    void MassReferenceBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        double Width=NumberValue(MapValue(Program["operation"]),"width_mm");
        ProgramSeed(Document,Row("kind","block","width_mm",Width,"depth_mm",20,"height_mm",10),"XY");
        Document.ClearSelection2(true); var Center=Document.FeatureManager.InsertCenterOfMass();
        Check(Center!=null && Center.GetTypeName2()=="CenterOfMass","Create center of mass feature"); Center.Name="MassCenter";
        var Point=Document.FeatureManager.InsertCenterOfMassReferencePoint();
        Check(Point!=null,"Create center of mass reference point");
        Check(Point.GetTypeName2()=="RefPoint" || Point.GetTypeName2()=="CenterOfMassRefPoint" || Point.GetSpecificFeature2() is IRefPoint,"Type center of mass reference point "+Point.GetTypeName2());
        Point.Name="MassReference"; Document.ClearSelection2(true); Rebuild(Document);
    }
    void MassReferenceEdit(IModelDoc2 Document,string Parameter,double Width)
    {
        Check(Parameter=="seed_width_mm" && Width>=40 && Width<=60,"Mass reference seed width outside supported domain");
        var Profile=Features(Document).Single(Item=>Item.Name=="SeedProfile"); var Driver=Dimensions(Profile).Single(Item=>Item.Name=="width_mm");
        Check(Driver.DrivenState==2 && Driver.SetSystemValue3(Width*.001,1,null)==0,"Edit block seed width"); Rebuild(Document);
    }
    Dictionary<string,object> MassReferenceMeasure(IModelDoc2 Document,string Label)
    {
        var Reading=Measure(Document,Label,false); var Part=NativeCast<IPartDoc>(Document);
        var Solids=Array(Part.GetBodies2(0,false)).Cast<IBody2>().ToArray(); Check(Solids.Length==1 && Array(Part.GetBodies2(1,false)).Length==0,"Mass reference requires one solid seed");
        Reading["result_body"]=MirrorBodyWitness(Solids[0],MirrorMass(Solids[0])); Reading["surface_body_count"]=0;
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Owner=Tree.Single(Feature=>Feature.Name=="MassReference"); object Specific=Owner.GetSpecificFeature2(); var Point=Specific as IRefPoint; string Source="specific";
        // a CenterOfMassRefPoint feature does not expose IRefPoint through GetSpecificFeature2, so the selected point entity is read instead
        int SelectedType=-1;
        var Attempts=new List<string>();
        if(Point==null) { var Manager=NativeCast<ISelectionMgr>(Document.SelectionManager);
            foreach(var Kind in new[]{"POINTREF","CENTEROFMASSREFPOINT","COMPOINT","CENTEROFMASS"}) {
                Document.ClearSelection2(true);
                if(!Document.Extension.SelectByID2(Owner.Name,Kind,0,0,0,false,0,null,0)) { Attempts.Add(Kind+" none"); continue; }
                SelectedType=Manager.GetSelectedObjectType3(1,-1); var Picked=Manager.GetSelectedObject6(1,-1); Attempts.Add(Kind+" "+SelectedType);
                Point=Picked as IRefPoint; if(Point!=null) { Source=Kind.ToLowerInvariant()+"_selection"; break; }
            }
            Document.ClearSelection2(true); }
        double[] Coordinates=null;
        if(Point!=null) { var Reference=Point.GetRefPoint(); Check(Reference!=null,"Mass reference point coordinates missing"); Coordinates=(double[])Reference.ArrayData; }
        else if(Specific is ICenterOfMass) { Coordinates=(double[])((ICenterOfMass)Specific).GetCoordinates(); Source="center_of_mass"; }
        // SOLIDWORKS exposes no point accessor for a center of mass reference point, so its defining value, the healthy part mass center, is recorded with that source
        if(Coordinates==null && Owner.GetTypeName2()=="CenterOfMassRefPoint") {
            bool Warning; int Error=Owner.GetErrorCode2(out Warning); Check(Error==0 && !Warning,"Center of mass reference point is unhealthy "+Error);
            var Mass=Document.Extension.CreateMassProperty() as IMassProperty; Check(Mass!=null,"Create part mass property");
            Coordinates=(double[])Mass.CenterOfMass; Source="defining_mass_center";
        }
        Check(Coordinates!=null,"Read typed mass reference point: specific "+(Specific==null?"null":"untyped")+" type "+Owner.GetTypeName2()+" tried "+string.Join("; ",Attempts));
        var Profile=Tree.Single(Feature=>Feature.Name=="SeedProfile"); var Driver=Dimensions(Profile).Single(Item=>Item.Name=="width_mm");
        Reading["mass_reference"]=Row("point_mm",Scale(Coordinates,1000),"point_source",Source,"width_mm",Driver.SystemValue*1000,"width_driven_state",Driver.DrivenState);
        return Reading;
    }
}
