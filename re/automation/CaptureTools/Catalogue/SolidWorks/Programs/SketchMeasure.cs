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
    static T SketchInterface<T>(object Value) where T:class
    {
        var Result=Value as T;
        if(Result==null) throw new InvalidOperationException("Missing native sketch interface "+typeof(T).Name);
        return Result;
    }

    static T OptionalSketchInterface<T>(object Value) where T:class
    {
        return Value as T;
    }

    static Dictionary<string,object> SymmetricToleranceReading(IDimensionTolerance Tolerance)
    {
        if(Tolerance==null || Tolerance.Type!=(int)swTolType_e.swTolSYMMETRIC) return null;
        double Minimum,Maximum;
        int MinStatus=Tolerance.GetMinValue2(out Minimum), MaxStatus=Tolerance.GetMaxValue2(out Maximum);
        double Magnitude=MaxStatus==0 && (MinStatus==1 || MinStatus==0 && Math.Abs(Minimum+Maximum)<1e-12)
            ?Maximum:double.NaN;
        return Row("type",Tolerance.Type,"minimum_m",Minimum,"maximum_m",Maximum,
            "minimum_status",MinStatus,"maximum_status",MaxStatus,"symmetric_magnitude_m",double.IsNaN(Magnitude)?null:(object)Magnitude);
    }

    static double[] SketchArcMidpoint(ISketchSegment Segment,ISketchArc Arc)
    {
        var Centre=Arc.IGetCenterPoint2(); var Start=Arc.IGetStartPoint2();
        int Direction=Arc.GetRotationDir(); Check(Direction==1 || Direction==-1,"Invalid sketch arc direction");
        double Angle=Math.Atan2(Start.Y-Centre.Y,Start.X-Centre.X)+Direction*Segment.GetLength()/(2*Arc.GetRadius());
        return new[]{Centre.X+Arc.GetRadius()*Math.Cos(Angle),Centre.Y+Arc.GetRadius()*Math.Sin(Angle),Centre.Z};
    }

    sealed class UnsupportedParabolaEvaluationLayout : Exception
    {
        public UnsupportedParabolaEvaluationLayout(string Detail):base(Detail) { }
    }

    static double[] ParabolaEvaluation(ICurve Curve,double Parameter)
    {
        object Raw=Curve.Evaluate2(Parameter,2);
        var Values=Raw as double[];
        if(Values==null || Values.Length!=10)
            throw new UnsupportedParabolaEvaluationLayout("ICurve.Evaluate2 layout at parameter "
                +Parameter.ToString("R",System.Globalization.CultureInfo.InvariantCulture)+": expected double[10], received "
                +(Raw==null?"null":Raw.GetType().FullName+(Values==null?"":" length "+Values.Length)));
        return CheckedCurveEvaluation(Values,2);
    }

    static Dictionary<string,object> ParabolaLengthEvidence(ICurve Curve,double[] StartPoint,double[] EndPoint)
    {
        try { return ParabolaLengthEvidenceCore(Curve,StartPoint,EndPoint); }
        catch(UnsupportedParabolaEvaluationLayout Error) {
            return Row("status","unavailable","reason","unsupported curve evaluation layout","detail",Error.Message);
        }
    }

    static Dictionary<string,object> ParabolaLengthEvidenceCore(ICurve Curve,double[] StartPoint,double[] EndPoint)
    {
        double Start,End;
        bool Closed,Periodic;
        if(!Curve.GetEndParams(out Start,out End,out Closed,out Periodic) || Closed || Periodic ||
           !CurveFinite(Start) || !CurveFinite(End) || !CurveFinite(End-Start) || End<=Start)
            return Row("status","unavailable","reason","no finite open interval");
        var First=ParabolaEvaluation(Curve,Start);
        var Last=ParabolaEvaluation(Curve,End);
        Func<double[],double[],bool> Same=(A,B)=>Math.Sqrt(Enumerable.Range(0,3).Sum(I=>(A[I]-B[I])*(A[I]-B[I])))<=1e-10;
        if(Same(StartPoint,EndPoint)) return Row("status","unavailable","reason","coincident segment endpoints");
        var Domain=new[]{Start,End};
        var Endpoints=new[]{First.Take(3).ToArray(),Last.Take(3).ToArray()};
        string Method="curve_domain";
        if(!(Same(First,StartPoint) && Same(Last,EndPoint) || Same(First,EndPoint) && Same(Last,StartPoint))) {
            var Parameters=new List<double>();
            foreach(var Point in new[]{StartPoint,EndPoint}) {
                var Closest=Curve.GetClosestPointOn(Point[0],Point[1],Point[2]) as double[];
                if(Closest==null || Closest.Length!=5 || !Same(Closest,Point) || !CurveFinite(Closest[3])
                    || Closest[3]<Start || Closest[3]>End
                    || !Same(ParabolaEvaluation(Curve,Closest[3]),Point))
                    return Row("status","unavailable","reason","segment parameter not verified",
                        "curve_endpoints_m",Endpoints,"curve_interval",Domain);
                Parameters.Add(Closest[3]);
            }
            Start=Parameters.Min(); End=Parameters.Max();
            if(End<=Start) return Row("status","unavailable","reason","collapsed segment interval");
            Method="verified_segment_endpoints";
        }
        var Nodes=new[]{0.1834346424956498,0.5255324099163290,0.7966664774136267,0.9602898564975363};
        var Weights=new[]{0.3626837833783620,0.3137066458778873,0.2223810344533745,0.1012285362903763};
        var Samples=new List<object>();
        var Lengths=new List<double>();
        foreach(int Panels in new[]{2,4}) {
            double Half=(End-Start)/(2*Panels),Length=0;
            for(int Panel=0;Panel<Panels;Panel++)
                for(int I=0;I<Nodes.Length;I++)
                    foreach(int Sign in new[]{-1,1}) {
                        double T=Start+Half*(2*Panel+1+Sign*Nodes[I]);
                        if(!(T>Start && T<End)) return Row("status","unavailable","reason","collapsed parameter interval");
                        var Value=ParabolaEvaluation(Curve,T);
                        var Derivative=Value.Skip(3).Take(3).ToArray();
                        double Speed=Math.Sqrt(Derivative.Sum(X=>X*X));
                        if(!CurveFinite(Speed) || Speed<=0) return Row("status","unavailable","reason","invalid curve speed");
                        Length+=Half*Weights[I]*Speed;
                        Samples.Add(Row("parameter",T,"point_m",Value.Take(3).ToArray(),
                            "derivative_m",Derivative,"weight",Half*Weights[I],"panels",Panels));
                    }
            if(!CurveFinite(Length*1000) || Length<=0) return Row("status","unavailable","reason","invalid integral");
            Lengths.Add(Length*1000);
        }
        return Row("status","diagnostic","interval",new[]{Start,End},"samples",Samples,
            "interval_source",Method,"curve_interval",Domain,"curve_endpoints_m",Endpoints,
            "two_panel_mm",Lengths[0],"four_panel_mm",Lengths[1],"difference_mm",Math.Abs(Lengths[1]-Lengths[0]));
    }

    static object[] SketchDimensionReports(IFeature Feature)
    {
        var Rows=new List<object>();
        for(object Item=Feature.GetFirstDisplayDimension();Item!=null;Item=Feature.GetNextDisplayDimension(Item)) {
            var Display=(IDisplayDimension)Item; var Dimension=Display.GetDimension2(0) as IDimension;
            if(Dimension==null || Dimension.FullName.Split('@').Skip(1).FirstOrDefault()!=Feature.Name) continue;
            var Annotation=Display.GetAnnotation() as IAnnotation;
            Check(Annotation!=null && !Annotation.IsDangling(),"Sketch dimension annotation missing or dangling");
            var Attached=Array(Annotation.GetAttachedEntities3());
            Check(Annotation.GetAttachedEntityCount3()==Attached.Length,"Sketch dimension attachment count differs");
            var Data=Row("name",Dimension.Name,"full_name",Dimension.FullName,"driven_state",Dimension.DrivenState,
                "system_value",Dimension.SystemValue,"dimension_type",Display.Type2,
                "attachments",Attached.Select(DescribeEntity).ToArray(),"is_linked",Display.IsLinked,
                "linked_text",Display.IsLinked?Display.GetLinkedText():null);
            var Tolerance=SymmetricToleranceReading(Dimension.Tolerance);
            if(Tolerance!=null) Data["tolerance"]=Tolerance;
            Rows.Add(Data);
        }
        return Rows.ToArray();
    }

    Dictionary<string,object> SketchMeasure(IModelDoc2 Document,string Label,Dictionary<string,object> Program)
    {
        var Reading=Measure(Document,Label,false);
        Reading["surface_body_count"]=Array(SketchInterface<IPartDoc>(Document).GetBodies2(1,false)).Length;
        var Tree=new List<object>(); var Sketches=new List<object>();
        foreach(var Feature in Features(Document)) {
            bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            Tree.Add(Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),
                "error_code",Error,"warning",Warning,"parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray(),
                "dimensions",SketchDimensionReports(Feature)));
            if(Feature.GetTypeName2()!="ProfileFeature" && Feature.GetTypeName2()!="3DProfileFeature") continue;
            var Sketch=SketchInterface<ISketch>(Feature.GetSpecificFeature2());
            var Inverse=Sketch.Is3D()?null:Sketch.ModelToSketchTransform.IInverse();
            var Entities=new List<object>();
            foreach(var Segment in Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>()) {
                var Line=OptionalSketchInterface<ISketchLine>(Segment); var Arc=OptionalSketchInterface<ISketchArc>(Segment);
                var Ellipse=OptionalSketchInterface<ISketchEllipse>(Segment); var Parabola=OptionalSketchInterface<ISketchParabola>(Segment);
                var Spline=OptionalSketchInterface<ISketchSpline>(Segment);
                Check(Line!=null || Arc!=null || Ellipse!=null || Parabola!=null || Spline!=null,"Unexpected native sketch entity type");
                var Entity=Row("kind",Line!=null?"line":Arc!=null?(Arc.IsCircle()!=0?"circle":"arc"):Ellipse!=null?"ellipse":Parabola!=null?"parabola":"spline","id",Segment.GetID(),
                    "type",Segment.GetType(),"construction",Segment.ConstructionGeometry,"length_mm",Segment.GetLength()*1000);
                if(Line!=null) {
                    Entity["start_mm"]=RelationPosition(Sketch,V(Line.IGetStartPoint2()));
                    Entity["end_mm"]=RelationPosition(Sketch,V(Line.IGetEndPoint2()));
                    Entity["start_id"]=Line.IGetStartPoint2().GetID(); Entity["end_id"]=Line.IGetEndPoint2().GetID();
                } else if(Ellipse!=null) {
                    var Center=Ellipse.IGetCenterPoint2(); var Major=Ellipse.IGetMajorPoint2(); var Minor=Ellipse.IGetMinorPoint2();
                    Entity["center_mm"]=Scale(Transform(V(Center),Inverse),1000);
                    Entity["major_mm"]=Scale(Transform(V(Major),Inverse),1000);
                    Entity["minor_mm"]=Scale(Transform(V(Minor),Inverse),1000);
                    var Start=Ellipse.IGetStartPoint2(); var End=Ellipse.IGetEndPoint2();
                    if(Start!=null && End!=null) {
                        Entity["start_mm"]=Scale(Transform(V(Start),Inverse),1000);
                        Entity["end_mm"]=Scale(Transform(V(End),Inverse),1000);
                        Entity["center_id"]=Center.GetID(); Entity["major_id"]=Major.GetID(); Entity["minor_id"]=Minor.GetID();
                        Entity["start_id"]=Start.GetID(); Entity["end_id"]=End.GetID();
                    }
                } else if(Parabola!=null) {
                    Entity["apex_mm"]=Scale(Transform(V(Parabola.IGetApexPoint2()),Inverse),1000);
                    Entity["focus_mm"]=Scale(Transform(V(Parabola.IGetFocalPoint2()),Inverse),1000);
                    var Start=V(Parabola.IGetStartPoint2()); var End=V(Parabola.IGetEndPoint2());
                    Entity["start_mm"]=Scale(Transform(Start,Inverse),1000);
                    Entity["end_mm"]=Scale(Transform(End,Inverse),1000);
                    Entity["length_diagnostic"]=ParabolaLengthEvidence(SketchInterface<ICurve>(Segment.GetCurve()),Start,End);
                } else if(Spline!=null) {
                    var Points=Array(Spline.GetPoints2()).Cast<ISketchPoint>().ToArray();
                    Check(Points.Length==Spline.GetPointCount(),"Spline point count differs");
                    var Curve=SketchInterface<ICurve>(Segment.GetCurve());
                    Entity["fit_points_mm"]=Points.Select(Point=>RelationPosition(Sketch,V(Point))).ToArray();
                    Entity["closest_points_mm"]=Points.Select(Point=> {
                        var P=V(Point); var Closest=(double[])Curve.GetClosestPointOn(P[0],P[1],P[2]);
                        Check(Closest!=null && Closest.Length>=3,"Spline closest-point evaluation failed");
                        return RelationPosition(Sketch,Closest.Take(3).ToArray());
                    }).ToArray();
                } else {
                    Entity["center_mm"]=Scale(Transform(V(Arc.IGetCenterPoint2()),Inverse),1000);
                    Entity["radius_mm"]=Arc.GetRadius()*1000;
                    if(Arc.IsCircle()==0) {
                        Entity["start_mm"]=Scale(Transform(V(Arc.IGetStartPoint2()),Inverse),1000);
                        Entity["end_mm"]=Scale(Transform(V(Arc.IGetEndPoint2()),Inverse),1000);
                        Entity["start_id"]=Arc.IGetStartPoint2().GetID(); Entity["end_id"]=Arc.IGetEndPoint2().GetID();
                        Entity["midpoint_mm"]=Scale(Transform(SketchArcMidpoint(Segment,Arc),Inverse),1000);
                    }
                }
                Entities.Add(Entity);
            }
            int SupportType=0; var Support=Sketch.Is3D()?null:OptionalSketchInterface<IFeature>(Sketch.GetReferenceEntity(ref SupportType));
            int Regions=Sketch.Is3D()?0:Sketch.GetSketchRegionCount(); object Area=null;
            if(Regions>0) {
                Document.ClearSelection2(true); Check(Feature.Select2(false,0),"Select closed sketch for section measurement");
                var Section=Document.Extension.GetSectionProperties2(new object[]{Feature}) as double[];
                if(Section==null || Section.Length<2 || !Section[0].Equals(0.0))
                    throw new InvalidOperationException("Native closed sketch section measurement failed: regions="+Regions
                        +" values="+(Section==null?"null":Section.Length.ToString())
                        +" status="+(Section==null || Section.Length==0?"absent":Section[0].ToString("R",System.Globalization.CultureInfo.InvariantCulture)));
                Area=Section[1]*1e6; Document.ClearSelection2(true);
            }
            string Recipe=TextValue(MapValue(Program["profile"]),"recipe");
            var SketchRow=Row("name",Feature.Name,"support_type",SupportType,"support_name",Support==null?null:Support.Name,
                "support_face_owner",Sketch.Is3D()?null:SketchFaceOwner(Sketch),
                "support_face_identity",Sketch.Is3D()?null:SketchFaceIdentity(Document,Sketch),
                "is_3d",Sketch.Is3D(),"model_to_sketch_transform",Sketch.Is3D()?null:Sketch.ModelToSketchTransform.ArrayData,"constraint_status",Sketch.GetConstrainedStatus(),
                "fully_defined",Sketch.GetConstrainedStatus()==3,"region_count",Regions,"section_area_mm2",Area,"entities",Entities,
                "points_mm",Array(Sketch.GetSketchPoints2()).Cast<ISketchPoint>().Select(Point=>RelationPosition(Sketch,V(Point))).ToArray(),
                "point_records",Array(Sketch.GetSketchPoints2()).Cast<ISketchPoint>().Select(Point=>Row("id",Point.GetID(),"position_mm",RelationPosition(Sketch,V(Point)))).ToArray(),
                "relations",Array(Sketch.RelationManager.GetRelations(0)).Cast<ISketchRelation>().Select(Relation=> {
                    var Type=Relation.GetRelationType(); var Types=Relation.GetEntitiesType(); var Current=Relation.GetEntities();
                    var Result=Row("type",Type,"entity_types",Types,"entities",Array(Current).Select(DescribeEntity).ToArray());
                    if(Recipe=="sk-linear-pattern" || Recipe=="sk-circular-pattern")
                        Result["owner_observations"]=RelationOwnerObservations(Document,Relation,Current);
                    return Result;
                }).ToArray());
            if(Recipe=="sk-path") {
                var Paths=Array(Sketch.GetSketchPaths()).Cast<ISketchPath>().ToArray();
                Check(Paths.Length==Sketch.GetSketchPathCount(),"Sketch path count differs");
                SketchRow["paths"]=Paths.Select(PathValue=>Row("member_count",PathValue.GetSketchSegmentCount(),
                    "member_ids",Array(PathValue.GetSketchSegments()).Cast<ISketchSegment>().Select(Segment=>Segment.GetID()).ToArray())).ToArray();
            }
            Sketches.Add(SketchRow);
        }
        Reading["feature_tree"]=Tree; Reading["sketches"]=Sketches;
        var Owner=Features(Document).Single(Feature=>Feature.Name=="RecipeProfile");
        var Bindings=new Dictionary<string,object>();
        foreach(var Binding in MapValue(Program["bindings"])) {
            var Driver=SketchDriver(Owner,Program,Binding.Key);
            Bindings[Binding.Key]=Row("owner",Owner.Name,"field",TextValue(MapValue(Binding.Value),"field"),
                "name",Driver.Name,"full_name",Driver.FullName,"driven_state",Driver.DrivenState,"value",Driver.SystemValue*(Binding.Key.EndsWith("_deg")?180/Math.PI:1000));
        }
        Reading["parameter_bindings"]=Bindings;
        return Reading;
    }
}
