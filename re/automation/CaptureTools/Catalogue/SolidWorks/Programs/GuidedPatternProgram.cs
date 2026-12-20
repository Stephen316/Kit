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
    static bool IsGuidedPatternProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="guided_pattern";
    }
    static void CheckGuidedPatternCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]); var Seed=MapValue(Program["seed"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        string Recipe=TextValue(Case,"recipe"); string Method=Recipe=="pattern-curve"?"curve":Recipe=="pattern-sketch"?"sketch":Recipe=="pattern-table"?"table":"";
        string Pin=Method=="curve"?"91dc60f4e299367b120cd255127091e19f71778d81e1adaad1a258708d84e977":Method=="sketch"?"3f6e6412afd663ef479516015bcc226955106640e69222aa9ccd4fcf700b9d6b":"573f7044283baa53a877f6bdf35db85bba829e4a303380c610a0977b46059f82";
        Check(Method!="" && MapValue(Case["parameters"]).Count==0 && Options.Count==4 && TextValue(Options,"basis")=="XY"
            && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline"
            && Program.Keys.OrderBy(Key=>Key).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"})
            && Program["schema"] is int && (int)Program["schema"]==1 && TextValue(Program,"recipe_sha256")==Pin
            && Seed.Count==2 && TextValue(Seed,"kind")=="block" && TextValue(Seed,"source_sha256")=="f08a4a1dea51c0b61ca84e11ff28d1d058eac440fcfaa4d9b27fb9dc25b546dd"
            && Profile.Count==2 && TextValue(Profile,"kind")=="pattern_seed" && TextValue(Profile,"recipe")==Recipe
            && Op.Count==4 && TextValue(Op,"kind")=="guided_pattern" && TextValue(Op,"method")==Method
            && TextValue(Op,"effect")== (Method=="curve"?"adds":"removes") && TextValue(Op,"feature_name")=="GuidedPatternFeature"
            && MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0,"Invalid guided pattern contract");
    }
    static IFeature GuidedPatternOwner(IEnumerable<IFeature> Tree,string Name,Func<IFeature,bool> Type)
    {
        var Named=Tree.Where(Item=>Item.Name==Name).ToArray(); var Matches=Named.Where(Type).ToArray();
        Check(Matches.Length==1,"Guided pattern owner "+Name+" expected one typed candidate; found "+Matches.Length+" among ["
            +string.Join(",",Named.Select(Item=>Item.Name+":"+Item.GetTypeName2()))+"]");
        return Matches[0];
    }
    void GuidedPatternBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        string Method=TextValue(MapValue(Program["operation"]),"method"); bool Curve=Method=="curve";
        ProgramSeed(Document,Row("kind","block","width_mm",40,"depth_mm",20,"height_mm",10),"XY");
        double X=Method=="sketch"?10:5, Y=Method=="sketch"?10:5;
        var Profile=ProgramProfile(Document,Row("kind","circle","support","seed_top_face","origin_mm",new[]{X,Y,10.0},"diameter_mm",4),"XY","PatternSeedProfile",false);
        bool Flip=IsFrameFlip(NativeCast<ISketch>(Profile.GetSpecificFeature2()),"XY");
        Extrusion(Document,Profile,"PatternSeedFeature",Flip,Curve?.003:.005,!Curve,false); Rebuild(Document);
        var Source=GuidedPatternOwner(Features(Document),"PatternSeedFeature",Feature=>Feature.GetDefinition() is IExtrudeFeatureData2); IFeature Created=null;
        if(Curve) {
            var Edge=ReferenceEdge(Document,new[]{0.0,0.0,.010},new[]{.040,0.0,.010});
            var Start=(double[])NativeCast<IVertex>(Edge.GetStartVertex()).GetPoint();
            Document.ClearSelection2(true); ReferenceSelect(Document,Edge,false,1); Check(Source.Select2(true,4),"Select curve pattern source feature");
            var Data=Document.FeatureManager.CreateDefinition(103) as ICurveDrivenPatternFeatureData; Check(Data!=null,"Create curve pattern definition");
            Data.D1InstanceCount=3; Data.D1IsEqualSpaced=false; Data.D1Spacing=.015; Data.D1ReverseDirection=Start[0]>.020;
            Data.D1CurveMethod=0; Data.D1AlignmentMethod=1; Data.Dir2Specified=false; Data.D2InstanceCount=1;
            Data.GeometryPattern=false; Data.BodyPattern=false; Data.VarySketch=false;
            Created=Document.FeatureManager.CreateFeature(Data) as IFeature;
            Check(Created!=null && Created.GetTypeName2()=="CurvePattern" && Created.GetDefinition() is ICurveDrivenPatternFeatureData,"Create typed curve pattern");
        } else if(Method=="sketch") {
            var Face=ReferenceFace(Document,new[]{0.0,0,1}); var Sketch=BeginSketch(Document,"XY",NativeCast<IEntity>(Face));
            foreach(var XCoord in new[]{.020,.030}) {
                var Point=Transform(new[]{XCoord,.010,.010},Sketch.ModelToSketchTransform); var Native=Document.SketchManager.CreatePoint(Point[0],Point[1],0);
                Check(Native!=null,"Create pattern location point"); SketchRelation(Document,"sgFIXED",Native);
            }
            var Locations=EndSketch(Document,Sketch,"PatternLocations"); Document.ClearSelection2(true);
            Check(Source.Select2(false,4) && Locations.Select2(true,64),"Select sketch pattern source and locations");
            var Data=Document.FeatureManager.CreateDefinition(104) as ISketchPatternFeatureData; Check(Data!=null,"Create sketch pattern definition");
            Data.UseCentroid=true; Data.GeometryPattern=false; Data.BodyPattern=false;
            Created=Document.FeatureManager.CreateFeature(Data) as IFeature;
            Check(Created!=null && Created.GetTypeName2()=="SketchPattern" && Created.GetDefinition() is ISketchPatternFeatureData,"Create typed sketch pattern");
        } else {
            var XEdge=ReferenceEdge(Document,new[]{0.0,0.0,0.0},new[]{.040,0.0,0.0}); var ZEdge=ReferenceEdge(Document,new[]{0.0,0.0,0.0},new[]{0.0,0.0,.010});
            bool XFlip=ReferenceNear((double[])NativeCast<IVertex>(XEdge.GetStartVertex()).GetPoint(),new[]{.040,0.0,0.0});
            bool ZFlip=ReferenceNear((double[])NativeCast<IVertex>(ZEdge.GetStartVertex()).GetPoint(),new[]{0.0,0.0,.010});
            Document.ClearSelection2(true); ReferenceSelect(Document,ReferenceVertex(Document,0,0,0),false,1); ReferenceSelect(Document,XEdge,true,2); ReferenceSelect(Document,ZEdge,true,8);
            var Csys=Document.FeatureManager.InsertCoordinateSystem(XFlip,false,ZFlip); Check(Csys!=null && Csys.GetTypeName2()=="CoordSys","Create pattern coordinate system"); Csys.Name="PatternCoordinateSystem";
            Document.ClearSelection2(true); Check(Source.Select2(false,4) && Csys.Select2(true,16),"Select table pattern source and coordinate system");
            var Data=Document.FeatureManager.CreateDefinition(106) as ITablePatternFeatureData; Check(Data!=null,"Create table pattern definition");
            Data.UseCentroid=true; Data.PointArray=new[]{.015,.005,0.0,.025,.010,0.0}; Data.GeometryPattern=false;
            Created=Document.FeatureManager.CreateFeature(Data) as IFeature;
            Check(Created!=null && Created.GetTypeName2()=="TablePattern" && Created.GetDefinition() is ITablePatternFeatureData,"Create typed table pattern");
        }
        Created.Name="GuidedPatternFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }
    Dictionary<string,object> GuidedPatternMeasure(IModelDoc2 Document,string Label,Dictionary<string,object> Program)
    {
        var Reading=Measure(Document,Label,false); var Part=NativeCast<IPartDoc>(Document);
        var Solids=Array(Part.GetBodies2(0,false)).Cast<IBody2>().ToArray(); Check(Solids.Length==1 && Array(Part.GetBodies2(1,false)).Length==0,"Guided pattern requires one solid");
        var Body=Solids[0]; Reading["result_body"]=MirrorBodyWitness(Body,MirrorMass(Body)); Reading["surface_body_count"]=0;
        Reading["cylinders"]=Array(Body.GetFaces()).Cast<IFace2>().Select(Face=>new { Face, Surface=NativeCast<ISurface>(Face.GetSurface()) }).Where(Item=>Item.Surface.IsCylinder()).Select(Item=> {
            var P=(double[])Item.Surface.CylinderParams; return Row("area_mm2",Item.Face.GetArea()*1e6,"axis_point_mm",P.Take(3).Select(Value=>Value*1000).ToArray(),"axis",P.Skip(3).Take(3).ToArray(),"radius_mm",P[6]*1000);
        }).ToArray();
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        string Method=TextValue(MapValue(Program["operation"]),"method"); var Owner=GuidedPatternOwner(Tree,"GuidedPatternFeature",Feature=>Feature.GetTypeName2()==(Method=="curve"?"CurvePattern":Method=="sketch"?"SketchPattern":"TablePattern")); var Seed=GuidedPatternOwner(Tree,"PatternSeedFeature",Feature=>Feature.GetDefinition() is IExtrudeFeatureData2);
        var SeedProfile=GuidedPatternOwner(Tree,"PatternSeedProfile",Feature=>Feature.GetSpecificFeature2() is ISketch); var SeedSketch=NativeCast<ISketch>(SeedProfile.GetSpecificFeature2());
        var SeedData=Seed.GetDefinition() as IExtrudeFeatureData2; Check(SeedData!=null && SeedData.AccessSelections(Document,null),"Access patterned seed feature");
        try { Reading["pattern_seed"]=Row("type",Seed.GetTypeName2()=="ICE"?Seed.GetTypeName():Seed.GetTypeName2(),"depth_m",SeedData.GetDepth(true),"end_condition",SeedData.GetEndCondition(true),
            "profile_fully_defined",SeedSketch.GetConstrainedStatus()==3,"profile",Array(SeedSketch.GetSketchSegments()).Select(RelationEntity).ToArray()); }
        finally { SeedData.ReleaseSelectionAccess(); }
        if(Method=="curve") {
            var Data=Owner.GetDefinition() as ICurveDrivenPatternFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access curve pattern sources");
            try {
                var Edge=Data.D1Direction as IEdge; Check(Edge!=null,"Curve pattern direction edge missing"); var Sources=Array(Data.PatternFeatureArray).Cast<IFeature>().ToArray();
                var Exact=ReferenceEdge(Document,new[]{0.0,0.0,.010},new[]{.040,0.0,.010});
                Reading["pattern"]=Row("kind","curve","source_equalities",Sources.Select(Item=>app.IsSame(Item,Seed)).ToArray(),"source_count",Data.GetPatternFeatureCount(),
                    "edge_equality",app.IsSame(Edge,Exact),"edge_endpoints_mm",FilletEndpoints(Edge).Select(Point=>Point.Select(Value=>Value*1000).ToArray()).ToArray(),
                    "count",Data.D1InstanceCount,"spacing_m",Data.D1Spacing,"reverse",Data.D1ReverseDirection,"equal_spacing",Data.D1IsEqualSpaced,"curve_method",Data.D1CurveMethod,"alignment",Data.D1AlignmentMethod,
                    "second_direction",Data.Dir2Specified,"body_pattern",Data.BodyPattern,"geometry_pattern",Data.GeometryPattern,"vary_sketch",Data.VarySketch,"skipped_count",Data.GetSkippedItemCount());
            } finally { Data.ReleaseSelectionAccess(); }
        } else if(Method=="sketch") {
            var Locations=GuidedPatternOwner(Tree,"PatternLocations",Feature=>Feature.GetSpecificFeature2() is ISketch); var Sketch=NativeCast<ISketch>(Locations.GetSpecificFeature2());
            var Data=Owner.GetDefinition() as ISketchPatternFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access sketch pattern sources");
            try {
                var Sources=Array(Data.PatternFeatureArray).Cast<IFeature>().ToArray(); int SupportType=0; var Face=Sketch.GetReferenceEntity(ref SupportType) as IFace2;
                Check(Face!=null,"Pattern locations support missing"); var Block=GuidedPatternOwner(Tree,"SeedFeature",Feature=>Feature.GetDefinition() is IExtrudeFeatureData2);
                Reading["pattern"]=Row("kind","sketch","source_equalities",Sources.Select(Item=>app.IsSame(Item,Seed)).ToArray(),"source_count",Data.GetPatternFeatureCount(),
                    "sketch_equalities",new[]{app.IsSame(Data.Sketch,Locations),app.IsSame(Data.Sketch,Sketch)},"centroid",Data.UseCentroid,"geometry_pattern",Data.GeometryPattern,"body_pattern",Data.BodyPattern,
                    "locations_fully_defined",Sketch.GetConstrainedStatus()==3,"points_mm",Array(Sketch.GetSketchPoints2()).Cast<ISketchPoint>().Select(Point=>RelationPosition(Sketch,V(Point))).ToArray(),
                    "support",Row("normal",Face.Normal,"area_mm2",Face.GetArea()*1e6,"plane_params_m",NativeCast<ISurface>(Face.GetSurface()).PlaneParams,"owner_equality",app.IsSame(Face.GetFeature(),Block)));
            } finally { Data.ReleaseSelectionAccess(); }
        } else {
            var Csys=GuidedPatternOwner(Tree,"PatternCoordinateSystem",Feature=>Feature.GetDefinition() is ICoordinateSystemFeatureData); var CsysData=Csys.GetDefinition() as ICoordinateSystemFeatureData;
            Check(CsysData!=null && CsysData.AccessSelections(NativeCast<ModelDoc2>(Document),null),"Access pattern coordinate system"); Dictionary<string,object> Frame;
            try { Frame=ReferenceTransform(CsysData.Transform); } finally { CsysData.ReleaseSelectionAccess(); }
            var Data=Owner.GetDefinition() as ITablePatternFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access table pattern sources");
            try {
                var Sources=Array(Data.PatternFeatureArray).Cast<IFeature>().ToArray();
                Reading["pattern"]=Row("kind","table","source_equalities",Sources.Select(Item=>app.IsSame(Item,Seed)).ToArray(),"source_count",Data.GetPatternFeatureCount(),
                    "coordinate_equality",app.IsSame(Data.CoordinateSystem,Csys),"frame",Frame,"centroid",Data.UseCentroid,"geometry_pattern",Data.GeometryPattern,
                    "point_count",Data.GetPointCount(),"points_m",Data.PointArray,"skipped_count",Data.GetSkippedItemCount());
            } finally { Data.ReleaseSelectionAccess(); }
        }
        return Reading;
    }
}
