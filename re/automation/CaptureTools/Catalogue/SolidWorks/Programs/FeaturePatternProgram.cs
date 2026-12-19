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
    IFeature FeaturePatternAxis(IModelDoc2 Document,bool Linear)
    {
        var Before=new HashSet<string>(Features(Document).Select(Feature=>Feature.Name));
        var First=Features(Document).Single(Feature=>Feature.Name=="Top Plane");
        var Second=Features(Document).Single(Feature=>Feature.Name==(Linear?"Front Plane":"Right Plane"));
        Document.ClearSelection2(true); Check(First.Select2(false,0) && Second.Select2(true,0),"Select exact pattern axis planes");
        Check(Document.InsertAxis2(true),"Create native reference axis");
        var Axes=Features(Document).Where(Feature=>!Before.Contains(Feature.Name) && Feature.GetTypeName2()=="RefAxis").ToArray();
        Check(Axes.Length==1 && Axes[0].GetSpecificFeature2() is IRefAxis,"Pattern axis must be unique");
        Axes[0].Name="PatternAxis"; Document.ClearSelection2(true); return Axes[0];
    }

    void FeaturePatternBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        var Operation=MapValue(Program["operation"]); string Method=TextValue(Operation,"method");
        bool Mirror=Method=="mirror", Linear=Method=="linear" || Mirror;
        int Count=Mirror?2:Convert.ToInt32(NumberValue(Operation,"count"));
        var Seed=Linear?Row("kind","block","width_mm",40,"depth_mm",20,"height_mm",10)
                       :Row("kind","cylinder","diameter_mm",20,"height_mm",10);
        ProgramSeed(Document,Seed,"XY");
        var Bodies=Array(((IPartDoc)Document).GetBodies2(0,false)).Cast<IBody2>().ToArray();
        Check(Bodies.Length==1,"Pattern requires one original seed body"); Bodies[0].Name="SeedBody";
        var Profile=Row("kind","circle","support","seed_top_face","origin_mm",Linear?new[]{5.0,10.0,10.0}:new[]{6.0,0.0,10.0},"diameter_mm",Linear?6.0:4.0);
        var Sketch=ProgramProfile(Document,Profile,"XY","PatternProfile",false);
        bool Reverse=IsFrameFlip((ISketch)Sketch.GetSpecificFeature2(),"XY");
        Extrusion(Document,Sketch,"PatternSeedFeature",Reverse,Linear?.005:0,!Linear,!Linear);
        Rebuild(Document);
        var Source=Features(Document).Single(Feature=>Feature.Name=="PatternSeedFeature");
        if(Mirror) {
            Document.ClearSelection2(true);
            Check(Document.Extension.SelectByID2("Right Plane","PLANE",0,0,0,false,0,null,0),"Select mirror base plane");
            var Plane=Document.FeatureManager.InsertRefPlane(8,.020,0,0,0,0) as IFeature;
            Check(Plane!=null && Plane.GetTypeName2()=="RefPlane","Create mirror feature plane"); Plane.Name="PatternPlane";
            Document.ClearSelection2(true);
            Check(Plane.Select2(false,2) && Source.Select2(true,1),"Select exact mirror plane and source feature");
            var Before=new HashSet<string>(Features(Document).Select(Feature=>Feature.Name)); int Marked=NativeCast<ISelectionMgr>(Document.SelectionManager).GetSelectedObjectCount2(-1);
            var MirrorFeature=Document.FeatureManager.InsertMirrorFeature2(false,false,false,false,0) as IFeature;
            var Added=Features(Document).Where(Feature=>!Before.Contains(Feature.Name)).ToArray();
            if(MirrorFeature==null && Added.Count(Feature=>Feature.GetTypeName2()=="MirrorPattern")==1) MirrorFeature=Added.Single(Feature=>Feature.GetTypeName2()=="MirrorPattern");
            Check(MirrorFeature!=null && MirrorFeature.GetTypeName2()=="MirrorPattern" && MirrorFeature.GetDefinition() is IMirrorPatternFeatureData,"Create typed mirror feature pattern from "+Marked+" selections added "
                +string.Join(",",Added.Select(Feature=>Feature.Name+":"+Feature.GetTypeName2())));
            MirrorFeature.Name="RecipeFeature"; Document.ClearSelection2(true); Rebuild(Document); return;
        }
        var Axis=FeaturePatternAxis(Document,Linear);
        var AxisRef=Axis.GetSpecificFeature2() as IRefAxis; var Endpoints=AxisRef.GetRefAxisParams() as double[];
        Check(Endpoints!=null && Endpoints.Length==6,"Pattern axis has no native endpoints");
        Document.ClearSelection2(true); Check(Source.Select2(false,4) && Axis.Select2(true,1),"Select native pattern seed and axis");
        // the definition takes its seed from the preselection, and assigning the feature array before the body flag crashes SOLIDWORKS
        IFeature Pattern;
        if(Linear) {
            var Data=Document.FeatureManager.CreateDefinition(6) as ILinearPatternFeatureData;
            Check(Data!=null,"Create linear pattern definition");
            Data.BodyPattern=false; Data.D1Axis=AxisRef; if(Data.GetPatternFeatureCount()!=1) Data.PatternFeatureArray=new object[]{Source};
            Data.D1TotalInstances=Count; Data.D1Spacing=.015; Data.D1ReverseDirection=Endpoints[3]<Endpoints[0];
            Data.D2TotalInstances=1; Data.GeometryPattern=false; Data.VarySketch=false;
            Pattern=Document.FeatureManager.CreateFeature(Data) as IFeature;
            Check(Pattern!=null && Pattern.GetTypeName2()=="LPattern" && Pattern.GetDefinition() is ILinearPatternFeatureData,"Create typed linear feature pattern");
        } else {
            var Data=Document.FeatureManager.CreateDefinition(5) as ICircularPatternFeatureData;
            Check(Data!=null,"Create circular pattern definition");
            Data.BodyPattern=false; Data.Axis=AxisRef; if(Data.GetPatternFeatureCount()!=1) Data.PatternFeatureArray=new object[]{Source};
            Data.TotalInstances=Count; Data.Spacing=2*Math.PI; Data.EqualSpacing=true; Data.Direction2=false;
            Data.GeometryPattern=false; Data.VarySketch=false;
            Pattern=Document.FeatureManager.CreateFeature(Data) as IFeature;
            Check(Pattern!=null && Pattern.GetTypeName2()=="CirPattern" && Pattern.GetDefinition() is ICircularPatternFeatureData,"Create typed circular feature pattern");
        }
        Pattern.Name="RecipeFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }

    void FeaturePatternEdit(IModelDoc2 Document,Dictionary<string,object> Program,string Parameter,double Value)
    {
        Check(Parameter=="count" && Value==Math.Floor(Value),"Only discrete pattern counts are editable");
        string Method=TextValue(MapValue(Program["operation"]),"method");
        Check(Method=="linear"?(Value==2 || Value==3):(Value==3 || Value==4),"Pattern count edit is outside the pinned cohort");
        var Owner=Features(Document).Single(Feature=>Feature.Name=="RecipeFeature");
        if(Method=="linear") {
            var Data=Owner.GetDefinition() as ILinearPatternFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access linear pattern for count edit");
            bool Access=true;
            try { Data.D1TotalInstances=(int)Value; bool Modified=Owner.ModifyDefinition(Data,Document,null); Access=false; Check(Modified,"Apply linear instance count edit"); }
            finally { if(Access) Data.ReleaseSelectionAccess(); }
        } else {
            var Data=Owner.GetDefinition() as ICircularPatternFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access circular pattern for count edit");
            bool Access=true;
            try { Data.TotalInstances=(int)Value; bool Modified=Owner.ModifyDefinition(Data,Document,null); Access=false; Check(Modified,"Apply circular instance count edit"); }
            finally { if(Access) Data.ReleaseSelectionAccess(); }
        }
        Rebuild(Document);
    }

    Dictionary<string,object> FeaturePatternMeasure(IModelDoc2 Document,string Label,Dictionary<string,object> Program)
    {
        var Reading=Measure(Document,Label,false);
        var Bodies=Array(((IPartDoc)Document).GetBodies2(0,false)).Cast<IBody2>().ToArray();
        Check(Bodies.Length==1 && Array(((IPartDoc)Document).GetBodies2(1,false)).Length==0,"Pattern must yield one solid");
        Reading["result_body"]=MirrorBodyWitness(Bodies[0],MirrorMass(Bodies[0])); Reading["surface_body_count"]=0;
        var Cylinders=new List<object>();
        foreach(var Face in Array(Bodies[0].GetFaces()).Cast<IFace2>()) {
            var Surface=Face.GetSurface() as ISurface; if(Surface==null || !Surface.IsCylinder()) continue;
            var Params=Surface.CylinderParams as double[]; Check(Params!=null && Params.Length>=7,"Incomplete native cylindrical surface");
            Cylinders.Add(Row("axis_point_mm",Params.Take(3).Select(Value=>Value*1000).ToArray(),"axis_direction",Params.Skip(3).Take(3).ToArray(),"radius_mm",Params[6]*1000));
        }
        Reading["cylinders"]=Cylinders.ToArray();
        var Tree=Features(Document);
        Reading["feature_tree"]=Tree.Select(Feature=>{
            bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),
                "error_code",Error,"warning",Warning,"parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray());
        }).ToArray();
        var Owner=Tree.Single(Feature=>Feature.Name=="RecipeFeature"); var Seed=Tree.Single(Feature=>Feature.Name=="PatternSeedFeature");
        string Method=TextValue(MapValue(Program["operation"]),"method");
        if(Method=="mirror") {
            var Plane=Tree.Single(Feature=>Feature.Name=="PatternPlane");
            var Data=Owner.GetDefinition() as IMirrorPatternFeatureData;
            Check(Data!=null && Data.AccessSelections(Document,null),"Access mirror pattern references");
            try {
                var Sources=Array(Data.PatternFeatureArray).Cast<IFeature>().ToArray();
                Reading["pattern"]=Row("kind","mirror","geometry_pattern",Data.GeometryPattern,
                    "source_count",Data.GetPatternFeatureCount(),"source_names",Sources.Select(Feature=>Feature.Name).ToArray(),
                    "source_equalities",Sources.Select(Feature=>app.IsSame(Feature,Seed)).ToArray(),"plane_type",Data.GetMirrorPlaneType(),
                    "plane_equality",app.IsSame(Data.Plane,Plane)==1 || app.IsSame(Data.Plane,Plane.GetSpecificFeature2())==1,
                    "face_count",Data.GetMirrorFaceCount());
            } finally { Data.ReleaseSelectionAccess(); }
            return Reading;
        }
        var Axis=Tree.Single(Feature=>Feature.Name=="PatternAxis"); var AxisObject=Axis.GetSpecificFeature2() as IRefAxis;
        Check(AxisObject!=null,"Pattern axis is not a native reference axis");
        if(Method=="linear") {
            var Data=Owner.GetDefinition() as ILinearPatternFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access linear pattern references");
            try {
                var Sources=Array(Data.PatternFeatureArray).Cast<IFeature>().ToArray();
                Reading["pattern"]=Row("kind","linear","count",Data.D1TotalInstances,"spacing_m",Data.D1Spacing,
                    "reverse",Data.D1ReverseDirection,"second_count",Data.D2TotalInstances,"geometry_pattern",Data.GeometryPattern,
                    "body_pattern",Data.BodyPattern,"vary_sketch",Data.VarySketch,"skipped_count",Data.GetSkippedItemCount(),
                    "source_names",Sources.Select(Feature=>Feature.Name).ToArray(),"source_equalities",Sources.Select(Feature=>app.IsSame(Feature,Seed)).ToArray(),
                    "axis_equality",app.IsSame(Data.D1Axis,AxisObject),"axis_endpoints_m",AxisObject.GetRefAxisParams());
            } finally { Data.ReleaseSelectionAccess(); }
        } else {
            var Data=Owner.GetDefinition() as ICircularPatternFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access circular pattern references");
            try {
                var Sources=Array(Data.PatternFeatureArray).Cast<IFeature>().ToArray();
                Reading["pattern"]=Row("kind","circular","count",Data.TotalInstances,"equal_spacing",Data.EqualSpacing,
                    "spacing_rad",Data.Spacing,"direction2",Data.Direction2,"geometry_pattern",Data.GeometryPattern,
                    "body_pattern",Data.BodyPattern,"vary_sketch",Data.VarySketch,"skipped_count",Data.GetSkippedItemCount(),
                    "source_names",Sources.Select(Feature=>Feature.Name).ToArray(),"source_equalities",Sources.Select(Feature=>app.IsSame(Feature,Seed)).ToArray(),
                    "axis_equality",app.IsSame(Data.Axis,AxisObject),"axis_endpoints_m",AxisObject.GetRefAxisParams());
            } finally { Data.ReleaseSelectionAccess(); }
        }
        return Reading;
    }
}
