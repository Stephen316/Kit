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
    static bool IsRevolveSurfaceProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && TextValue(MapValue(Value),"kind")=="revolve_surface";
    }
    static void CheckRevolveSurfaceCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        Check(TextValue(Case,"recipe")=="revolve-surface" && MapValue(Case["parameters"]).Count==0 && Options.Count==4
            && TextValue(Options,"basis")=="XY" && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline"
            && Program.Keys.OrderBy(Key=>Key).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"})
            && Program["schema"] is int && (int)Program["schema"]==1 && Program["seed"]==null
            && TextValue(Program,"recipe_sha256")=="60fcafbc291baaf34831b1e5985ebdbf4ea3406f36e8fec228182c382c0edbb5"
            && Profile.Count==3 && TextValue(Profile,"kind")=="radial_line" && NumberValue(Profile,"radius_mm")==10 && NumberValue(Profile,"height_mm")==10
            && Op.Count==4 && TextValue(Op,"kind")=="revolve_surface" && NumberValue(Op,"angle_deg")==360
            && TextValue(Op,"effect")=="none" && TextValue(Op,"feature_name")=="RevolvedSurfaceFeature"
            && MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0,"Invalid revolved surface contract");
    }
    void RevolveSurfaceBuild(IModelDoc2 Document)
    {
        var Sketch=BeginSketch(Document,"XZ",null);
        var Start=Transform(new[]{.010,0.0,0.0},Sketch.ModelToSketchTransform); var End=Transform(new[]{.010,0.0,.010},Sketch.ModelToSketchTransform);
        var AxisStart=Transform(new[]{0.0,0.0,0.0},Sketch.ModelToSketchTransform); var AxisEnd=Transform(new[]{0.0,0.0,.010},Sketch.ModelToSketchTransform);
        var Segment=Document.SketchManager.CreateLine(Start[0],Start[1],0,End[0],End[1],0);
        var Axis=Document.SketchManager.CreateCenterLine(AxisStart[0],AxisStart[1],0,AxisEnd[0],AxisEnd[1],0);
        Check(Segment!=null && Axis!=null,"Create revolved surface profile and axis"); SketchRelation(Document,"sgFIXED",Segment); SketchRelation(Document,"sgFIXED",Axis);
        var Profile=EndSketch(Document,Sketch,"SurfaceProfile"); Document.ClearSelection2(true);
        Check(Profile.Select2(false,0),"Select exact surface revolution profile and axis");
        var Added=Document.FeatureManager.InsertRevolvedRefSurface(2*Math.PI,false,0,0);
        Check(Added!=null && Added.GetTypeName2()=="RevolvRefSurf" && Added.GetDefinition() is ISurfRevolveFeatureData,"Create typed revolved surface");
        Added.Name="RevolvedSurfaceFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }
    Dictionary<string,object> RevolveSurfaceMeasure(IModelDoc2 Document,string Label)
    {
        var Reading=Measure(Document,Label,false); var Part=NativeCast<IPartDoc>(Document);
        var Solids=Array(Part.GetBodies2(0,false)); var Surfaces=Array(Part.GetBodies2(1,false)).Cast<IBody2>().ToArray();
        Check(Solids.Length==0 && Surfaces.Length==1,"Surface revolution requires one sheet body"); Reading["surface_body_count"]=1;
        var Body=Surfaces[0]; var Faces=Array(Body.GetFaces()).Cast<IFace2>().ToArray(); var Edges=Array(Body.GetEdges()).Cast<IEdge>().ToArray();
        Check(Faces.Length==1,"Revolved surface face count differs"); var Face=Faces[0]; var Cylinder=NativeCast<ISurface>(Face.GetSurface());
        Check(Cylinder.IsCylinder(),"Revolved surface face must be cylindrical"); var Params=(double[])Cylinder.CylinderParams; Check(Params!=null && Params.Length>=7,"Cylinder parameters missing");
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Profile=Tree.Single(Feature=>Feature.Name=="SurfaceProfile"); var Sketch=NativeCast<ISketch>(Profile.GetSpecificFeature2());
        var Owner=Tree.Single(Feature=>Feature.Name=="RevolvedSurfaceFeature");
        Reading["surface"]=Row("bounds_mm",MirrorBounds(Body),"face_count",Faces.Length,"area_mm2",Face.GetArea()*1e6,
            "axis_point_mm",Params.Take(3).Select(Value=>Value*1000).ToArray(),"axis_direction",Params.Skip(3).Take(3).ToArray(),"radius_mm",Params[6]*1000,
            "face_owner_equality",app.IsSame(Face.GetFeature(),Owner),
            "circles",Edges.Select(Edge=>new { Edge,Curve=NativeCast<ICurve>(Edge.GetCurve()) }).Where(Item=>Item.Curve.IsCircle()).Select(Item=> {
                var Circle=(double[])Item.Curve.CircleParams; Check(Circle!=null && Circle.Length>=7,"Circle parameters missing");
                return Row("center_mm",Circle.Take(3).Select(Value=>Value*1000).ToArray(),"axis",Circle.Skip(3).Take(3).ToArray(),"radius_mm",Circle[6]*1000,"coedge_count",Array(Item.Edge.GetCoEdges()).Length);
            }).ToArray(),
            "profile",Row("fully_defined",Sketch.GetConstrainedStatus()==3,"entities",Array(Sketch.GetSketchSegments()).Select(RelationEntity).ToArray()));
        var Data=Owner.GetDefinition() as ISurfRevolveFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access surface revolution definition");
        try { Reading["surface_revolution"]=Row("angle_rad",Data.GetRevolutionAngle(true),"type",Data.Type,"reverse",Data.ReverseDirection); }
        finally { Data.ReleaseSelectionAccess(); }
        return Reading;
    }
}
