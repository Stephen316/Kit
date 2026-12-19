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
    const short ScaleAboutOrigin=1;

    static void CheckScaleProgram(Dictionary<string,object> Program)
    {
        var Seed=MapValue(Program["seed"]);
        var Operation=MapValue(Program["operation"]);
        var Profile=MapValue(Program["profile"]);
        var Selector=MapValue(Operation["selector"]);
        double Factor=NumberValue(Operation,"factor");
        Check(TextValue(Seed,"kind")=="block" && NumberValue(Seed,"width_mm").Equals(40.0)
            && NumberValue(Seed,"depth_mm").Equals(20.0) && NumberValue(Seed,"height_mm").Equals(10.0),"Scale requires the written semantic seed");
        Check(TextValue(Operation,"effect")=="adds" && Factor>=1.25 && Factor<=3
            && Operation["uniform"] is bool && (bool)Operation["uniform"] && TextValue(Operation,"about")=="origin"
            && Operation["thin"]==null && NumberValue(Operation,"angle1_deg").Equals(0.0)
            && NumberValue(Operation,"angle2_deg").Equals(0.0),"Unsupported uniform origin scale geometry");
        Check(TextValue(Profile,"kind")=="rectangle" && TextValue(Profile,"support")=="plane"
            && NumberValue(Profile,"width_mm").Equals(40.0) && NumberValue(Profile,"height_mm").Equals(20.0)
            && Array(Profile["origin_mm"]).Select(Convert.ToDouble).SequenceEqual(new[]{0.0,0.0,0.0}),"Scale seed profile differs");
        Check(TextValue(Selector,"kind")=="single_seed_body" && TextValue(Selector,"seed_owner")=="SeedFeature"
            && TextValue(Selector,"body_name")=="SeedBody" && Selector.Count==3
            && TextValue(MapValue(Operation["end"]),"kind")=="uniform_scale","Unsupported semantic scale body selector");
    }

    static int ScaleBodyIndex(string[] Names)
    {
        Check(Names!=null && Names.Length==1 && Names[0]=="SeedBody","Body scaling requires exactly the unique named seed body");
        return 0;
    }

    void ScaleProgram(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        CheckScaleProgram(Program);
        var Bodies=Array((NativeCast<IPartDoc>(Document)).GetBodies2(0,false)).Cast<IBody2>().ToArray();
        Check(Bodies.Length==1,"Scale seed must have exactly one solid body");
        Bodies[0].Name="SeedBody";
        ScaleBodyIndex(Bodies.Select(Found=>Found.Name).ToArray());
        var SeedProfile=Features(Document).Single(Found=>Found.Name=="SeedProfile");
        var SeedFeature=Features(Document).Single(Found=>Found.Name=="SeedFeature");
        Dimensions(SeedProfile).Single(Dimension=>Dimension.Name=="width_mm").Name="seed_width_mm";
        Dimensions(SeedProfile).Single(Dimension=>Dimension.Name=="height_mm").Name="seed_depth_mm";
        Dimensions(SeedFeature).Single(Dimension=>Dimension.Name=="depth_mm").Name="seed_height_mm";
        double Factor=NumberValue(MapValue(Program["operation"]),"factor");
        Document.ClearSelection2(true);
        var Feature=NativeAs<IFeature>(Document.FeatureManager.InsertScale(ScaleAboutOrigin,true,Factor,Factor,Factor));
        Check(Feature!=null && Feature.GetTypeName2()=="Scale" && Feature.GetDefinition() is IScaleFeatureData,
            "Create the typed uniform origin scale feature");
        Feature.Name=TextValue(MapValue(Program["operation"]),"feature_name");
        object[] Requested={ScaleAboutOrigin,true,Factor,null};
        EditDefinition<IScaleFeatureData>(Document,Feature,"Bind typed origin scale to the unique seed body",
            (Data,Doc,Component)=>Data.AccessSelections(NativeCast<ModelDoc2>(Doc),(Component2)Component),Data=>Data.ReleaseSelectionAccess(),
            Data=>{
                var SourceBodies=Array(NativeCast<IPartDoc>(Document).GetBodies2(0,false)).Cast<IBody2>().ToArray();
                ScaleBodyIndex(SourceBodies.Select(Body=>Body.Name).ToArray());
                Requested[3]=string.Join(",",SourceBodies.Select(Body=>Body.Name));
                Data.Bodies=SourceBodies.Cast<object>().ToArray();
                Data.Type=ScaleAboutOrigin; Data.IsUniform=true; Data.ScaleUniform=Factor;
            },Data=>new object[]{Data.Type,Data.IsUniform,Data.ScaleUniform,
                string.Join(",",Array(Data.Bodies).Cast<IBody2>().Select(Body=>Body.Name))},Requested);
    }

    object ScaleReading(IModelDoc2 Document,IScaleFeatureData Scale)
    {
        Check(Scale.AccessSelections(NativeCast<ModelDoc2>(Document),null),"Access native scale source body references");
        try {
            var Bodies=Array(Scale.Bodies).Cast<IBody2>().ToArray();
            return Row("kind","scale_body","scale_type",Scale.Type,"uniform",Scale.IsUniform,
                "factor",Scale.ScaleUniform,"body_count",Scale.GetBodiesCount(),
                "body_names",Bodies.Select(Body=>Body.Name).ToArray(),"has_coordinate_system",Scale.CoordinateSystem!=null,
                "source_body",ScaleSource(Document,Bodies));
        } finally { Scale.ReleaseSelectionAccess(); }
    }
}
