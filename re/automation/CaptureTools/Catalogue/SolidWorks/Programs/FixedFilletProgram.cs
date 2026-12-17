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
    void FixedFilletBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        ProgramSeed(Document,Row("kind","block","width_mm",40,"depth_mm",20,"height_mm",10),"XY");
        var Bodies=Array(((IPartDoc)Document).GetBodies2(0,false)).Cast<IBody2>().ToArray();
        Check(Bodies.Length==1,"Fixed fillet requires one seed body"); Bodies[0].Name="SeedBody";
        var Seed=Features(Document).Single(Found=>Found.Name=="SeedFeature");
        var Profile=Features(Document).Single(Found=>Found.Name=="SeedProfile");
        Dimensions(Profile).Single(Dimension=>Dimension.Name=="width_mm").Name="seed_width_mm";
        Dimensions(Profile).Single(Dimension=>Dimension.Name=="height_mm").Name="seed_depth_mm";
        Dimensions(Seed).Single(Dimension=>Dimension.Name=="depth_mm").Name="seed_height_mm";
        var Bounds=MirrorBounds(Bodies[0]);
        Check(Bounds.Zip(new[]{0.0,0.0,0.0,40.0,20.0,10.0},(A,B)=>Math.Abs(A-B)).All(V=>V<1e-6)
            && Math.Abs(MirrorMass(Bodies[0])[3]*1e9-8000)<1e-6,"Fixed fillet seed geometry differs");
        string Method=TextValue(MapValue(Program["operation"]),"method");
        Document.ClearSelection2(true);
        if(Method=="asymmetric") {
            var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager).CreateSelectData(); Selection.Mark=1;
            var Edge=FilletSelection(Array(Bodies[0].GetEdges()).Cast<IEdge>(),Row("width_mm",40,"depth_mm",20,"height_mm",10));
            Check(NativeCast<IEntity>(Edge).Select4(false,Selection),"Select exact asymmetric fillet edge");
        } else {
            Check(Method=="face" || Method=="full-round","Unsupported fixed fillet method");
            var First=NativeCast<ISelectionMgr>(Document.SelectionManager).CreateSelectData(); First.Mark=2;
            var Second=NativeCast<ISelectionMgr>(Document.SelectionManager).CreateSelectData(); Second.Mark=4;
            if(Method=="face") {
                Check(NativeCast<IEntity>(FixedChamferFace(Bodies[0],2,.010)).Select4(false,First),"Select exact top face");
                Check(NativeCast<IEntity>(FixedChamferFace(Bodies[0],1,.020)).Select4(true,Second),"Select exact side face");
            } else {
                var Center=NativeCast<ISelectionMgr>(Document.SelectionManager).CreateSelectData(); Center.Mark=512;
                Check(NativeCast<IEntity>(FixedChamferFace(Bodies[0],2,0)).Select4(false,First),"Select first full-round side face");
                Check(NativeCast<IEntity>(FixedChamferFace(Bodies[0],0,.040)).Select4(true,Center),"Select full-round center face");
                Check(NativeCast<IEntity>(FixedChamferFace(Bodies[0],2,.010)).Select4(true,Second),"Select second full-round side face");
            }
        }
        var Data=Document.FeatureManager.CreateDefinition(1) as ISimpleFilletFeatureData2;
        int Type=Method=="asymmetric"?0:Method=="face"?2:3;
        Check(Data!=null && Data.Initialize(Type),"Initialize native fixed fillet");
        Data.ConicTypeForCrossSectionProfile=0; Data.AsymmetricFillet=Method=="asymmetric";
        if(Method!="full-round") Data.DefaultRadius=.002;
        if(Method=="asymmetric") Data.DefaultDistance=.004;
        Data.PropagateToTangentFaces=false; Data.OverflowType=0;
        var Feature=Document.FeatureManager.CreateFeature(Data) as IFeature;
        Check(Feature!=null && Feature.GetTypeName2()=="Fillet" && Feature.GetDefinition() is ISimpleFilletFeatureData2,"Create typed fixed fillet feature");
        Feature.Name="RecipeFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }

    Dictionary<string,object> FixedFilletMeasure(IModelDoc2 Document,string Label,Dictionary<string,object> Program)
    {
        var Reading=Measure(Document,Label,false);
        var Bodies=Array(((IPartDoc)Document).GetBodies2(0,false)).Cast<IBody2>().ToArray();
        Check(Bodies.Length==1 && Array(((IPartDoc)Document).GetBodies2(1,false)).Length==0,"Fixed fillet must yield one solid");
        Reading["result_body"]=MirrorBodyWitness(Bodies[0],MirrorMass(Bodies[0])); Reading["surface_body_count"]=0;
        var Tree=Features(Document);
        Reading["feature_tree"]=Tree.Select(Feature=>{
            bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),
                "error_code",Error,"warning",Warning,"parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray());
        }).ToArray();
        var Owner=Tree.Single(Feature=>Feature.Name=="RecipeFeature"); string Method=TextValue(MapValue(Program["operation"]),"method");
        var Data=Owner.GetDefinition() as ISimpleFilletFeatureData2;
        Check(Data!=null && Data.AccessSelections(Document,null),"Access fixed fillet sources");
        try {
            var Seed=Tree.Single(Feature=>Feature.Name=="SeedFeature");
            var Edges=Method=="asymmetric"?Array(Data.Edges).Cast<IEdge>().Select(Edge=>FilletEndpoints(Edge).Select(Point=>Point.Select(Value=>Value*1000).ToArray()).ToArray()).ToArray():new double[0][][];
            int[] Sets=Method=="face"?new[]{1,2}:Method=="full-round"?new[]{3,4,5}:new int[0];
            var FaceSets=Sets.Select(Index=>Row("index",Index,"faces",Array(Data.GetFaces(Index)).Cast<IFace2>().Select(Face=>DraftFaceWitness(Face,Seed)).ToArray())).ToArray();
            Reading["fillet"]=Row("kind",Method,"type",Data.Type,"profile_type",Data.ConicTypeForCrossSectionProfile,
                "radius_m",Data.DefaultRadius,"distance_m",Data.DefaultDistance,"asymmetric",Data.AsymmetricFillet,
                "tangent_propagation",Data.PropagateToTangentFaces,"selected_edges_mm",Edges,"face_sets",FaceSets);
        } finally { Data.ReleaseSelectionAccess(); }
        return Reading;
    }
}
