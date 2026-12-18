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
    const double HoleFaceToleranceMetres=1e-9;

    static void CheckHoleProgram(Dictionary<string,object> Program)
    {
        var Seed=MapValue(Program["seed"]);
        var Profile=MapValue(Program["profile"]);
        var Operation=MapValue(Program["operation"]);
        var End=MapValue(Operation["end"]);
        var Selector=MapValue(Operation["selector"]);
        double Diameter=NumberValue(Operation,"diameter_mm"), Height=NumberValue(Seed,"height_mm");
        Check(TextValue(Seed,"kind")=="block" && NumberValue(Seed,"width_mm").Equals(40.0)
            && NumberValue(Seed,"depth_mm").Equals(20.0) && Height>=6.0 && Height<=50.0,"Hole requires the written semantic seed");
        Check(TextValue(Operation,"effect")=="removes" && TextValue(Operation,"bottom")=="flat"
            && Diameter>=4 && Diameter<=8,"Unsupported bounded simple hole geometry");
        Check(TextValue(Profile,"kind")=="circle" && TextValue(Profile,"support")=="seed_top_face"
            && NumberValue(Profile,"diameter_mm").Equals(Diameter),"Hole profile differs from its driving diameter");
        Check(Array(Profile["origin_mm"]).Select(Convert.ToDouble).SequenceEqual(new[]{10.0,10.0,Height})
            && Array(Operation["center_mm"]).Select(Convert.ToDouble).SequenceEqual(new[]{10.0,10.0,Height}),"Hole position differs from its written top face point");
        Check(new[]{"blind","through_all"}.Contains(TextValue(End,"kind")) && NumberValue(End,"depth1_mm")>=2 && NumberValue(End,"depth1_mm")<=8 && NumberValue(End,"depth1_mm")<Height,"Unsupported simple hole termination");
        Check(TextValue(Selector,"kind")=="seed_top_plane" && TextValue(Selector,"seed_owner")=="SeedFeature"
            && Selector.Count==2,"Unsupported semantic hole selector");
    }

    static int HoleFaceIndex(double[][][] Candidates,Dictionary<string,object> Seed)
    {
        double Width=Millimetres(Seed,"width_mm"),Depth=Millimetres(Seed,"depth_mm"),Height=Millimetres(Seed,"height_mm");
        var Corners=new[]{new[]{0.0,0.0,Height},new[]{Width,0.0,Height},new[]{0.0,Depth,Height},new[]{Width,Depth,Height}};
        var Matches=new List<int>();
        for(int Index=0;Index<Candidates.Length;Index++) {
            var Points=Candidates[Index];
            if(Points==null || Points.Length<4 || Points.Any(Point=>Point==null || Point.Length!=3)) continue;
            Func<double[],double[],bool> Same=(First,Second)=>First.Zip(Second,(A,B)=>Math.Abs(A-B)).All(Delta=>Delta<=HoleFaceToleranceMetres);
            if(Points.All(Point=>Corners.Any(Corner=>Same(Point,Corner))) && Corners.All(Corner=>Points.Any(Point=>Same(Point,Corner)))) Matches.Add(Index);
        }
        Check(Matches.Count==1,"Semantic hole face selector requires exactly one topology match");
        return Matches[0];
    }

    static double[][] HoleFacePoints(IFace2 Face)
    {
        var Normal=Face.Normal as double[];
        if(Normal==null || Normal.Length!=3 || Math.Abs(Normal[0])+Math.Abs(Normal[1])+Math.Abs(Normal[2]-1)>1e-9) return null;
        var Ends=Array(Face.GetEdges()).Cast<IEdge>().Select(FilletEndpoints).ToArray();
        return Ends.Any(Points=>Points==null)?null:Ends.SelectMany(Points=>Points).ToArray();
    }

    void HoleProgram(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        CheckHoleProgram(Program);
        var Bodies=Array((NativeCast<IPartDoc>(Document)).GetBodies2(0,false)).Cast<IBody2>().ToArray();
        Check(Bodies.Length==1,"Hole seed must have exactly one solid body");
        Bodies[0].Name="SeedBody";
        var SeedProfile=Features(Document).Single(Found=>Found.Name=="SeedProfile");
        var SeedFeature=Features(Document).Single(Found=>Found.Name=="SeedFeature");
        Dimensions(SeedProfile).Single(Dimension=>Dimension.Name=="width_mm").Name="seed_width_mm";
        Dimensions(SeedProfile).Single(Dimension=>Dimension.Name=="height_mm").Name="seed_depth_mm";
        Dimensions(SeedFeature).Single(Dimension=>Dimension.Name=="depth_mm").Name="seed_height_mm";
        var Faces=Array(Bodies[0].GetFaces()).Cast<IFace2>().ToArray();
        var Face=Faces[HoleFaceIndex(Faces.Select(HoleFacePoints).ToArray(),MapValue(Program["seed"]))];
        var Selection=(NativeCast<ISelectionMgr>(Document.SelectionManager)).CreateSelectData();
        Selection.Mark=0; Selection.X=.01; Selection.Y=.01; Selection.Z=Millimetres(MapValue(Program["seed"]),"height_mm");
        Document.ClearSelection2(true);
        Check((NativeCast<IEntity>(Face)).Select4(false,Selection),"Select unique semantic top face at the written point");
        var Operation=MapValue(Program["operation"]);
        bool Through=TextValue(MapValue(Operation["end"]),"kind")=="through_all";
        var Feature=Document.FeatureManager.SimpleHole2(Millimetres(Operation,"diameter_mm"),true,false,false,
            Through?1:0,0,Millimetres(MapValue(Operation["end"]),"depth1_mm"),0,false,false,false,false,0,0,false,false,false,false,true,true,false,false,false);
        Check(Feature!=null && Feature.GetTypeName2()=="SketchHole" && Feature.GetDefinition() is ISimpleHoleFeatureData2,"Create typed simple hole");
        Feature.Name=TextValue(Operation,"feature_name");
        Document.ClearSelection2(true);
        SetHoleScope(Document,Feature);
        Rebuild(Document);
        DefineHoleProfile(Document);
    }

    static void SetHoleScope(IModelDoc2 Document,IFeature Feature)
    {
        var Hole=NativeAs<ISimpleHoleFeatureData2>(Feature.GetDefinition());
        Check(Hole!=null && Hole.AccessSelections(Document,null),"Access explicit simple hole body scope");
        bool Access=true;
        try {
            var Bodies=Array((NativeCast<IPartDoc>(Document)).GetBodies2(0,false)).Cast<IBody2>().ToArray();
            Check(Bodies.Length==1 && Bodies[0].Name=="SeedBody","Hole scope requires its one generated seed body");
            Hole.FeatureScope=true;
            Hole.AutoSelect=false;
            Hole.FeatureScopeBodies=Bodies.Cast<object>().ToArray();
            bool Modified=Feature.ModifyDefinition(Hole,Document,null);
            Access=false;
            Check(Modified,"Bind typed simple hole to its generated seed body");
        } finally { if(Access) Hole.ReleaseSelectionAccess(); }
    }

    void DefineHoleProfile(IModelDoc2 Document)
    {
        var Profiles=Features(Document).Where(Found=>Found.GetTypeName2()=="ProfileFeature" && Found.Name!="SeedProfile").ToArray();
        Check(Profiles.Length==1,"Simple hole requires exactly one owned circle profile");
        Check(Profiles[0].Select2(false,0),"Select actual native hole profile");
        Document.EditSketch();
        var Sketch=NativeCast<ISketch>(Document.SketchManager.ActiveSketch);
        Check(Sketch!=null,"Edit actual native hole profile");
        var Segments=Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>().ToArray();
        Check(Segments.Length==1 && Segments[0] is ISketchArc,"Hole profile requires one native circle");
        var Centre=(NativeCast<ISketchArc>(Segments[0])).IGetCenterPoint2();
        OriginDimension(Document,Sketch,Centre,"XY",0,"center_u_mm",.01);
        OriginDimension(Document,Sketch,Centre,"XY",1,"center_v_mm",.01);
        EndSketch(Document,Sketch,"RecipeProfile");
    }

    static object HoleReading(IModelDoc2 Document,ISimpleHoleFeatureData2 Hole)
    {
        Check(Hole.AccessSelections(Document,null),"Access native simple hole references");
        try {
            return Row("kind","simple_hole","type",Hole.Type,"diameter_m",Hole.Diameter,"depth_m",Hole.Depth,
                "reverse_direction",Hole.ReverseDirection,"draft",Hole.DraftWhileExtruding,"draft_angle_rad",Hole.DraftAngle,
                "draft_outward",Hole.DraftOutward,"feature_scope",Hole.FeatureScope,"auto_select",Hole.AutoSelect,
                "scope_body_count",Hole.GetFeatureScopeBodiesCount(),
                "scope_body_names",Array(Hole.FeatureScopeBodies).Cast<IBody2>().Select(Body=>Body.Name).ToArray());
        } finally { Hole.ReleaseSelectionAccess(); }
    }
}
