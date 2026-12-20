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
    const int BlindFlangeOffset=(int)swFlangeOffsetTypes_e.swFlangeOffsetBlind;
    const int EdgeFlangeDefinition=(int)swFeatureNameID_e.swFmEdgeFlange;
    const int FlangeLengthOrigin=(int)swFlangeDimTypes_e.swFlangeDimTypeOuterVirtualSharp;
    const int FlangePosition=(int)swFlangePositionTypes_e.swFlangePositionTypeMaterialInside;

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
        var Sheet=Features(Document).Single(Feature=>Feature.GetTypeName2()=="SheetMetal");
        SetRectangularSheetRelief(Document,Sheet);
        var Body=Array(NativeCast<IPartDoc>(Document).GetBodies2(0,false)).Cast<IBody2>().Single();
        var Edges=Array(Body.GetEdges()).Cast<IEdge>().Where(Edge=> {
            var Ends=FilletEndpoints(Edge); return Ends!=null && ((FilletPoint(Ends[0],new[]{0.0,.020,.001}) && FilletPoint(Ends[1],new[]{.040,.020,.001})) ||
                (FilletPoint(Ends[1],new[]{0.0,.020,.001}) && FilletPoint(Ends[0],new[]{.040,.020,.001})));
        }).ToArray();
        Check(Edges.Length==1,"Select unique full seed edge");
        string Stage="create_definition";
        string Call=ProgramCall("IFeatureManager.CreateFeature","edge flange definition",
            "CreateDefinition",EdgeFlangeDefinition,"edges",Edges.Length,"edge_endpoints_m",FilletEndpoints(Edges[0]),"bend_angle_rad",Math.PI/2,
            "use_default_bend_radius",true,"offset_type",BlindFlangeOffset,"offset_distance_m",.010,"offset_dim_type",FlangeLengthOrigin,"position_type",FlangePosition,
            "use_position_offset",false,"use_default_bend_allowance",true,"use_default_bend_relief",true);
        IFeature Result=null;
        try {
            Stage="edge_references";
            var EdgeReferences=Edges.Select(Edge=>Document.Extension.GetPersistReference3(Edge) as byte[]).ToArray();
            Check(EdgeReferences.All(Reference=>Reference!=null && Reference.Length>0),"Missing persistent flange edge reference");
            Stage="flange_sketch";
            var SketchFeatures=new List<IFeature>();
            foreach(var Reference in EdgeReferences) {
                var Edge=ResolveFlangeEdge(Document,Reference);
                Document.ClearSelection2(true);
                Check(NativeCast<IEntity>(Edge).Select4(false,null),"Select edge for flange sketch insertion");
                var SketchFeature=NativeCast<IFeature>(Document.InsertSketchForEdgeFlange(Edge,Math.PI/2,false));
                Check(SketchFeature!=null && SketchFeature.Select2(false,0),"Select edge flange sketch");
                Document.EditSketch();
                var Sketch=NativeCast<ISketch>(Document.GetActiveSketch2());
                Check(Sketch!=null,"Open edge flange sketch");
                Check(NativeCast<IEntity>(ResolveFlangeEdge(Document,Reference)).Select4(false,null),"Select flange edge for sketch");
                Check(Document.SketchManager.SketchUseEdge3(false,false),"Convert flange edge into sketch");
                var Line=NativeCast<ISketchLine>(Array(Sketch.GetSketchSegments()).Single());
                var Start=NativeCast<ISketchPoint>(Line.GetStartPoint2()); var End=NativeCast<ISketchPoint>(Line.GetEndPoint2());
                double Dx=End.X-Start.X, Dy=End.Y-Start.Y, Span=Math.Sqrt(Dx*Dx+Dy*Dy);
                Check(Span>0,"Edge flange sketch has zero length");
                double Ox=-Dy/Span*.010, Oy=Dx/Span*.010;
                Check(Document.SketchManager.CreateLine(Start.X,Start.Y,0,Start.X+Ox,Start.Y+Oy,0)!=null,"Create flange profile side");
                Check(Document.SketchManager.CreateLine(Start.X+Ox,Start.Y+Oy,0,End.X+Ox,End.Y+Oy,0)!=null,"Create flange profile top");
                Check(Document.SketchManager.CreateLine(End.X+Ox,End.Y+Oy,0,End.X,End.Y,0)!=null,"Close flange profile");
                Document.InsertSketch2(true);
                SketchFeatures.Add(SketchFeature);
            }
            Stage="resolve_flange_sources";
            Document.ClearSelection2(true);
            var FlangeEdges=EdgeReferences.Select(Reference=>ResolveFlangeEdge(Document,Reference)).ToArray();
            var Sketches=SketchFeatures.Select(Feature=>NativeCast<ISketch>(Feature.GetSpecificFeature2())).ToArray();
            Check(Sketches.All(Sketch=>Sketch!=null),"Missing committed flange sketch");
            Stage="create_definition";
            var RawDefinition=Document.FeatureManager.CreateDefinition(EdgeFlangeDefinition);
            Check(RawDefinition!=null,"CreateDefinition(swFmEdgeFlange) returned null");
            Stage="definition_interface";
            var Definition=RawDefinition as IEdgeFlangeFeatureData;
            Check(Definition!=null,"CreateDefinition(swFmEdgeFlange) returned "+RawDefinition.GetType().FullName+" without IEdgeFlangeFeatureData");
            Stage="add_edges";
            int EdgeError=Definition.AddEdges(FlangeEdges,Sketches);
            Check(EdgeError==(int)swEdgeFlangeError_e.swEdgeFlangeError_NoError,
                "AddEdges failed with swEdgeFlangeError_e="+EdgeError+" ("+(swEdgeFlangeError_e)EdgeError+") edges="+FlangeEdges.Length+" sketches="+Sketches.Length);
            Stage="definition_setters";
            Definition.BendAngle=Math.PI/2; Definition.UseDefaultBendRadius=true;
            Definition.OffsetType=BlindFlangeOffset; Definition.OffsetDistance=.010; Definition.OffsetDimType=FlangeLengthOrigin; Definition.PositionType=FlangePosition;
            Definition.UsePositionOffset=false; Definition.UseDefaultBendAllowance=true; Definition.UseDefaultBendRelief=true;
            Stage="create_feature";
            object RawResult=Document.FeatureManager.CreateFeature(Definition);
            Check(RawResult!=null,"CreateFeature returned null");
            Stage="feature_interface";
            Result=RawResult as IFeature;
            Check(Result!=null,"CreateFeature returned "+RawResult.GetType().FullName+" without IFeature");
            Stage="feature_type";
            string Type=Result.GetTypeName2();
            Check(Type=="EdgeFlange","CreateFeature returned feature type "+Type);
            Stage="result_definition";
            object RawResultDefinition=Result.GetDefinition();
            Check(RawResultDefinition is IEdgeFlangeFeatureData,"EdgeFlange definition interface differs: "+(RawResultDefinition==null?"null":RawResultDefinition.GetType().FullName));
            Stage="name_and_clear";
            Result.Name="EdgeFlangeFeature"; Document.ClearSelection2(true);
            Stage="rebuild";
            Rebuild(Document);
            Stage="error_readback";
            try {
                bool Warning=false; int Error=Result.GetErrorCode2(out Warning);
                ProgramCall("IFeature.GetErrorCode2","edge flange after rebuild",Error,Warning);
            } catch(Exception Diagnostic) {
                ProgramCall("IFeature.GetErrorCode2","edge flange diagnostic unavailable",Diagnostic.GetType().FullName,Diagnostic.Message);
            }
        } catch(Exception Failure) {
            string State="unavailable";
            if(Result!=null) {
                try { bool Warning=false; int Error=Result.GetErrorCode2(out Warning); State=Json.Serialize(Row("error_code",Error,"warning",Warning)); }
                catch(Exception Diagnostic) { State=Diagnostic.GetType().FullName+": "+Diagnostic.Message; }
            }
            throw new InvalidOperationException("Edge flange phase="+Stage+" call="+Call+" feature_error="+State,Failure);
        }
    }
    static IEdge ResolveFlangeEdge(IModelDoc2 Document,byte[] Reference)
    {
        int Status;
        var Edge=Document.Extension.GetObjectByPersistReference3(Reference,out Status) as IEdge;
        Check(Status==(int)swPersistReferencedObjectStates_e.swPersistReferencedObject_Ok && Edge!=null,
            "Resolve flange edge failed with swPersistReferencedObjectStates_e="+Status);
        return Edge;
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
            int OffsetType=Data.OffsetType;
            Check(OffsetType==BlindFlangeOffset,"Edge flange end condition differs from blind: "+OffsetType);
            Reading["edge_flange"]=Row("offset_type",OffsetType,"angle_rad",Data.BendAngle,"length_m",Data.OffsetDistance,"length_type",Data.OffsetDimType,
                "position_type",Data.PositionType,"default_radius",Data.UseDefaultBendRadius,"radius_m",Data.BendRadius,
                "default_allowance",Data.UseDefaultBendAllowance,"default_relief",Data.UseDefaultBendRelief,"edge_count",Data.GetEdgeCount(),
                "edges",Edges.Select(Edge=>Row("endpoints_mm",FilletEndpoints(Edge).Select(Point=>Point.Select(Value=>Value*1000).ToArray()).ToArray(),
                    "body_equality",app.IsSame(Edge.GetBody(),SeedBody))).ToArray(),"cylinders",Cylinders.ToArray());
        } finally { Data.ReleaseSelectionAccess(); }
        return Reading;
    }
}
