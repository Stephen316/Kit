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
    static bool IsSheetEdgeFlangeProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="sheet_edge_flange";
    }
    static void CheckSheetEdgeFlangeCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]); var Seed=MapValue(Program["seed"]);
        var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        Check(TextValue(Case,"recipe")=="sm-edge-flange" && MapValue(Case["parameters"]).Count==0 && Options.Count==4
            && TextValue(Options,"basis")=="XY" && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline"
            && Program.Keys.OrderBy(Key=>Key).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"})
            && Program["schema"] is int && (int)Program["schema"]==1 && TextValue(Program,"recipe_sha256")=="ef589b8dc8116088f7d9ee10466555a0e8249669aa22b5e45802d30b3918e893"
            && Seed.Count==2 && TextValue(Seed,"kind")=="sheet" && TextValue(Seed,"source_sha256")=="1890d8ea4e4ea79b698fecdd53f99a51e73cbf0ad6b13beb3fcfe50376c72bad"
            && Profile.Count==3 && TextValue(Profile,"kind")=="sheet_rectangle" && NumberValue(Profile,"width_mm")==40 && NumberValue(Profile,"height_mm")==20
            && Op.Count==5 && TextValue(Op,"kind")=="sheet_edge_flange" && NumberValue(Op,"angle_deg")==90 && NumberValue(Op,"length_mm")==10
            && TextValue(Op,"effect")=="adds" && TextValue(Op,"feature_name")=="EdgeFlangeFeature"
            && MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0,"Invalid edge flange contract");
    }
    void SheetEdgeFlangeBuild(IModelDoc2 Document)
    {
        SheetBaseBuild(Document,Row("operation",Row("thickness_mm",1)));
        var Sheet=Features(Document).Single(Feature=>Feature.GetTypeName2()=="SheetMetal"); var Data=Sheet.GetDefinition() as ISheetMetalFeatureData;
        Check(Data!=null && Data.AccessSelections(Document,null),"Access seed sheet relief"); bool Access=true;
        try { Data.UseAutoRelief=true; Data.AutoReliefType=1; bool Modified=Sheet.ModifyDefinition(Data,Document,null); Access=false; Check(Modified,"Set rectangular seed relief"); }
        finally { if(Access) Data.ReleaseSelectionAccess(); }
        Rebuild(Document);
        var Body=Array(NativeCast<IPartDoc>(Document).GetBodies2(0,false)).Cast<IBody2>().Single();
        var Edges=Array(Body.GetEdges()).Cast<IEdge>().Where(Edge=> {
            var Ends=FilletEndpoints(Edge); return Ends!=null && ((FilletPoint(Ends[0],new[]{0.0,.020,.001}) && FilletPoint(Ends[1],new[]{.040,.020,.001})) ||
                (FilletPoint(Ends[1],new[]{0.0,.020,.001}) && FilletPoint(Ends[0],new[]{.040,.020,.001})));
        }).ToArray();
        Check(Edges.Length==1,"Select unique full seed edge");
        var Definition=Document.FeatureManager.CreateDefinition(37) as IEdgeFlangeFeatureData; Check(Definition!=null,"Create edge flange definition");
        Definition.Edges=new object[]{Edges[0]}; Definition.BendAngle=Math.PI/2; Definition.UseDefaultBendRadius=true;
        Definition.OffsetType=0; Definition.OffsetDistance=.010; Definition.OffsetDimType=1; Definition.PositionType=1;
        Definition.UsePositionOffset=false; Definition.UseDefaultBendAllowance=true; Definition.UseDefaultBendRelief=true;
        var Result=Document.FeatureManager.CreateFeature(Definition) as IFeature;
        Check(Result!=null && Result.GetTypeName2()=="EdgeFlange" && Result.GetDefinition() is IEdgeFlangeFeatureData,"Create typed edge flange");
        Result.Name="EdgeFlangeFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }
    Dictionary<string,object> SheetEdgeFlangeMeasure(IModelDoc2 Document,string Label)
    {
        var Reading=SheetBaseMeasure(Document,Label); var Body=Array(NativeCast<IPartDoc>(Document).GetBodies2(0,false)).Cast<IBody2>().Single();
        var Cylinders=new List<object>();
        foreach(var Face in Array(Body.GetFaces()).Cast<IFace2>()) {
            var Surface=Face.GetSurface() as ISurface; if(Surface==null || !Surface.IsCylinder()) continue;
            var Params=Surface.CylinderParams as double[]; Check(Params!=null && Params.Length>=7,"Incomplete bend cylinder");
            Cylinders.Add(Row("axis_point_mm",Params.Take(3).Select(Value=>Value*1000).ToArray(),"axis_direction",Params.Skip(3).Take(3).ToArray(),"radius_mm",Params[6]*1000,"area_mm2",Face.GetArea()*1e6));
        }
        var Tree=Features(Document); var Owner=Tree.Single(Feature=>Feature.Name=="EdgeFlangeFeature");
        var Data=Owner.GetDefinition() as IEdgeFlangeFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access edge flange source");
        try {
            var Edges=Array(Data.Edges).Cast<IEdge>().ToArray(); var SeedBody=Array(NativeCast<IPartDoc>(Document).GetBodies2(0,false)).Cast<IBody2>().Single();
            Reading["edge_flange"]=Row("angle_rad",Data.BendAngle,"length_m",Data.OffsetDistance,"length_type",Data.OffsetDimType,
                "position_type",Data.PositionType,"default_radius",Data.UseDefaultBendRadius,"radius_m",Data.BendRadius,
                "default_allowance",Data.UseDefaultBendAllowance,"default_relief",Data.UseDefaultBendRelief,"edge_count",Data.GetEdgeCount(),
                "edges",Edges.Select(Edge=>Row("endpoints_mm",FilletEndpoints(Edge).Select(Point=>Point.Select(Value=>Value*1000).ToArray()).ToArray(),
                    "body_equality",app.IsSame(Edge.GetBody(),SeedBody))).ToArray(),"cylinders",Cylinders.ToArray());
        } finally { Data.ReleaseSelectionAccess(); }
        return Reading;
    }
}
