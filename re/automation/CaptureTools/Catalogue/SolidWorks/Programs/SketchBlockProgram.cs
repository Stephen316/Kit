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
    static bool IsSketchBlockProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="sketch_block";
    }
    static void CheckSketchBlockCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        string Recipe=TextValue(Case,"recipe"); bool Instances=Recipe=="sk-block-instance";
        Check((Instances || Recipe=="sk-block-definition") && MapValue(Case["parameters"]).Count==0 && Options.Count==4
            && TextValue(Options,"basis")=="XY" && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline"
            && Program.Keys.OrderBy(Key=>Key).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"})
            && Program["schema"] is int && (int)Program["schema"]==1 && Program["seed"]==null
            && TextValue(Program,"recipe_sha256")== (Instances?"5d5e13e0f2fd9bc9f010989ded7473b9c1fe6ef5dc7bf1b368ddf5d21b73791e":"6d18b17862b1aead39a0a4a8e7b32663aeb9c31c116baba8264d59e377a360af")
            && Profile.Count==3 && TextValue(Profile,"kind")=="block_rectangle" && NumberValue(Profile,"width_mm")==10 && NumberValue(Profile,"height_mm")==5
            && Op.Count==4 && TextValue(Op,"kind")=="sketch_block" && TextValue(Op,"mode")== (Instances?"instances":"definition")
            && TextValue(Op,"effect")=="none" && TextValue(Op,"feature_name")=="Tab" && MapValue(Program["bindings"]).Count==0
            && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0,"Invalid sketch block contract");
    }
    void SketchBlockBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        var Sketch=BeginSketch(Document,"XY",null); var Edges=Rectangle(Document,Sketch,"XY",0,0,.010,.005,0);
        foreach(var Edge in Edges) SketchRelation(Document,"sgFIXED",Edge);
        var Manager=Document.SketchManager;
        Check(Manager.GetSketchBlockDefinitionCount()==0,"Expected an empty block definition roster");
        var AtOrigin=new[]{0.0,0.0,0.0};
        var Origin=NativeCast<MathPoint>(math.CreatePoint(AtOrigin));
        var Roster=SelectSketchSegments(Document,Edges);
        var Definition=RunSketchCommand(Document,Roster,"MakeSketchBlockFromSelected",()=>Manager.MakeSketchBlockFromSelected(Origin),
            Result=>Result!=null,(object)AtOrigin);
        var Definitions=Array(Manager.GetSketchBlockDefinitions());
        Check(Definitions.Length==1 && Manager.GetSketchBlockDefinitionCount()==1 && app.IsSame(Definitions[0],Definition)==1
            && Definition.GetFeature()!=null,"Expected one native block definition before insertion");
        Definition.GetFeature().Name="Tab";
        var Existing=Array(Definition.GetInstances()).Cast<ISketchBlockInstance>().ToArray();
        Check(Existing.Length==Definition.GetInstanceCount() && Existing.Length<=1,"Unexpected initial block instance roster");
        if(TextValue(MapValue(Program["operation"]),"mode")=="instances") {
            if(Existing.Length==0) InsertFixedBlock(Document,Definition,Origin);
            else { var Point=(double[])Existing[0].InstancePosition.ArrayData; Check(Point.Length==3 && Point.All(Value=>Math.Abs(Value)<1e-9),"Existing block instance is not at origin"); }
            var Location=Transform(new[]{.020,0.0,0.0},Sketch.ModelToSketchTransform);
            InsertFixedBlock(Document,Definition,NativeCast<MathPoint>(math.CreatePoint(Location)));
        }
        EndSketch(Document,Sketch,"HostSketch"); Document.ClearSelection2(true); Rebuild(Document);
    }
    static void InsertFixedBlock(IModelDoc2 Document,SketchBlockDefinition Definition,MathPoint Position)
    {
        Document.ClearSelection2(true);
        var Instance=RunSketchCommand(Document,"InsertSketchBlockInstance",
            ()=>Document.SketchManager.InsertSketchBlockInstance(Definition,Position,1,0),
            Result=>Result!=null,null,Definition.GetFeature().Name,Position.ArrayData,1.0,0.0);
        Check(Instance.Select(false,null),"Select inserted block instance "+Instance.Name);
        Document.SketchAddConstraints("sgFIXED");
        Document.ClearSelection2(true);
    }

    Dictionary<string,object> SketchBlockMeasure(IModelDoc2 Document,string Label)
    {
        var Reading=Measure(Document,Label,false); var Part=NativeCast<IPartDoc>(Document);
        Check(Array(Part.GetBodies2(0,false)).Length==0 && Array(Part.GetBodies2(1,false)).Length==0,"Sketch block must not create bodies"); Reading["surface_body_count"]=0;
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Host=Tree.Single(Feature=>Feature.Name=="HostSketch"); var HostSketch=NativeCast<ISketch>(Host.GetSpecificFeature2());
        var Definitions=Array(Document.SketchManager.GetSketchBlockDefinitions()).Cast<ISketchBlockDefinition>().ToArray();
        Check(Definitions.Length==Document.SketchManager.GetSketchBlockDefinitionCount() && Definitions.Length==1,"Block definition roster differs");
        var Definition=Definitions[0]; var BlockSketch=Definition.GetSketch(); Check(BlockSketch!=null && Definition.GetFeature()!=null && Definition.InsertionPoint!=null,"Block definition details missing");
        var Segments=Array(BlockSketch.GetSketchSegments()).Cast<ISketchSegment>().ToArray(); var Instances=Array(Definition.GetInstances()).Cast<ISketchBlockInstance>().ToArray();
        Check(Instances.Length==Definition.GetInstanceCount() && Instances.Length==HostSketch.GetSketchBlockInstanceCount(),"Block instance roster differs");
        Reading["block"]=Row("name",Definition.GetFeature().Name,"type",Definition.GetFeature().GetTypeName2(),"linked",Definition.LinkToFile,
            "insertion_point_mm",Scale((double[])Definition.InsertionPoint.ArrayData,1000),"line_count",Definition.GetLineCount(),
            "segments",Segments.Select(Segment=> { var Line=Segment as ISketchLine; Check(Line!=null,"Block definition must contain only lines");
                return Row("construction",Segment.ConstructionGeometry,"start_mm",RelationPosition(HostSketch,V(Line.IGetStartPoint2())),"end_mm",RelationPosition(HostSketch,V(Line.IGetEndPoint2()))); }).ToArray(),
            "instances",Instances.Select(Instance=> { var Position=(double[])Instance.InstancePosition.ArrayData; var TransformValue=Instance.BlockToSketchTransform;
                Check(TransformValue!=null,"Block instance transform missing");
                var Probes=new[]{new[]{0.0,0.0,0.0},new[]{.010,0.0,0.0},new[]{0.0,.005,0.0}}.Select(Point=>RelationPosition(HostSketch,Transform(Point,TransformValue))).ToArray();
                var Lines=Segments.Select(Segment=> { var Line=NativeCast<ISketchLine>(Segment);
                    return new[]{RelationPosition(HostSketch,Transform(V(Line.IGetStartPoint2()),TransformValue)),RelationPosition(HostSketch,Transform(V(Line.IGetEndPoint2()),TransformValue))}; }).ToArray();
                return Row("name",Instance.Name,"position_mm",RelationPosition(HostSketch,Position),"scale",Instance.Scale,"angle_rad",Instance.Angle,
                    "definition_equality",app.IsSame(Instance.Definition,Definition),"host_equality",app.IsSame(Instance.GetSketch(),HostSketch),"probes_mm",Probes,"segments_mm",Lines);
            }).ToArray());
        return Reading;
    }
}
