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
    double[] RelationPosition(ISketch Sketch,double[] Point)
    {
        return Scale(Sketch.Is3D()?Point:Transform(Point,Sketch.ModelToSketchTransform.IInverse()),1000);
    }
    object RelationEntity(object Value)
    {
        var Segment=NativeAs<ISketchSegment>(Value); var Point=NativeAs<ISketchPoint>(Value); var Face=NativeAs<IFace2>(Value);
        if(Point!=null) {
            var Sketch=NativeCast<ISketch>(Point.GetSketch());
            return Row("kind","point","id",Point.GetID(),"owner",Sketch==null?"Origin":NativeCast<IFeature>(Sketch).Name,"position_mm",Sketch==null?Scale(V(Point),1000):RelationPosition(Sketch,V(Point)));
        }
        if(Face!=null) return Row("kind","face","normal",Face.Normal,"vertices_mm",Array(Face.GetEdges()).Cast<IEdge>().SelectMany(Edge=>new[]{Edge.GetStartVertex(),Edge.GetEndVertex()}).Cast<IVertex>().Select(Vertex=>Scale((double[])Vertex.GetPoint(),1000)).ToArray());
        Check(Segment!=null,"Unexpected native relation operand: "+(Value==null?"null":Value.GetType().FullName));
        var Owner=NativeCast<ISketch>(Segment.GetSketch()); var Line=NativeAs<ISketchLine>(Segment); var Arc=NativeAs<ISketchArc>(Segment);
        var Entity=Row("kind",Line!=null?"line":Arc!=null?(Arc.IsCircle()!=0?"circle":"arc"):"spline",
            "id",Segment.GetID(),"owner",NativeCast<IFeature>(Owner).Name,"construction",Segment.ConstructionGeometry,"length_mm",Segment.GetLength()*1000);
        if(Line!=null) {
            Entity["start_mm"]=RelationPosition(Owner,V(Line.IGetStartPoint2())); Entity["end_mm"]=RelationPosition(Owner,V(Line.IGetEndPoint2()));
        } else if(Arc!=null) {
            Entity["center_mm"]=RelationPosition(Owner,V(Arc.IGetCenterPoint2())); Entity["radius_mm"]=Arc.GetRadius()*1000;
            if(Arc.IsCircle()==0) {
                Entity["start_mm"]=RelationPosition(Owner,V(Arc.IGetStartPoint2())); Entity["end_mm"]=RelationPosition(Owner,V(Arc.IGetEndPoint2()));
            }
        } else {
            Check(Segment is ISketchSpline,"Unexpected relation curve type");
            var Curve=NativeCast<ICurve>(Segment.GetCurve()); double Start,End; bool Closed,Periodic;
            Check(Curve.GetEndParams(out Start,out End,out Closed,out Periodic) && !Closed && !Periodic,"Curvature spline must be open");
            Entity["ends"]=new[]{Start,End}.Select(Parameter=> {
                var Values=(double[])Curve.Evaluate2(Parameter,2);
                if(Values==null) throw new InvalidOperationException("Missing spline derivatives");
                Check(Values.Length==9 && Values.All(Number=>!double.IsNaN(Number) && !double.IsInfinity(Number)),
                    "Invalid spline derivative evaluation: length="+Values.Length+", nonfinite_indices="+
                    string.Join(",",Values.Select((Number,Index)=>new{Number,Index}).Where(Item=>double.IsNaN(Item.Number) || double.IsInfinity(Item.Number)).Select(Item=>Item.Index)));
                var Tangent=Values.Skip(3).Take(3).ToArray(); var Second=Values.Skip(6).Take(3).ToArray();
                var Cross=new[]{Tangent[1]*Second[2]-Tangent[2]*Second[1],Tangent[2]*Second[0]-Tangent[0]*Second[2],Tangent[0]*Second[1]-Tangent[1]*Second[0]};
                double Speed=Math.Sqrt(Tangent.Sum(Number=>Number*Number)); Check(Speed>1e-12,"Degenerate spline tangent");
                return Row("position_mm",RelationPosition(Owner,Values.Take(3).ToArray()),"tangent_local",Tangent,
                    "curvature_per_mm",Math.Sqrt(Cross.Sum(Number=>Number*Number))/(Speed*Speed*Speed)*.001);
            }).ToArray();
        }
        return Entity;
    }
}
