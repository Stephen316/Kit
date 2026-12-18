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
    static bool IsExtrudeSurfaceProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="extrude_surface";
    }
    static void CheckExtrudeSurfaceCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        Check(TextValue(Case,"recipe")=="extrude-surface" && MapValue(Case["parameters"]).Count==0 && Options.Count==4
            && TextValue(Options,"basis")=="XY" && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline"
            && Program.Keys.OrderBy(Key=>Key).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"})
            && Program["schema"] is int && (int)Program["schema"]==1 && Program["seed"]==null
            && TextValue(Program,"recipe_sha256")=="9cd7fbe98369ebd0a8635b226509a0d11fdb386eee11ed1628b7493d0962d020"
            && Profile.Count==2 && TextValue(Profile,"kind")=="open_line" && NumberValue(Profile,"length_mm")==40
            && Op.Count==4 && TextValue(Op,"kind")=="extrude_surface" && NumberValue(Op,"depth_mm")==10
            && TextValue(Op,"effect")=="none" && TextValue(Op,"feature_name")=="ExtrudedSurfaceFeature"
            && MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0,"Invalid extruded surface contract");
    }
    void ExtrudeSurfaceBuild(IModelDoc2 Document)
    {
        var Sketch=BeginSketch(Document,"XY",null); var Start=Transform(new[]{0.0,0.0,0.0},Sketch.ModelToSketchTransform);
        var End=Transform(new[]{.040,0.0,0.0},Sketch.ModelToSketchTransform);
        var Segment=Document.SketchManager.CreateLine(Start[0],Start[1],0,End[0],End[1],0);
        Check(Segment!=null,"Create surface extrusion profile line"); SketchRelation(Document,"sgFIXED",Segment);
        var Profile=EndSketch(Document,Sketch,"SurfaceProfile"); bool Flip=IsFrameFlip(Sketch,"XY");
        var Before=new HashSet<string>(Features(Document).Select(Item=>Item.Name)); Document.ClearSelection2(true);
        Check(Profile.Select2(false,0),"Select exact open surface profile");
        Document.FeatureManager.FeatureExtruRefSurface3(true,Flip,0,0,0,0,.010,0,false,false,false,false,0,0,false,false,false,false,false,false,false,false);
        Rebuild(Document);
        var Added=Features(Document).Where(Item=>!Before.Contains(Item.Name) && Item.GetTypeName2()=="ExtruRefSurface").ToArray();
        Check(Added.Length==1 && Added[0].GetDefinition() is ISurfExtrudeFeatureData,"Find unique typed surface extrusion");
        Added[0].Name="ExtrudedSurfaceFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }
    Dictionary<string,object> ExtrudeSurfaceMeasure(IModelDoc2 Document,string Label)
    {
        var Reading=Measure(Document,Label,false); var Part=NativeCast<IPartDoc>(Document);
        var Solids=Array(Part.GetBodies2(0,false)); var Surfaces=Array(Part.GetBodies2(1,false)).Cast<IBody2>().ToArray();
        Check(Solids.Length==0 && Surfaces.Length==1,"Surface extrusion requires one sheet body"); Reading["surface_body_count"]=1;
        var Body=Surfaces[0]; var Faces=Array(Body.GetFaces()).Cast<IFace2>().ToArray(); var Edges=Array(Body.GetEdges()).Cast<IEdge>().ToArray();
        Check(Faces.Length==1 && Edges.All(Edge=>FilletEndpoints(Edge)!=null),"Surface extrusion topology differs");
        var Face=Faces[0]; var Plane=NativeCast<ISurface>(Face.GetSurface()); Check(Plane.IsPlane(),"Extruded surface face must be planar");
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Profile=Tree.Single(Feature=>Feature.Name=="SurfaceProfile"); var Sketch=NativeCast<ISketch>(Profile.GetSpecificFeature2());
        var Owner=Tree.Single(Feature=>Feature.Name=="ExtrudedSurfaceFeature");
        Reading["surface"]=Row("bounds_mm",MirrorBounds(Body),"face_count",Faces.Length,"edge_count",Edges.Length,"area_mm2",Face.GetArea()*1e6,
            "normal",Face.Normal,"plane_params_m",Plane.PlaneParams,"face_owner_equality",app.IsSame(Face.GetFeature(),Owner),
            "edges",Edges.Select(Edge=>Row("endpoints_mm",FilletEndpoints(Edge).Select(Point=>Point.Select(Value=>Value*1000).ToArray()).ToArray(),"coedge_count",Array(Edge.GetCoEdges()).Length)).ToArray(),
            "profile",Row("fully_defined",Sketch.GetConstrainedStatus()==3,"entities",Array(Sketch.GetSketchSegments()).Select(RelationEntity).ToArray(),"frame_flip",IsFrameFlip(Sketch,"XY")));
        var Data=Owner.GetDefinition() as ISurfExtrudeFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access surface extrusion definition");
        try { Reading["surface_extrusion"]=Row("depth_m",Data.GetDepth(true),"end_condition",Data.GetEndCondition(true),"reverse",Data.ReverseDirection,
            "both_directions",Data.BothDirections,"draft1",Data.D1DraftOn,"draft2",Data.D2DraftOn,"cap1",Data.D1CapEnd,"cap2",Data.D2CapEnd); }
        finally { Data.ReleaseSelectionAccess(); }
        return Reading;
    }
}
