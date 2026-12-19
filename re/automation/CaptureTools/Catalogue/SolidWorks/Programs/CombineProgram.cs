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
    void CombineSeed(IModelDoc2 Document,double Left,string Suffix)
    {
        var Sketch=BeginSketch(Document,"XY",null); var Manager=Document.SketchManager;
        bool Prior=Manager.AddToDB;
        ISketchSegment[] Edges;
        try { Manager.AddToDB=true; Edges=Rectangle(Document,Sketch,"XY",Left,0,Left+.040,.020,0); }
        finally { Manager.AddToDB=Prior; }
        foreach(var EdgeValue in Edges) SketchRelation(Document,"sgFIXED",EdgeValue);
        var Profile=EndSketch(Document,Sketch,"SeedProfile"+Suffix);
        var Frame=(ISketch)Profile.GetSpecificFeature2(); bool Reverse=IsFrameFlip(Frame,"XY");
        Document.ClearSelection2(true); Check(Profile.Select2(false,0),"Select separate block profile");
        var Feature=Document.FeatureManager.FeatureExtrusion3(true,false,Reverse,0,0,.010,0,
            false,false,false,false,0,0,false,false,false,false,false,true,true,0,0,false);
        Check(Feature!=null,"Create separate combine seed body"); Feature.Name="SeedFeature"+Suffix;
        Rebuild(Document);
    }

    IBody2[] TwoBlockSeed(IModelDoc2 Document)
    {
        CombineSeed(Document,0,"A"); CombineSeed(Document,.020,"B");
        return SeedPair(Document);
    }

    // body pointers are found by their seed bounds so a rebuilt document can be asked again
    IBody2[] SeedPair(IModelDoc2 Document)
    {
        var Bodies=Array(((IPartDoc)Document).GetBodies2(0,false)).Cast<IBody2>().ToArray();
        Check(Bodies.Length==2,"Two-block seed must contain exactly two independent bodies");
        IBody2 A=null,B=null;
        foreach(var Body in Bodies) {
            var Bounds=MirrorBounds(Body); var Mass=MirrorMass(Body);
            Check(Math.Abs(Mass[3]*1e9-8000)<1e-6 && Math.Abs(Bounds[1])<1e-6 && Math.Abs(Bounds[2])<1e-6
                && Math.Abs(Bounds[4]-20)<1e-6 && Math.Abs(Bounds[5]-10)<1e-6,"Combine seed geometry differs");
            if(Math.Abs(Bounds[0])<1e-6 && Math.Abs(Bounds[3]-40)<1e-6) { Check(A==null,"Ambiguous BodyA"); A=Body; }
            else if(Math.Abs(Bounds[0]-20)<1e-6 && Math.Abs(Bounds[3]-60)<1e-6) { Check(B==null,"Ambiguous BodyB"); B=Body; }
            else Check(false,"Unexpected combine seed bounds");
        }
        Check(A!=null && B!=null,"Combine seed bodies are incomplete"); A.Name="BodyA"; B.Name="BodyB";
        return new[]{A,B};
    }

    void CombineBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        var Sources=TwoBlockSeed(Document); var A=Sources[0]; var B=Sources[1];
        string Method=TextValue(MapValue(Program["operation"]),"method");
        int Code=Method=="add"?15903:Method=="subtract"?15902:15901;
        Func<IBody2,IBody2,IFeature> Combine=(Main,Tool)=>Document.FeatureManager.InsertCombineFeature(Code,Method=="subtract"?NativeCast<Body2>(Main):null,
            Method=="subtract"?new object[]{Tool}:new object[]{Main,Tool}) as IFeature;
        var Feature=Combine(A,B);
        // renamed seed bodies can leave stale pointers, so the pair is found again after a rebuild
        if(Feature==null) { Rebuild(Document); var Fresh=SeedPair(Document); Feature=Combine(Fresh[0],Fresh[1]); }
        if(Feature==null) {
            var Fresh=SeedPair(Document); Document.ClearSelection2(true);
            // the documented selection path needs mark 1 on the subtract target, mark 2 on every tool body and an empty tool array
            Func<int,SelectData> Marked=Mark=>{ var Data=(SelectData)NativeCast<ISelectionMgr>(Document.SelectionManager).CreateSelectData(); Data.Mark=Mark; return Data; };
            Check(Fresh[0].Select2(false,Marked(Method=="subtract"?1:2)) && Fresh[1].Select2(true,Marked(2)),"Select combine seed bodies");
            Feature=Document.FeatureManager.InsertCombineFeature(Code,null,new object[0]) as IFeature;
        }
        Check(Feature!=null,"Create native combine feature returned none for "+Method+" after fresh bodies and selection");
        Check(Feature.GetTypeName2()=="CombineBodies" && Feature.GetDefinition() is ICombineBodiesFeatureData,"Native combine feature type "+Feature.GetTypeName2());
        Feature.Name="RecipeFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }

    Dictionary<string,object> CombineMeasure(IModelDoc2 Document,string Label,Dictionary<string,object> Program)
    {
        var Reading=Measure(Document,Label,false);
        var Bodies=Array(((IPartDoc)Document).GetBodies2(0,false)).Cast<IBody2>().ToArray();
        Check(Bodies.Length==1 && Array(((IPartDoc)Document).GetBodies2(1,false)).Length==0,"Combine must yield one solid and no surface bodies");
        var Result=MirrorBodyWitness(Bodies[0],MirrorMass(Bodies[0]));
        Reading["result_body"]=Result; Reading["surface_body_count"]=0;
        var FeaturesValue=Features(Document);
        Reading["feature_tree"]=FeaturesValue.Select(Feature=>{
            bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),
                "error_code",Error,"warning",Warning,"parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray());
        }).ToArray();
        var Owner=FeaturesValue.Single(Feature=>Feature.Name=="RecipeFeature");
        var Data=Owner.GetDefinition() as ICombineBodiesFeatureData;
        Check(Data!=null && Data.AccessSelections(NativeCast<ModelDoc2>(Document),null),"Access native combine body references");
        try {
            var Tools=Array(Data.BodiesToCombine).Cast<IBody2>().ToArray();
            Check(Tools.Length==Data.GetBodiesToCombineCount(),"Combine tool reference count differs");
            var Main=Data.MainBody as IBody2;
            Reading["combine"]=Row("operation_type",Data.OperationType,
                "main",Main==null?null:MirrorBodyWitness(Main,MirrorMass(Main)),
                "tools",Tools.Select(Body=>MirrorBodyWitness(Body,MirrorMass(Body))).ToArray());
        } finally { Data.ReleaseSelectionAccess(); }
        return Reading;
    }
}
