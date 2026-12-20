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

    static void CheckChamferProgram(Dictionary<string,object> Program)
    {
        var Seed=MapValue(Program["seed"]);
        var Operation=MapValue(Program["operation"]);
        var Selector=MapValue(Operation["selector"]);
        double Distance=NumberValue(Operation,"distance_mm");
        Check(TextValue(Seed,"kind")=="block" && NumberValue(Seed,"width_mm").Equals(40.0)
            && NumberValue(Seed,"depth_mm").Equals(20.0) && NumberValue(Seed,"height_mm").Equals(10.0),"Chamfer requires the written semantic seed");
        Check(TextValue(Operation,"effect")=="removes" && NumberValue(Operation,"angle_deg").Equals(45.0)
            && Distance>=.5 && Distance<=5,"Unsupported bounded chamfer geometry");
        Check(Operation["tangent_propagation"] is bool && !(bool)Operation["tangent_propagation"]
            && Operation["flipped"] is bool && !(bool)Operation["flipped"],"Unsupported chamfer flags");
        Check(TextValue(Selector,"kind")=="seed_max_uv_vertical" && TextValue(Selector,"seed_owner")=="SeedFeature"
            && Selector.Count==2,"Unsupported semantic chamfer selector");
    }

    void ChamferProgram(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        CheckChamferProgram(Program);
        object PartObject=Document;
        var Bodies=Array(((IPartDoc)PartObject).GetBodies2(0,false)).Cast<IBody2>().ToArray();
        Check(Bodies.Length==1,"Chamfer seed must have exactly one solid body");
        Bodies[0].Name="SeedBody";
        var SeedProfile=Features(Document).Single(Found=>Found.Name=="SeedProfile");
        var SeedFeature=Features(Document).Single(Found=>Found.Name=="SeedFeature");
        Dimensions(SeedProfile).Single(Dimension=>Dimension.Name=="width_mm").Name="seed_width_mm";
        Dimensions(SeedProfile).Single(Dimension=>Dimension.Name=="height_mm").Name="seed_depth_mm";
        Dimensions(SeedFeature).Single(Dimension=>Dimension.Name=="depth_mm").Name="seed_height_mm";
        var Edge=FilletSelection(Array(Bodies[0].GetEdges()).Cast<IEdge>(),MapValue(Program["seed"]));
        Document.ClearSelection2(true);
        object SelectionObject=Document.SelectionManager;
        var Selection=((ISelectionMgr)SelectionObject).CreateSelectData();
        Selection.Mark=0;
        object EdgeObject=Edge;
        Check(((IEntity)EdgeObject).Select4(false,Selection),"Select unique semantic seed edge for chamfer");
        var Operation=MapValue(Program["operation"]);
        var Feature=InsertDirectChamfer(Document,swChamferType_e.swChamferAngleDistance,Millimetres(Operation,"distance_mm"),Math.PI/4);
        Feature.Name=TextValue(Operation,"feature_name");
        Document.ClearSelection2(true);
    }

    IFeature InsertDirectChamfer(IModelDoc2 Document,swChamferType_e Type,double First,double Second,double Third=0,bool Unordered=false)
    {
        bool Vertex=Type==swChamferType_e.swChamferVertex;
        bool Angle=Type==swChamferType_e.swChamferAngleDistance;
        const int Options=0;
        double Width=Vertex?0:First, Radians=Angle?Second:0, OtherDistance=Vertex || Angle?0:Second;
        double Vertex1=Vertex?First:0, Vertex2=Vertex?Second:0;
        string Call=ProgramCall("IFeatureManager.InsertFeatureChamfer",Vertex?"vertex distances":Angle?"width and angle":"edge width and other distance (measured)",
            Options,(int)Type,Width,Radians,OtherDistance,Vertex1,Vertex2,Third);
        var Feature=Document.FeatureManager.InsertFeatureChamfer(Options,(int)Type,Width,Radians,OtherDistance,Vertex1,Vertex2,Third);
        var Data=Feature==null?null:Feature.GetDefinition() as IChamferFeatureData2;
        Check(Feature!=null && Feature.GetTypeName2()=="Chamfer" && Data!=null && Data.Type==(int)Type,
            "Chamfer returned "+(Feature==null?"null":Feature.GetTypeName2())+": "+Call);
        Check(Data.AccessSelections(Document,null),"Access created chamfer: "+Call);
        try {
            double A=Vertex?Data.GetVertexChamferDistance(0):Data.GetEdgeChamferDistance(0);
            double B=Vertex?Data.GetVertexChamferDistance(1):Angle?Data.EdgeChamferAngle:Data.GetEdgeChamferDistance(1);
            double C=Vertex?Data.GetVertexChamferDistance(2):0;
            Check((Unordered ? Math.Abs(Math.Min(A,B)-Math.Min(First,Second))<1e-8 && Math.Abs(Math.Max(A,B)-Math.Max(First,Second))<1e-8 : Math.Abs(A-First)<1e-8 && Math.Abs(B-Second)<1e-8) && Math.Abs(C-Third)<1e-8,
                "Chamfer readback "+A+", "+B+", "+C+" differs: "+Call);
        } finally { Data.ReleaseSelectionAccess(); }
        return Feature;
    }

    static object ChamferReading(IModelDoc2 Document,IChamferFeatureData2 Chamfer)
    {
        Check(Chamfer.AccessSelections(Document,null),"Access native chamfer topology references");
        try {
            var Selected=Array(Chamfer.Edges).Cast<IEdge>().ToArray();
            Check(Selected.Length==1,"Chamfer readback requires one selected semantic edge");
            var Edges=Selected.Select(Edge=> {
                var Endpoints=FilletEndpoints(Edge);
                return Endpoints==null?null:Endpoints.Select(Point=>Point.Select(Value=>Value*1000).ToArray()).ToArray();
            }).ToArray();
            return Row("kind","chamfer","type",Chamfer.Type,"distance1_m",Chamfer.GetEdgeChamferDistance(0),
                "distance2_m",Chamfer.GetEdgeChamferDistance(1),"angle_rad",Chamfer.EdgeChamferAngle,
                "equal_distance",Chamfer.EqualDistance,"flipped",Chamfer.GetIsFlipped(Selected[0]),
                "keep_features",Chamfer.KeepFeatures,"tangent_propagation",Chamfer.TangentPropagation,
                "selected_edges_mm",Edges);
        } finally { Chamfer.ReleaseSelectionAccess(); }
    }
}
