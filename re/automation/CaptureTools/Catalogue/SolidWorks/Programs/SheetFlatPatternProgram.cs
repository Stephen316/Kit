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
    static bool IsSheetFlatPatternProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && new[]{"sheet_flat_pattern","sheet_flat_config"}.Contains(TextValue(MapValue(Value),"kind"));
    }
    static void CheckSheetFlatPatternCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]); var Seed=MapValue(Program["seed"]);
        var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        string Recipe=TextValue(Case,"recipe");
        string Pin=Recipe=="sm-flat-pattern"?"dc236aff13c8e98e6fd816bd87df0d5f1fb1b5d155499b9a5bb7840fd2063a79":
            Recipe=="sm-flatten"?"b4500a94862529f5c279991bb66351ff459bd3340911870b17fe31a3c6093a17":
            Recipe=="sm-bend-lines"?"fa476f1d451dec50790714a74ab850c249166bd164acb6f861cd14e6de1039aa":
            Recipe=="sm-flat-config"?"1872f1c48cf936a5bbffccdc2c1c363d4d542673cf1bd654b28d312626e99abb":null;
        Check(Pin!=null && MapValue(Case["parameters"]).Count==0 && Options.Count==4
            && TextValue(Options,"basis")=="XY" && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline"
            && Program.Keys.OrderBy(Key=>Key).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"})
            && Program["schema"] is int && (int)Program["schema"]==1 && TextValue(Program,"recipe_sha256")==Pin
            && Seed.Count==3 && TextValue(Seed,"kind")=="edge_flange" && TextValue(Seed,"source_sha256")=="ef589b8dc8116088f7d9ee10466555a0e8249669aa22b5e45802d30b3918e893"
            && TextValue(Seed,"sheet_sha256")=="1890d8ea4e4ea79b698fecdd53f99a51e73cbf0ad6b13beb3fcfe50376c72bad"
            && Profile.Count==3 && TextValue(Profile,"kind")=="sheet_rectangle" && NumberValue(Profile,"width_mm")==40 && NumberValue(Profile,"height_mm")==20
            && Op.Count==3 && TextValue(Op,"kind")== (Recipe=="sm-flat-config"?"sheet_flat_config":"sheet_flat_pattern") && TextValue(Op,"effect")=="none" && TextValue(Op,"feature_name")=="FlatPatternFeature"
            && MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0,"Invalid flat pattern contract");
    }
    void SheetFlatPatternBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        SheetEdgeFlangeBuild(Document);
        if(TextValue(Program,"recipe_sha256")=="1872f1c48cf936a5bbffccdc2c1c363d4d542673cf1bd654b28d312626e99abb") {
            var Parent=Document.IGetActiveConfiguration(); Check(Parent!=null && !Parent.IsDerived(),"Find original bent configuration");
            Parent.Name="BentBase"; Check(Parent.Name=="BentBase","Name bent configuration");
            var Derived=Document.ConfigurationManager.AddConfiguration("FlatDerived","","",0,"BentBase","");
            Check(Derived!=null && Derived.IsDerived() && Derived.GetParent()!=null && Derived.GetParent().Name=="BentBase","Create derived flat configuration");
            var Active=Document.IGetActiveConfiguration();
            if(Active==null || Active.Name!=Derived.Name) Check(Document.ShowConfiguration2(Derived.Name),"Activate derived flat configuration");
            Active=Document.IGetActiveConfiguration(); Check(Active!=null && Active.Name==Derived.Name,"Verify derived flat configuration"); Rebuild(Document);
        }
        var Flats=Features(Document).Where(Feature=>Feature.GetTypeName2()=="FlatPattern").ToArray();
        Check(Flats.Length==1,"Find unique native flat pattern"); var Flat=Flats[0]; Flat.Name="FlatPatternFeature";
        EditDefinition<IFlatPatternFeatureData>(Document,Flat,"Set flat pattern fixed face",
            (Data,Doc,Component)=>Data.AccessSelections(Doc,Component),Data=>Data.ReleaseSelectionAccess(),
            Data=>{ Data.FixedFace2=ReferenceFace(Document,new[]{0.0,0,-1}); },
            Data=>new object[]{app.IsSame(Data.FixedFace2,ReferenceFace(Document,new[]{0.0,0,-1}))},new object[]{1});
        Check(Flat.SetSuppression2(1,1,null),"Unsuppress native flat pattern"); Rebuild(Document);
        if(TextValue(Program,"recipe_sha256")=="fa476f1d451dec50790714a74ab850c249166bd164acb6f861cd14e6de1039aa") {
            var Children=new List<IFeature>(); Collect(Flat,Children,new HashSet<string>());
            var Sketches=Children.Where(Item=>Item.GetTypeName2()=="ProfileFeature" && Array(NativeCast<ISketch>(Item.GetSpecificFeature2()).GetSketchSegments()).Cast<ISketchSegment>().Any(Segment=>Segment.IsBendLine())).ToArray();
            Check(Sketches.Length==1,"Find unique native bend-line sketch");
            Document.ClearSelection2(true); Check(Sketches[0].Select2(false,0),"Select bend-line sketch");
            Document.UnblankSketch(); Document.ClearSelection2(true); Rebuild(Document);
            Check(Sketches[0].Visible==2,"Show native bend-line sketch");
        }
    }
    Dictionary<string,object> SheetFlatPatternMeasure(IModelDoc2 Document,string Label)
    {
        var Reading=SheetEdgeFlangeMeasure(Document,Label); var Tree=Features(Document);
        var Flat=Tree.Single(Feature=>Feature.Name=="FlatPatternFeature"); var Seed=Tree.Single(Feature=>Feature.Name=="RecipeFeature");
        var Top=ReferenceFace(Document,new[]{0.0,0,1});
        Reading["flat_outline"]=Row("area_mm2",Top.GetArea()*1e6,"edges",Array(Top.GetEdges()).Cast<IEdge>().Select(Edge=> {
            var Ends=FilletEndpoints(Edge); Check(Ends!=null,"Flat outline must have linear edges");
            return Ends.Select(Point=>Point.Select(Value=>Value*1000).ToArray()).ToArray();
        }).ToArray());
        Check(Flat.GetTypeName2()=="FlatPattern" && !Flat.IsSuppressed(),"Flat pattern is not active");
        var Children=new List<IFeature>(); Collect(Flat,Children,new HashSet<string>());
        var Lines=new List<object>();
        foreach(var Feature in Children.Where(Item=>Item.GetTypeName2()=="ProfileFeature")) {
            var Sketch=NativeCast<ISketch>(Feature.GetSpecificFeature2());
            foreach(var Segment in Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>().Where(Item=>Item.IsBendLine())) {
                var Line=MapValue(RelationEntity(Segment)); Line["sketch_visibility"]=Feature.Visible; Lines.Add(Line);
            }
        }
        var Data=Flat.GetDefinition() as IFlatPatternFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access flat fixed face");
        try {
            var Face=Data.FixedFace2 as IFace2; Check(Face!=null,"Flat pattern fixed face missing");
            Reading["flat_pattern"]=Row("fixed_face",Row("normal",Face.Normal,"area_mm2",Face.GetArea()*1e6,
                "plane_params_m",NativeCast<ISurface>(Face.GetSurface()).PlaneParams,"owner_equality",app.IsSame(Face.GetFeature(),Seed)),
                "bend_lines",Lines.ToArray());
        } finally { Data.ReleaseSelectionAccess(); }
        return Reading;
    }
}
