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
    void BodyOpsBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        string Method=TextValue(MapValue(Program["operation"]),"method");
        IFeature Feature;
        if(Method=="delete") {
            var Bodies=TwoBlockSeed(Document);
            Document.ClearSelection2(true);
            Check(Bodies[1].Select2(false,null),"Select exact BodyB for deletion");
            Feature=Document.FeatureManager.InsertDeleteBody2(false) as IFeature;
            Check(Feature!=null && Feature.GetTypeName2()=="DeleteBody" && Feature.GetDefinition() is IDeleteBodyFeatureData,"Create typed delete-body feature");
        } else {
            var Seed=Row("kind","block","width_mm",40,"depth_mm",20,"height_mm",10);
            ProgramSeed(Document,Seed,"XY");
            var Bodies=Array(((IPartDoc)Document).GetBodies2(0,false)).Cast<IBody2>().ToArray();
            Check(Bodies.Length==1,"Copy requires the unique original block");
            var Bounds=MirrorBounds(Bodies[0]); var Mass=MirrorMass(Bodies[0]);
            Check(Bounds.Zip(new[]{0.0,0.0,0.0,40.0,20.0,10.0},(A,B)=>Math.Abs(A-B)).All(V=>V<1e-6)
                && Math.Abs(Mass[3]*1e9-8000)<1e-6,"Copy source geometry differs");
            Bodies[0].Name="SeedBody";
            var SeedProfile=Features(Document).Single(Found=>Found.Name=="SeedProfile");
            var SeedFeature=Features(Document).Single(Found=>Found.Name=="SeedFeature");
            Dimensions(SeedProfile).Single(Dimension=>Dimension.Name=="width_mm").Name="seed_width_mm";
            Dimensions(SeedProfile).Single(Dimension=>Dimension.Name=="height_mm").Name="seed_depth_mm";
            Dimensions(SeedFeature).Single(Dimension=>Dimension.Name=="depth_mm").Name="seed_height_mm";
            var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager).CreateSelectData(); Selection.Mark=1;
            Document.ClearSelection2(true); Check(Bodies[0].Select2(false,Selection),"Select exact copy source body");
            Feature=Document.FeatureManager.InsertMoveCopyBody2(0,.030,0,0,0,0,0,0,0,0,true,1) as IFeature;
            Check(Feature!=null && Feature.GetTypeName2()=="MoveCopyBody" && Feature.GetDefinition() is IMoveCopyBodyFeatureData,"Create typed copy-body feature");
        }
        Feature.Name="RecipeFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }

    Dictionary<string,object> BodyOpsMeasure(IModelDoc2 Document,string Label,Dictionary<string,object> Program)
    {
        var Reading=Measure(Document,Label,false);
        string Method=TextValue(MapValue(Program["operation"]),"method");
        var Bodies=Array(((IPartDoc)Document).GetBodies2(0,false)).Cast<IBody2>().ToArray();
        Check(Bodies.Length==(Method=="delete"?1:2) && Array(((IPartDoc)Document).GetBodies2(1,false)).Length==0,"Body operation result roster differs");
        Reading["result_bodies"]=Bodies.Select(Body=>MirrorBodyWitness(Body,MirrorMass(Body))).ToArray();
        Reading["surface_body_count"]=0;
        var Tree=Features(Document);
        Reading["feature_tree"]=Tree.Select(Feature=>{
            bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),
                "error_code",Error,"warning",Warning,"parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray());
        }).ToArray();
        var Owner=Tree.Single(Feature=>Feature.Name=="RecipeFeature");
        if(Method=="delete") {
            var Data=Owner.GetDefinition() as IDeleteBodyFeatureData;
            Check(Data!=null && Data.AccessSelections(NativeCast<ModelDoc2>(Document),null),"Access delete-body source references");
            try {
                var Sources=Array(Data.Bodies).Cast<IBody2>().ToArray();
                Check(Sources.Length==Data.GetBodiesCount(),"Delete-body source count differs");
                Reading["body_operation"]=Row("kind","delete","keep_bodies",Data.KeepBodies,
                    "sources",Sources.Select(Body=>MirrorBodyWitness(Body,MirrorMass(Body))).ToArray());
            } finally { Data.ReleaseSelectionAccess(); }
        } else {
            var Data=Owner.GetDefinition() as IMoveCopyBodyFeatureData;
            Check(Data!=null,"Copy feature data is unavailable");
            Reading["body_operation"]=MoveReading(Document,Data);
        }
        return Reading;
    }
}
