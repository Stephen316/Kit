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
    static IFace2 FixedChamferFace(IBody2 Body,int Axis,double Coordinate)
    {
        var Faces=Array(Body.GetFaces()).Cast<IFace2>().Where(Face=> {
            var Points=DraftFacePoints(Face);
            return Points!=null && Points.Length>=4 && Points.All(Point=>Math.Abs(Point[Axis]-Coordinate)<1e-9);
        }).ToArray();
        Check(Faces.Length==1,"Fixed chamfer source face must be unique"); return Faces[0];
    }

    void FixedChamferBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        ProgramSeed(Document,Row("kind","block","width_mm",40,"depth_mm",20,"height_mm",10),"XY");
        var Bodies=Array(((IPartDoc)Document).GetBodies2(0,false)).Cast<IBody2>().ToArray();
        Check(Bodies.Length==1,"Fixed chamfer requires one seed body"); Bodies[0].Name="SeedBody";
        var Seed=Features(Document).Single(Found=>Found.Name=="SeedFeature");
        var SeedProfile=Features(Document).Single(Found=>Found.Name=="SeedProfile");
        Dimensions(SeedProfile).Single(Dimension=>Dimension.Name=="width_mm").Name="seed_width_mm";
        Dimensions(SeedProfile).Single(Dimension=>Dimension.Name=="height_mm").Name="seed_depth_mm";
        Dimensions(Seed).Single(Dimension=>Dimension.Name=="depth_mm").Name="seed_height_mm";
        var Bounds=MirrorBounds(Bodies[0]);
        Check(Bounds.Zip(new[]{0.0,0.0,0.0,40.0,20.0,10.0},(A,B)=>Math.Abs(A-B)).All(V=>V<1e-6)
            && Math.Abs(MirrorMass(Bodies[0])[3]*1e9-8000)<1e-6,"Fixed chamfer seed geometry differs");
        string Method=TextValue(MapValue(Program["operation"]),"method");
        Document.ClearSelection2(true);
        var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager).CreateSelectData();
        IFeature Feature;
        if(Method=="distance-distance" || Method=="vertex") {
            Selection.Mark=0;
            if(Method=="vertex") {
                var Vertices=Array(Bodies[0].GetVertices()).Cast<IVertex>().Where(Vertex=>FilletPoint((double[])Vertex.GetPoint(),new[]{.040,.020,.010})).ToArray();
                Check(Vertices.Length==1,"Vertex chamfer source must be unique");
                Check(NativeCast<IEntity>(Vertices[0]).Select4(false,Selection),"Select exact seed vertex");
                Feature=InsertDirectChamfer(Document,swChamferType_e.swChamferVertex,.002,.002,.002);
            } else {
                var Edge=FilletSelection(Array(Bodies[0].GetEdges()).Cast<IEdge>(),Row("width_mm",40,"depth_mm",20,"height_mm",10));
                Check(NativeCast<IEntity>(Edge).Select4(false,Selection),"Select exact seed edge");
                var Op=MapValue(Program["operation"]);
                var Pair=Op.ContainsKey("study_distances_mm")?Array(Op["study_distances_mm"]):new object[]{3.0,2.0};
                Feature=InsertDirectChamfer(Document,swChamferType_e.swChamferDistanceDistance,Convert.ToDouble(Pair[0])*.001,Convert.ToDouble(Pair[1])*.001,0,Op.ContainsKey("study_distances_mm"));
            }
        } else {
            Check(Method=="offset-face" || Method=="face-face","Unsupported fixed chamfer method");
            if(Method=="offset-face") {
                Selection.Mark=1;
                var Edge=FilletSelection(Array(Bodies[0].GetEdges()).Cast<IEdge>(),Row("width_mm",40,"depth_mm",20,"height_mm",10));
                Check(NativeCast<IEntity>(Edge).Select4(false,Selection),"Select exact offset-face edge");
            } else {
                Selection.Mark=2; Check(NativeCast<IEntity>(FixedChamferFace(Bodies[0],2,.010)).Select4(false,Selection),"Select seed top face");
                var Second=NativeCast<ISelectionMgr>(Document.SelectionManager).CreateSelectData(); Second.Mark=4;
                Check(NativeCast<IEntity>(FixedChamferFace(Bodies[0],1,.020)).Select4(true,Second),"Select seed side face");
            }
            var Data=Document.FeatureManager.CreateDefinition(1) as ISimpleFilletFeatureData2;
            Check(Data!=null && Data.Initialize(Method=="offset-face"?0:2),"Initialize native face chamfer");
            Data.ConicTypeForCrossSectionProfile=3; Data.AsymmetricFillet=false; Data.DefaultRadius=Millimetres(MapValue(Program["operation"]),"distance_mm");
            Data.PropagateToTangentFaces=false; Data.OverflowType=0;
            Feature=Document.FeatureManager.CreateFeature(Data) as IFeature;
            Check(Feature!=null && Feature.GetDefinition() is ISimpleFilletFeatureData2,"Create typed face chamfer");
        }
        Feature.Name="RecipeFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }

    void FixedChamferEdit(IModelDoc2 Document,Dictionary<string,object> Program,string Parameter,double Distance)
    {
        string Method=TextValue(MapValue(Program["operation"]),"method");
        Check((Method=="face-face" || Method=="offset-face") && Parameter=="distance_mm" && Distance>=.5 && Distance<=4,"Invalid face chamfer edit");
        var Owner=Features(Document).Single(Feature=>Feature.Name=="RecipeFeature");
        EditDefinition<ISimpleFilletFeatureData2>(Document,Owner,"Modify face chamfer distance",
            (Data,Doc,Component)=>Data.AccessSelections(Doc,Component),Data=>Data.ReleaseSelectionAccess(),
            Data=>Data.DefaultRadius=Distance*.001,Data=>new object[]{Data.DefaultRadius},new object[]{Distance*.001},
            editDriver:()=>EditDefinitionDimension(Document,new[]{Owner},"Modify face chamfer distance",
                ()=>NativeCast<ISimpleFilletFeatureData2>(Owner.GetDefinition()).DefaultRadius,Distance*.001));
    }

    Dictionary<string,object> FixedChamferMeasure(IModelDoc2 Document,string Label,Dictionary<string,object> Program)
    {
        var Reading=Measure(Document,Label,false);
        var Bodies=Array(((IPartDoc)Document).GetBodies2(0,false)).Cast<IBody2>().ToArray();
        Check(Bodies.Length==1 && Array(((IPartDoc)Document).GetBodies2(1,false)).Length==0,"Fixed chamfer must yield one solid");
        Reading["result_body"]=MirrorBodyWitness(Bodies[0],MirrorMass(Bodies[0])); Reading["surface_body_count"]=0;
        var Tree=Features(Document);
        Reading["feature_tree"]=Tree.Select(Feature=>{
            bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),
                "error_code",Error,"warning",Warning,"parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray());
        }).ToArray();
        var Owner=Tree.Single(Feature=>Feature.Name=="RecipeFeature"); string Method=TextValue(MapValue(Program["operation"]),"method");
        if(Method=="distance-distance") {
            var Data=Owner.GetDefinition() as IChamferFeatureData2; Check(Data!=null,"Missing distance chamfer data");
            Reading["chamfer"]=ChamferReading(Document,Data);
        } else if(Method=="vertex") {
            var Data=Owner.GetDefinition() as IChamferFeatureData2;
            Check(Data!=null && Data.AccessSelections(Document,null),"Access vertex chamfer source");
            try {
                var Vertex=Data.Vertex as IVertex; Check(Vertex!=null,"Missing vertex chamfer source");
                Reading["chamfer"]=Row("kind","vertex","type",Data.Type,"vertex_mm",((double[])Vertex.GetPoint()).Select(Value=>Value*1000).ToArray(),
                    "distance1_m",Data.GetVertexChamferDistance(0),"distance2_m",Data.GetVertexChamferDistance(1),"equal_distance",Data.EqualDistance);
            } finally { Data.ReleaseSelectionAccess(); }
        } else {
            var Data=Owner.GetDefinition() as ISimpleFilletFeatureData2;
            Check(Data!=null && Data.AccessSelections(Document,null),"Access face chamfer sources");
            try {
                var Seed=Tree.Single(Feature=>Feature.Name=="SeedFeature");
                var Edges=Method=="offset-face"?Array(Data.Edges).Cast<IEdge>().Select(Edge=>FilletEndpoints(Edge).Select(Point=>Point.Select(Value=>Value*1000).ToArray()).ToArray()).ToArray():new double[0][][];
                var Faces1=Method=="face-face"?Array(Data.GetFaces(1)).Cast<IFace2>().Select(Face=>DraftFaceWitness(Face,Seed)).ToArray():new object[0];
                var Faces2=Method=="face-face"?Array(Data.GetFaces(2)).Cast<IFace2>().Select(Face=>DraftFaceWitness(Face,Seed)).ToArray():new object[0];
                Reading["chamfer"]=Row("kind",Method,"type",Data.Type,"profile_type",Data.ConicTypeForCrossSectionProfile,
                    "distance_m",Data.DefaultRadius,"asymmetric",Data.AsymmetricFillet,"tangent_propagation",Data.PropagateToTangentFaces,
                    "selected_edges_mm",Edges,"face_set1",Faces1,"face_set2",Faces2);
            } finally { Data.ReleaseSelectionAccess(); }
        }
        return Reading;
    }
}
