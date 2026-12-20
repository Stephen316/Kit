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
    ISketchSegment[] CreateMeasuredSlot(ISketchManager Manager,ISketch Sketch,swSketchSlotCreationType_e Mode,double Width)
    {
        bool Three=Mode==swSketchSlotCreationType_e.swSketchSlotCreationType_3pointarc;
        bool ArcMode=Three || Mode==swSketchSlotCreationType_e.swSketchSlotCreationType_arc;
        bool CenterLine=Mode==swSketchSlotCreationType_e.swSketchSlotCreationType_center_line;
        const int LengthType=(int)swSketchSlotLengthType_e.swSketchSlotLengthType_CenterCenter;
        double X1=Three?-.020:0;
        double X2=ArcMode?.020:CenterLine?.015:.030, X3=0, Y3=ArcMode?.020:0;
        int Direction=Three?-1:1;
        string Call=ProgramCall("ISketchManager.CreateSketchSlot",Mode.ToString(),
            (int)Mode,LengthType,Width,X1,0,0,X2,0,0,X3,Y3,0,Direction,false);
        var Slot=Manager.CreateSketchSlot((int)Mode,LengthType,Width,X1,0,0,X2,0,0,X3,Y3,0,Direction,false);
        Check(Slot!=null,"Create sketch slot: "+Call);
        var Segments=Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>().ToArray();
        var Spine=Segments.Where(Segment=>Segment.ConstructionGeometry).ToArray();
        Check(Segments.Length==5 && Spine.Length==1,"Slot entity roster differs: "+Call);
        bool ExpectedType=Slot.CreationType==(int)Mode
            || CenterLine && Slot.CreationType==(int)swSketchSlotCreationType_e.swSketchSlotCreationType_line
            || Three && Slot.CreationType==(int)swSketchSlotCreationType_e.swSketchSlotCreationType_arc;
        Check(ExpectedType && Slot.LengthType==LengthType && Math.Abs(Slot.Width-Width)<1e-8,
            "Slot definition returned type "+Slot.CreationType+", length mode "+Slot.LengthType+", width "+Slot.Width+": "+Call);
        if(ArcMode) {
            var Arc=OptionalSketchInterface<ISketchArc>(Spine[0]);
            double Diagonal=.020/Math.Sqrt(2);
            var Start=new[]{Three?-.020:.020,0,0}; var End=new[]{Three?.020:0,Three?0:.020,0};
            Check(Arc!=null && ReferenceNear(V(Arc.IGetCenterPoint2()),new[]{0.0,0,0})
                && Math.Abs(Arc.GetRadius()-.020)<1e-8
                && ((ReferenceNear(V(Arc.IGetStartPoint2()),Start) && ReferenceNear(V(Arc.IGetEndPoint2()),End))
                    || (ReferenceNear(V(Arc.IGetStartPoint2()),End) && ReferenceNear(V(Arc.IGetEndPoint2()),Start)))
                && ReferenceNear(SketchArcMidpoint(Spine[0],Arc),Three?new[]{0.0,.020,0}:new[]{Diagonal,Diagonal,0}),
                "Slot spine center, endpoints or through-point differs: "+Call);
        }
        return Segments;
    }

    void SetSymmetricTolerance(IModelDoc2 Document,IDimension Dimension,double Magnitude)
    {
        const int Type=(int)swTolType_e.swTolSYMMETRIC;
        const int Scope=(int)swSetValueInConfiguration_e.swSetValue_InThisConfiguration;
        string Call=ProgramCall("IDimensionTolerance.SetValues2","current configuration, C# example empty names",
            Dimension.FullName,Document.ConfigurationManager.ActiveConfiguration.Name,Type,-Magnitude,Magnitude,Scope,"");
        var Tolerance=Dimension.Tolerance;
        Check(Tolerance!=null,"Missing dimension tolerance: "+Call);
        Tolerance.Type=Type;
        Check(Tolerance.Type==Type && Tolerance.SetValues2(-Magnitude,Magnitude,Scope,""),"Set symmetric tolerance: "+Call);
        var Reading=SymmetricToleranceReading(Dimension.Tolerance);
        Check(Reading!=null && Reading["symmetric_magnitude_m"] is double
            && Math.Abs((double)Reading["symmetric_magnitude_m"]-Magnitude)<1e-12,
            "Read symmetric tolerance "+Json.Serialize(Reading)+": "+Call);
    }

    static void SketchRelation(IModelDoc2 Document,string Kind,params object[] Entities)
    {
        Document.ClearSelection2(true);
        foreach(var Entity in Entities) {
            if(Entity is ISketchSegment) Select((ISketchSegment)Entity,true);
            else Select((ISketchPoint)Entity,true);
        }
        Document.SketchAddConstraints(Kind);
    }

    // inference would add relations that make held endpoints redundant, so lone held lines skip it
    static ISketchSegment ExactLine(IModelDoc2 Document,double X1,double Y1,double X2,double Y2)
    {
        bool Prior=Document.SketchManager.AddToDB;
        try { Document.SketchManager.AddToDB=true; return Document.SketchManager.CreateLine(X1,Y1,0,X2,Y2,0); }
        finally { Document.SketchManager.AddToDB=Prior; }
    }

    // a fixed relation on a lone line segment leaves its endpoints free, so each endpoint is held directly
    // a fixed relation on a segment leaves its defining points free, so every defining point is fixed, or anchored when it sits on the origin
    static void FixSegment(IModelDoc2 Document,object Segment)
    {
        var Line=OptionalSketchInterface<ISketchLine>(Segment); var Arc=OptionalSketchInterface<ISketchArc>(Segment);
        var Ellipse=OptionalSketchInterface<ISketchEllipse>(Segment); var Parabola=OptionalSketchInterface<ISketchParabola>(Segment);
        var Spline=OptionalSketchInterface<ISketchSpline>(Segment);
        var Points=Line!=null?new[]{Line.IGetStartPoint2(),Line.IGetEndPoint2()}
            :Arc!=null?new[]{Arc.IGetCenterPoint2(),Arc.IGetStartPoint2(),Arc.IGetEndPoint2()}
            :Ellipse!=null?new[]{Ellipse.IGetCenterPoint2(),Ellipse.IGetMajorPoint2(),Ellipse.IGetMinorPoint2(),Ellipse.IGetStartPoint2(),Ellipse.IGetEndPoint2()}
            :Parabola!=null?new[]{Parabola.IGetFocalPoint2(),Parabola.IGetApexPoint2(),Parabola.IGetStartPoint2(),Parabola.IGetEndPoint2()}
            :Spline!=null?Array(Spline.GetPoints2()).Cast<ISketchPoint>().ToArray():new ISketchPoint[0];
        Check(Points.Length>0,"Fix segment requires a known segment kind");
        var Fixed=new List<double[]>();
        var ConicPointIds=new HashSet<string>();
        foreach(var Point in Points.Where(Item=>Item!=null)) {
            var At=new[]{Point.X,Point.Y,Point.Z};
            if(Ellipse!=null || Parabola!=null) {
                if(!ConicPointIds.Add(string.Join(",",(int[])Point.GetID()))) continue;
            } else {
                if(Fixed.Any(Seen=>Seen.Zip(At,(A,B)=>Math.Abs(A-B)).All(Delta=>Delta<1e-12))) continue;
                Fixed.Add(At);
            }
            if(At.All(Value=>Math.Abs(Value)<1e-12)) SketchAnchor(Document,Point);
            else SketchRelation(Document,"sgFIXED",Point);
        }
    }

    static void SketchAnchor(IModelDoc2 Document,ISketchPoint Point)
    {
        Document.ClearSelection2(true); Origin(Document); Select(Point,true);
        Document.SketchAddConstraints("sgCOINCIDENT");
    }

    ISketchSegment SketchLine(IModelDoc2 Document,double X1,double Y1,double X2,double Y2,bool Construction=false)
    {
        var Segment=Document.SketchManager.CreateLine(X1*.001,Y1*.001,0,X2*.001,Y2*.001,0);
        Check(Segment!=null,"Create native recipe line");
        Segment.ConstructionGeometry=Construction;
        return Segment;
    }

    void SketchChain(IModelDoc2 Document,double[][] Points,bool Closed)
    {
        for(int Index=0;Index<Points.Length-(Closed?0:1);Index++) {
            var First=Points[Index]; var Second=Points[(Index+1)%Points.Length];
            var Segment=SketchLine(Document,First[0],First[1],Second[0],Second[1]);
            SketchRelation(Document,"sgFIXED",Segment);
        }
    }

    static ISketchSegment SketchPerimeter(ISketchManager Manager,double[] First,double[] Second,double[] Third)
    {
        double Denominator=2*(First[0]*(Second[1]-Third[1])+Second[0]*(Third[1]-First[1])+Third[0]*(First[1]-Second[1]));
        Check(Math.Abs(Denominator)>1e-12,"Perimeter circle points are collinear");
        double A=First[0]*First[0]+First[1]*First[1], B=Second[0]*Second[0]+Second[1]*Second[1], C=Third[0]*Third[0]+Third[1]*Third[1];
        double X=(A*(Second[1]-Third[1])+B*(Third[1]-First[1])+C*(First[1]-Second[1]))/Denominator;
        double Y=(A*(Third[0]-Second[0])+B*(First[0]-Third[0])+C*(Second[0]-First[0]))/Denominator;
        double Radius=Math.Sqrt((First[0]-X)*(First[0]-X)+(First[1]-Y)*(First[1]-Y));
        return Manager.CreateCircleByRadius(X*.001,Y*.001,0,Radius*.001);
    }

    void SketchBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        var Profile=MapValue(Program["profile"]);
        string Recipe=TextValue(Profile,"recipe"); var Params=MapValue(Profile["parameters"]);
        var Sketch=Recipe=="sketch-3d"?BeginRelation3D(Document):BeginSketch(Document,"XY",null);
        var Manager=Document.SketchManager;
        bool Previous=Manager.AddToDB;
        Manager.AddToDB=true;
        try {
            if(Recipe=="sketch-3d") {
                var First=Manager.CreateLine(0,0,0,.030,0,0);
                var Second=Manager.CreateLine(.030,0,0,.030,.020,.010);
                Check(First!=null && Second!=null,"Create 3D polyline");
                FixSegment(Document,First); FixSegment(Document,Second);
            } else if(Recipe=="spline") {
                var Curve=NativeCast<ISketchSegment>(Manager.CreateSpline(new[]{0.0,0.0,0.0,.010,.010,0.0,.020,0.0,0.0,.030,.010,0.0}));
                Check(Curve!=null,"Create interpolation spline"); SketchRelation(Document,"sgFIXED",Curve);
            } else if(Recipe=="sk-linear-pattern") {
                var Source=Manager.CreateCircleByRadius(.005,.005,0,.002);
                Check(Source!=null,"Create linear sketch pattern seed");
                SketchRelation(Document,"sgFIXED",Source);
                Manager.AddToDB=false; Document.ClearSelection2(true); Select(Source);
                Check(Manager.CreateLinearSketchStepAndRepeat(4,1,Millimetres(Params,"spacing_mm"),0,0,0,"",true,false,false,false,false),"Create linear sketch pattern");
            } else if(Recipe=="sketch-planar") {
                double Base=Millimetres(Params,"base_mm"), Height=Millimetres(Params,"height_mm");
                // inference snaps near square triangles, so the corners are joined by explicit relations
                var A=SketchInterface<ISketchLine>(ExactLine(Document,0,0,Base,0));
                var B=SketchInterface<ISketchLine>(ExactLine(Document,Base,0,0,Height));
                var C=SketchInterface<ISketchLine>(ExactLine(Document,0,Height,0,0));
                SketchAnchor(Document,A.IGetStartPoint2());
                SketchRelation(Document,"sgCOINCIDENT",A.IGetEndPoint2(),B.IGetStartPoint2());
                SketchRelation(Document,"sgCOINCIDENT",B.IGetEndPoint2(),C.IGetStartPoint2());
                SketchRelation(Document,"sgCOINCIDENT",C.IGetEndPoint2(),A.IGetStartPoint2());
                SketchRelation(Document,"sgHORIZONTAL",(ISketchSegment)A);
                SketchRelation(Document,"sgVERTICAL",(ISketchSegment)C);
                EdgeDimension(Document,(ISketchSegment)A,"base_mm",Base);
                EdgeDimension(Document,(ISketchSegment)C,"height_mm",Height);
            } else if(Recipe=="sk-segment") {
                var Source=SketchLine(Document,0,0,30,0);
                Manager.AddToDB=false;
                double ExpectedLength=Source.GetLength()/3;
                Check(ExpectedLength>0 && !double.IsInfinity(ExpectedLength) && !double.IsNaN(ExpectedLength),"Segment source length must be finite and positive");
                Check(Source.EqualSegment((int)swSketchSegmentType_e.swSketchSegmentType_sketchsegments,2),"Segment line into three native segments");
                var Segments=Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>().ToArray();
                Check(Segments.Length==3 && Segments.All(Segment=>!Segment.ConstructionGeometry
                    && OptionalSketchInterface<ISketchLine>(Segment)!=null && Math.Abs(Segment.GetLength()-ExpectedLength)<1e-8),
                    "Segment operation must produce three equal lines");
                foreach(var Segment in Segments) SketchRelation(Document,"sgFIXED",Segment);
            } else if(Recipe=="sk-rectangle-circles-independent" || Recipe=="sk-rectangle-circles-lines") {
                var Corners=new[]{new[]{0.0,0.0},new[]{30.0,0.0},new[]{30.0,20.0},new[]{0.0,20.0}};
                foreach(var Point in Corners) {
                    var Circle=Manager.CreateCircleByRadius(Point[0]*.001,Point[1]*.001,0,.002);
                    Check(Circle!=null,"Create independent corner circle");
                    SketchRelation(Document,"sgFIXED",Circle);
                }
                if(Recipe=="sk-rectangle-circles-lines") SketchChain(Document,Corners,true);
            } else if(Recipe=="sk-circular-pattern") {
                var Source=Manager.CreateCircleByRadius(.010,0,0,.002);
                Check(Source!=null,"Create circular pattern seed");
                SketchRelation(Document,"sgFIXED",Source);
                Manager.AddToDB=false; Document.ClearSelection2(true); Select(Source);
                Check(Manager.CreateCircularSketchStepAndRepeat(.010,Math.PI,6,Math.PI/3,true,"",false,false,false),"Create circular sketch pattern");
            } else if(Recipe=="sk-mirror" || Recipe=="sk-dynamic-mirror") {
                Manager.AddToDB=false;
                var Axis=SketchLine(Document,0,-10,0,20,true);
                ISketchSegment Source;
                if(Recipe=="sk-dynamic-mirror") {
                    SelectSketchSegments(Document,new[]{Axis});
                    RunSketchCommand(Document,"SetDynamicMirror",()=>Manager.SetDynamicMirror(true),Result=>Result,1,true);
                    try { Source=SketchLine(Document,5,0,15,10); }
                    catch {
                        try { RunSketchCommand(Document,"SetDynamicMirror",()=>Manager.SetDynamicMirror(false),Result=>Result,null,false); }
                        catch(InvalidOperationException) {}
                        throw;
                    }
                    RunSketchCommand(Document,"SetDynamicMirror",()=>Manager.SetDynamicMirror(false),Result=>Result,null,false);
                } else {
                    Source=SketchLine(Document,5,0,15,10);
                    Document.ClearSelection2(true);
                    Check(Document.Extension.SelectByID2("","SKETCHSEGMENT",.010,.005,0,false,1,null,0),"Select mirror source");
                    Check(Document.Extension.SelectByID2("","SKETCHSEGMENT",0,-.005,0,true,2,null,0),"Select mirror axis");
                    Document.SketchMirror();
                }
                SketchRelation(Document,"sgFIXED",Axis);
                SketchRelation(Document,"sgFIXED",Source);
            } else if(Recipe=="sk-path" || Recipe=="sk-chamfer" || Recipe=="sk-fillet") {
                Manager.AddToDB=false;
                var Edges=Rectangle(Document,Sketch,"XY",0,0,.030,.020,0);
                if(Recipe=="sk-path") {
                    SelectSketchSegments(Document,Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>().ToArray());
                    RunSketchCommand(Document,"MakeSketchChain",()=>Manager.MakeSketchChain(),Result=>Result,Edges.Length);
                    foreach(var EdgeValue in Edges) SketchRelation(Document,"sgFIXED",EdgeValue);
                } else {
                    Document.ClearSelection2(true);
                    if(Recipe=="sk-chamfer") {
                        Select(Corner(Sketch,"XY",.030,.020,0));
                        const int Equal=(int)swSketchChamferType_e.swSketchChamfer_DistanceEqual;
                        const double Distance=.005;
                        RunSketchCommand(Document,"CreateChamfer",()=>Manager.CreateChamfer(Equal,Distance,0),Result=>Result!=null,null,Equal,Distance,0.0);
                        foreach(var Segment in Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>()) SketchRelation(Document,"sgFIXED",Segment);
                    } else {
                        Check(Document.Extension.SelectByID2("","SKETCHSEGMENT",.030,.018,0,false,0,null,0),"Select right corner edge");
                        Check(Document.Extension.SelectByID2("","SKETCHSEGMENT",.028,.020,0,true,0,null,0),"Select top corner edge");
                        double FilletRadius=Millimetres(Params,"radius_mm");
                        const int Corners=(int)swConstrainedCornerAction_e.swConstrainedCornerKeepGeometry;
                        var EditedCorner=RunSketchCommand(Document,"CreateFillet",()=>Manager.CreateFillet(FilletRadius,Corners),Result=>Result!=null,2,FilletRadius,Corners);
                        SketchAnchor(Document,Corner(Sketch,"XY",0,0,0));
                        var Remaining=Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>().Where(Segment=>OptionalSketchInterface<ISketchLine>(Segment)!=null).ToArray();
                        EdgeDimension(Document,Edge(Sketch,Remaining,"XY",1,0),"sketch_width_mm",.030);
                        EdgeDimension(Document,Edge(Sketch,Remaining,"XY",0,0),"sketch_height_mm",.020);
                        // a sketch fillet can dimension its own arc, so that native radius becomes the driver instead of a second, driven one
                        var Own=Dimensions((IFeature)Sketch).Where(Found=>Math.Abs(Found.SystemValue-Millimetres(Params,"radius_mm"))<1e-9).ToArray();
                        if(Own.Length==1) { Own[0].Name="radius_mm"; Check(Own[0].Name=="radius_mm" && Own[0].DrivenState==2,"Adopt native fillet radius as driver: state "+Own[0].DrivenState); }
                        else { Document.ClearSelection2(true); Select(EditedCorner);
                            var Radius=SetName(Document.IAddRadialDimension2(.025,.025,0),"radius_mm",Millimetres(Params,"radius_mm")); Check(Radius.DrivenState==2,"Fillet radius must drive: state "+Radius.DrivenState+" own "+Own.Length); }
                    }
                }
            } else if(new[]{"sk-trim","sk-extend","sk-split","sk-move","sk-copy","sk-rotate","sk-scale"}.Contains(Recipe)) {
                if(Recipe=="sk-trim") {
                    SketchLine(Document,0,0,20,20);
                    SketchLine(Document,0,20,20,0);
                    Manager.AddToDB=false; Document.ClearSelection2(true);
                    Check(Document.Extension.SelectByID2("","SKETCHSEGMENT",.015,.005,0,false,0,null,0),"Select trim side");
                    Check(Document.Extension.SelectByID2("","SKETCHSEGMENT",.005,.005,0,true,0,null,0),"Select trim boundary");
                    const int Trim=(int)swSketchTrimChoice_e.swSketchTrimTwoEntities;
                    RunSketchCommand(Document,"SketchTrim",()=>Manager.SketchTrim(Trim,0,0,0),Result=>Result,2,Trim,0.0,0.0,0.0);
                } else if(Recipe=="sk-extend") {
                    var Boundary=SketchLine(Document,20,0,20,20); SketchRelation(Document,"sgFIXED",Boundary);
                    SketchLine(Document,0,10,10,10);
                    Manager.AddToDB=false; Document.ClearSelection2(true);
                    Check(Document.Extension.SelectByID2("","SKETCHSEGMENT",.009,.010,0,false,0,null,0),"Select extend side");
                    RunSketchCommand(Document,"SketchExtend",()=>Manager.SketchExtend(0,0,0),Result=>Result,1,0.0,0.0,0.0);
                } else if(Recipe=="sk-split") {
                    SketchLine(Document,0,0,30,0);
                    Manager.AddToDB=false; Document.ClearSelection2(true);
                    const int Inference=(int)swUserPreferenceToggle_e.swSketchInference;
                    bool PreviousInference=app.GetUserPreferenceToggle(Inference);
                    app.SetUserPreferenceToggle(Inference,false);
                    try {
                        RunSketchCommand(Document,"SplitOpenSegment",()=>Manager.SplitOpenSegment(.015,0,0),
                            Result=>Array(Result).Length==2 && Array(Result).All(Item=>Item is ISketchSegment),0,.015,0.0,0.0);
                    } finally { app.SetUserPreferenceToggle(Inference,PreviousInference); }
                } else {
                    var Selected=new List<ISketchSegment>();
                    if(Recipe=="sk-rotate") Selected.Add(SketchLine(Document,0,0,20,0));
                    else {
                        var Coordinates=new[]{new[]{0.0,0.0},new[]{10.0,0.0},new[]{10.0,10.0},new[]{0.0,10.0}};
                        for(int Index=0;Index<4;Index++) Selected.Add(SketchLine(Document,Coordinates[Index][0],Coordinates[Index][1],Coordinates[(Index+1)%4][0],Coordinates[(Index+1)%4][1]));
                    }
                    Manager.AddToDB=false; Document.ClearSelection2(true);
                    foreach(var Segment in Selected) Select(Segment,true);
                    if(Recipe=="sk-move") Document.Extension.MoveOrCopy(false,1,false,0,0,0,.005,.005,0);
                    else if(Recipe=="sk-copy") Document.Extension.MoveOrCopy(true,1,false,0,0,0,.015,0,0);
                    else if(Recipe=="sk-rotate") Document.Extension.RotateOrCopy(false,1,false,0,0,0,0,0,1,Math.PI/2);
                    else Document.Extension.ScaleOrCopy(false,1,0,0,0,2);
                }
                var EditedSegments=Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>().ToArray();
                int Expected=Recipe=="sk-copy"?8:Recipe=="sk-move" || Recipe=="sk-scale"?4:Recipe=="sk-rotate"?1:2;
                Check(EditedSegments.Length==Expected,"Edited sketch segment count differs");
                foreach(var Segment in EditedSegments) {
                    if(Recipe=="sk-extend" && Math.Abs(Segment.GetLength()-.020)<1e-8) {
                        var Line=SketchInterface<ISketchLine>(Segment);
                        if(Math.Abs(Line.IGetStartPoint2().X-.020)<1e-8 && Math.Abs(Line.IGetEndPoint2().X-.020)<1e-8) continue;
                    }
                    SketchRelation(Document,"sgFIXED",Segment);
                }
            } else if(Recipe=="dim-arc-length") {
                double Length=Millimetres(Params,"arc_length_mm"), Radius=.010, Sweep=Length/Radius;
                var Segment=Manager.CreateArc(0,0,0,Radius,0,0,Radius*Math.Cos(Sweep),Radius*Math.Sin(Sweep),0,1);
                Check(Segment!=null,"Create arc-length dimension target");
                var Arc=SketchInterface<ISketchArc>(Segment);
                SketchAnchor(Document,Arc.IGetCenterPoint2());
                SketchRelation(Document,"sgHORIZPOINTS",Arc.IGetCenterPoint2(),Arc.IGetStartPoint2());
                Document.ClearSelection2(true); Select(Segment);
                SetName(Document.IAddRadialDimension2(.025,.025,0),"fixed_radius_mm",Radius);
                Document.ClearSelection2(true); Select(Arc.IGetStartPoint2()); Select(Arc.IGetEndPoint2(),true); Select(Segment,true);
                var Display=Document.IAddDimension2(.030,.030,0);
                Check(Display!=null && Display.Type2==4,"Native arc length dimension is required");
                SetName(Display,"arc_length_mm",Length);
            } else if(Recipe=="dim-ordinate") {
                var Points=new[]{Manager.CreatePoint(0,0,0),Manager.CreatePoint(.010,0,0),Manager.CreatePoint(.025,0,0)};
                Check(Points.All(Point=>Point!=null),"Create ordinate sketch points");
                // fixed dimensioned points would over define the sketch and raise a modal driven dimension prompt
                SketchRelation(Document,"sgFIXED",Points[0]);
                SketchRelation(Document,"sgHORIZPOINTS",Points[0],Points[1]); SketchRelation(Document,"sgHORIZPOINTS",Points[0],Points[2]);
                Document.ClearSelection2(true); Select(Points[0]); Select(Points[1],true); Select(Points[2],true);
                try { Check(Document.Extension.AddOrdinateDimension(3,0,-.015,0)==0,"Create horizontal ordinate dimension group"); }
                finally { Document.SetPickMode(); }
            } else if(Recipe=="dim-driven") {
                double Width=Millimetres(Params,"width_mm"), Height=Millimetres(Params,"height_mm");
                Manager.AddToDB=false;
                var Edges=Rectangle(Document,Sketch,"XY",0,0,Width,Height,0);
                var First=Corner(Sketch,"XY",0,0,0); var Opposite=Corner(Sketch,"XY",Width,Height,0);
                SketchAnchor(Document,First);
                EdgeDimension(Document,Edge(Sketch,Edges,"XY",1,0),"width_mm",Width);
                EdgeDimension(Document,Edge(Sketch,Edges,"XY",0,0),"height_mm",Height);
                Document.ClearSelection2(true); Select(First); Select(Opposite,true);
                var Diagonal=SetName(Document.IAddDimension2(Width,Height,0),"diagonal_mm",Math.Sqrt(Width*Width+Height*Height),false);
                Diagonal.DrivenState=1;
                Check(Diagonal.DrivenState==1,"Rectangle diagonal must be driven");
            } else if(Recipe=="dim-linked") {
                double Length=Millimetres(Params,"len_mm");
                var First=SketchLine(Document,0,0,Length*1000,0);
                var Second=SketchLine(Document,0,10,Length*1000,10);
                SketchRelation(Document,"sgHORIZONTAL",First); SketchRelation(Document,"sgHORIZONTAL",Second);
                SketchAnchor(Document,SketchInterface<ISketchLine>(First).IGetStartPoint2());
                SketchRelation(Document,"sgFIXED",SketchInterface<ISketchLine>(Second).IGetStartPoint2());
                Document.ClearSelection2(true); Select(First); var A=Document.IAddDimension2(.02,-.01,0); SetName(A,"len_mm",Length);
                Document.ClearSelection2(true); Select(Second); var B=Document.IAddDimension2(.02,.02,0); SetName(B,"peer_len_mm",Length);
                Check(A.SetLinkedText("SharedSketchLength")==1 && B.SetLinkedText("SharedSketchLength")==1,"Link both sketch dimensions");
                Check(A.IsLinked && B.IsLinked && A.GetLinkedText()=="SharedSketchLength" && B.GetLinkedText()=="SharedSketchLength","Read back shared dimension identity");
            } else if(Recipe=="dim-tolerance") {
                var Segment=SketchLine(Document,0,0,30,0);
                SketchRelation(Document,"sgHORIZONTAL",Segment);
                SketchAnchor(Document,SketchInterface<ISketchLine>(Segment).IGetStartPoint2());
                var Dimension=EdgeDimension(Document,Segment,"tolerance_length_mm",.030);
                SetSymmetricTolerance(Document,Dimension,.0001);
            } else if(Recipe=="dim-angular") {
                double Angle=NumberValue(Params,"angle_deg")*Math.PI/180;
                bool Prior=Manager.AddToDB; ISketchSegment Guide, Target;
                try { Manager.AddToDB=true; Guide=SketchLine(Document,0,0,20,0); Target=SketchLine(Document,0,0,20*Math.Cos(Angle),20*Math.Sin(Angle)); }
                finally { Manager.AddToDB=Prior; }
                SketchRelation(Document,"sgFIXED",SketchInterface<ISketchLine>(Guide).IGetStartPoint2());
                SketchRelation(Document,"sgFIXED",SketchInterface<ISketchLine>(Guide).IGetEndPoint2());
                SketchAnchor(Document,SketchInterface<ISketchLine>(Target).IGetStartPoint2());
                EdgeDimension(Document,Target,"line_length_mm",.020);
                Document.ClearSelection2(true); Select(Guide); Select(Target,true);
                var AngleDisplay=Document.IAddDimension2(.012*Math.Cos(Angle/2),.012*Math.Sin(Angle/2),0);
                Check(AngleDisplay!=null,"Create angular sketch dimension");
                var AngleDimension=SetName(AngleDisplay,"angle_deg",Angle);
                Check(AngleDimension.DrivenState==2,"Angular sketch dimension driven state "+AngleDimension.DrivenState+" type "+AngleDisplay.Type2);
            } else if(Recipe=="dim-radius") {
                double Radius=Millimetres(Params,"radius_mm"), Angle=2*Math.PI/3;
                var Segment=Manager.CreateArc(0,0,0,Radius,0,0,Radius*Math.Cos(Angle),Radius*Math.Sin(Angle),0,1);
                Check(Segment!=null,"Create radius-dimension arc");
                var Arc=SketchInterface<ISketchArc>(Segment);
                var Guide=SketchLine(Document,0,0,-5,10*Math.Sin(Angle),true);
                SketchRelation(Document,"sgFIXED",Guide);
                SketchAnchor(Document,Arc.IGetCenterPoint2());
                SketchRelation(Document,"sgHORIZPOINTS",Arc.IGetCenterPoint2(),Arc.IGetStartPoint2());
                SketchRelation(Document,"sgCOINCIDENT",Arc.IGetEndPoint2(),Guide);
                Document.ClearSelection2(true); Select(Segment);
                SetName(Document.IAddRadialDimension2(.025,.025,0),"radius_mm",Radius);
            } else if(Recipe=="ellipse" || Recipe=="partial-ellipse" || Profile.ContainsKey("fixed_ellipse_angles_deg") || Recipe=="parabola" || Profile.ContainsKey("fixed_focus_mm")) {
                ISketchSegment Segment;
                if(Recipe=="parabola" || Profile.ContainsKey("fixed_focus_mm")) {
                    double Focus=Profile.ContainsKey("fixed_focus_mm")?Millimetres(Profile,"fixed_focus_mm"):.005;
                    double Height=.010*.010/(4*Focus);
                    Segment=Manager.CreateParabola(0,Focus,0,0,0,0,-.010,Height,0,.010,Height,0);
                } else {
                    double Major=Recipe=="ellipse"?Millimetres(Params,"major_mm"):.020;
                    double Minor=Recipe=="ellipse"?Millimetres(Params,"minor_mm"):.010;
                    Check(Minor<Major,"Ellipse axes must remain strictly ordered");
                    double StartX=Major, StartY=0, EndX=0, EndY=Minor;
                    if(Profile.ContainsKey("fixed_ellipse_angles_deg")) {
                        var Angles=Array(Profile["fixed_ellipse_angles_deg"]).Select(Convert.ToDouble).ToArray();
                        double Start=Angles[0]*Math.PI/180, End=Angles[1]*Math.PI/180;
                        StartX=Major*Math.Cos(Start); StartY=Minor*Math.Sin(Start);
                        EndX=Major*Math.Cos(End); EndY=Minor*Math.Sin(End);
                    }
                    Segment=Recipe=="ellipse" ? Manager.CreateEllipse(0,0,0,Major,0,0,0,Minor,0)
                        : Manager.CreateEllipticalArc(0,0,0,Major,0,0,0,Minor,0,StartX,StartY,0,EndX,EndY,0,1);
                }
                Check(Segment!=null,"Create native conic segment");
                if(Recipe=="ellipse") {
                    var Ellipse=SketchInterface<ISketchEllipse>(Segment);
                    var Center=Ellipse.IGetCenterPoint2(); var MajorPoint=Ellipse.IGetMajorPoint2(); var MinorPoint=Ellipse.IGetMinorPoint2();
                    SketchAnchor(Document,Center);
                    SketchRelation(Document,"sgHORIZPOINTS",Center,MajorPoint);
                    SketchRelation(Document,"sgVERTPOINTS",Center,MinorPoint);
                    OriginDimension(Document,Sketch,MajorPoint,"XY",0,"major_mm",Millimetres(Params,"major_mm"));
                    OriginDimension(Document,Sketch,MinorPoint,"XY",1,"minor_mm",Millimetres(Params,"minor_mm"));
                } else FixSegment(Document,Segment);
            } else if(Recipe=="straight-slot" || Recipe=="centerpoint-straight-slot" || Recipe=="centerpoint-straight-slot-width" || Recipe=="three-point-arc-slot" || Recipe=="centerpoint-arc-slot") {
                var Mode=Recipe=="straight-slot"?swSketchSlotCreationType_e.swSketchSlotCreationType_line
                    :(Recipe=="centerpoint-straight-slot" || Recipe=="centerpoint-straight-slot-width")?swSketchSlotCreationType_e.swSketchSlotCreationType_center_line
                    :Recipe=="centerpoint-arc-slot"?swSketchSlotCreationType_e.swSketchSlotCreationType_arc:swSketchSlotCreationType_e.swSketchSlotCreationType_3pointarc;
                double Width=(Recipe=="straight-slot" || Recipe=="centerpoint-straight-slot-width")?Millimetres(Params,"width_mm"):Recipe=="centerpoint-straight-slot"?.010:.006;
                Manager.AddToDB=false;
                var Segments=CreateMeasuredSlot(Manager,Sketch,Mode,Width);
                if(Mode==swSketchSlotCreationType_e.swSketchSlotCreationType_line || Recipe=="centerpoint-straight-slot-width") {
                    var Centre=Segments.Single(Segment=>Segment.ConstructionGeometry);
                    FixSegment(Document,Centre);
                    var Caps=Segments.Where(Segment=>!Segment.ConstructionGeometry && OptionalSketchInterface<ISketchArc>(Segment)!=null).ToArray();
                    Check(Caps.Length==2,"Straight slot requires two arc caps");
                    Document.ClearSelection2(true); Select(Caps[0]);
                    var Dimension=SetName(Document.IAddDiameterDimension2(.04,.02,0),"width_mm",Width);
                    if(Recipe=="centerpoint-straight-slot-width") Check(Dimension.DrivenState==2,"Slot width must be driving");
                } else {
                    foreach(var Segment in Segments) SketchRelation(Document,"sgFIXED",Segment);
                }
            } else if(Recipe=="center-rectangle") {
                double Width=Millimetres(Params,"width_mm"), Height=Millimetres(Params,"height_mm");
                Manager.AddToDB=false;
                var Segments=Array(Manager.CreateCenterRectangle(0,0,0,Width/2,Height/2,0)).Cast<ISketchSegment>().ToArray();
                Check(Segments.Length==6 && Segments.Count(Segment=>Segment.ConstructionGeometry)==2,"Create native centered rectangle and diagonals");
                var Edges=Segments.Where(Segment=>!Segment.ConstructionGeometry).ToArray();
                var Diagonal=Segments.First(Segment=>Segment.ConstructionGeometry);
                Document.ClearSelection2(true); Origin(Document); Select(Diagonal,true); Document.SketchAddConstraints("sgATMIDDLE");
                EdgeDimension(Document,Edge(Sketch,Edges,"XY",1,-Height/2),"width_mm",Width);
                EdgeDimension(Document,Edge(Sketch,Edges,"XY",0,-Width/2),"height_mm",Height);
            } else if(Recipe=="polygon") {
                double Diameter=Millimetres(Params,"diameter_mm"), Radius=Diameter/2;
                Manager.AddToDB=false;
                var Segments=Array(Manager.CreatePolygon(0,0,0,Radius,0,0,6,false)).Cast<ISketchSegment>().ToArray();
                var Circles=Segments.Where(Segment=>OptionalSketchInterface<ISketchArc>(Segment)!=null).ToArray();
                var Edges=Segments.Where(Segment=>OptionalSketchInterface<ISketchLine>(Segment)!=null).ToArray();
                Check(Circles.Length==1 && Edges.Length==6 && Circles[0].ConstructionGeometry,"Create native inscribed hexagon and circumcircle");
                var Centre=SketchInterface<ISketchArc>(Circles[0]).IGetCenterPoint2();
                SketchAnchor(Document,Centre);
                var Vertex=Edges.SelectMany(EdgeValue=>new[]{SketchInterface<ISketchLine>(EdgeValue).IGetStartPoint2(),SketchInterface<ISketchLine>(EdgeValue).IGetEndPoint2()})
                    .First(Point=>Math.Abs(Point.X-Radius)<1e-8 && Math.Abs(Point.Y)<1e-8);
                SketchRelation(Document,"sgHORIZPOINTS",Centre,Vertex);
                Document.ClearSelection2(true); Select(Circles[0]);
                SetName(Document.IAddDiameterDimension2(Radius*1.5,Radius*1.5,0),"diameter_mm",Diameter);
            } else if(Recipe=="line") {
                double Length=NumberValue(Params,"length_mm");
                var Segment=SketchLine(Document,0,0,.6*Length,.8*Length);
                var Guide=SketchLine(Document,0,0,10,0,true);
                SketchRelation(Document,"sgFIXED",Guide);
                SketchAnchor(Document,SketchInterface<ISketchLine>(Segment).IGetStartPoint2());
                Document.ClearSelection2(true);
                Check(Document.Extension.SelectByID2("","SKETCHSEGMENT",.005,0,0,false,0,null,0),"Select angle reference at a known interior point");
                Check(Document.Extension.SelectByID2("","SKETCHSEGMENT",.3*Length*.001,.4*Length*.001,0,true,0,null,0),"Select dimensioned line at a known interior point");
                SetName(Document.IAddDimension2(.02,.01,0),"direction_rad",Math.Atan2(4,3));
                EdgeDimension(Document,Segment,"length_mm",Length*.001);
            } else if(Recipe=="midpoint-line") {
                double Length=NumberValue(Params,"length_mm");
                var Segment=SketchLine(Document,-Length/2,0,Length/2,0);
                SketchRelation(Document,"sgHORIZONTAL",Segment);
                Document.ClearSelection2(true); Origin(Document); Select(Segment,true); Document.SketchAddConstraints("sgATMIDDLE");
                EdgeDimension(Document,Segment,"length_mm",Length*.001);
            } else if(Recipe=="sketch-point") {
                var Point=Manager.CreatePoint(Millimetres(Params,"x_mm"),Millimetres(Params,"y_mm"),0);
                Check(Point!=null,"Create native dimensioned sketch point");
                OriginDimension(Document,Sketch,Point,"XY",0,"x_mm",Millimetres(Params,"x_mm"));
                OriginDimension(Document,Sketch,Point,"XY",1,"y_mm",Millimetres(Params,"y_mm"));
            } else if(Recipe=="centerpoint-arc") {
                double Radius=Millimetres(Params,"radius_mm");
                var Segment=Manager.CreateArc(0,0,0,Radius,0,0,0,Radius,0,1);
                Check(Segment!=null,"Create native centerpoint arc");
                var Arc=SketchInterface<ISketchArc>(Segment);
                SketchAnchor(Document,Arc.IGetCenterPoint2());
                SketchRelation(Document,"sgHORIZPOINTS",Arc.IGetCenterPoint2(),Arc.IGetStartPoint2());
                SketchRelation(Document,"sgVERTPOINTS",Arc.IGetCenterPoint2(),Arc.IGetEndPoint2());
                Document.ClearSelection2(true); Select(Segment);
                SetName(Document.IAddRadialDimension2(.02,.02,0),"radius_mm",Radius);
            } else if(Recipe=="tangent-arc") {
                var Line=SketchLine(Document,0,0,20,0);
                SketchRelation(Document,"sgFIXED",Line);
                var Segment=Manager.CreateArc(.02,.01,0,.02,0,0,.03,.01,0,1);
                Check(Segment!=null,"Create native tangent arc");
                var Arc=SketchInterface<ISketchArc>(Segment);
                SketchRelation(Document,"sgCOINCIDENT",SketchInterface<ISketchLine>(Line).IGetEndPoint2(),Arc.IGetStartPoint2());
                SketchRelation(Document,"sgTANGENT",Line,Segment);
                SketchRelation(Document,"sgHORIZPOINTS",Arc.IGetCenterPoint2(),Arc.IGetEndPoint2());
                Document.ClearSelection2(true); Select(Segment);
                SetName(Document.IAddRadialDimension2(.04,.02,0),"arc_radius_mm",.01);
            } else if(Recipe=="perimeter-circle-radius") {
                double Radius=NumberValue(Params,"radius_mm");
                var Segment=SketchPerimeter(Manager,new[]{Radius,0.0},new[]{0.0,Radius},new[]{-Radius,0.0});
                Check(Segment!=null,"Create native dimensioned perimeter circle");
                var Circle=SketchInterface<ISketchArc>(Segment);
                SketchAnchor(Document,Circle.IGetCenterPoint2());
                Document.ClearSelection2(true); Select(Segment);
                var Dimension=SetName(Document.IAddRadialDimension2(Radius*.0015,Radius*.0015,0),"radius_mm",Radius*.001);
                Check(Dimension.DrivenState==2,"Perimeter circle radius must be driving");
            } else if(Recipe=="perimeter-circle" || Recipe=="three-point-arc") {
                var Segment=Recipe=="perimeter-circle"
                    ? SketchPerimeter(Manager,new[]{10.0,0.0},new[]{0.0,10.0},new[]{-10.0,0.0})
                    : Manager.Create3PointArc(-.01,0,0,.01,0,0,0,.01,0);
                Check(Segment!=null,"Create native three-point conic");
                SketchRelation(Document,"sgFIXED",Segment);
            } else if(Recipe=="centerline") {
                SketchRelation(Document,"sgFIXED",SketchLine(Document,0,-10,0,10,true));
            } else if(Recipe=="sketch-open") {
                SketchChain(Document,new[]{new[]{0.0,0.0},new[]{20.0,0.0},new[]{20.0,10.0},new[]{30.0,10.0}},false);
            } else if(Recipe=="sketch-closed") {
                SketchChain(Document,new[]{new[]{0.0,0.0},new[]{30.0,0.0},new[]{30.0,10.0},new[]{10.0,10.0},new[]{10.0,20.0},new[]{0.0,20.0}},true);
            } else if(Recipe=="sketch-multi") {
                foreach(double Left in new[]{0.0,20.0}) SketchChain(Document,new[]{new[]{Left,0.0},new[]{Left+10,0.0},new[]{Left+10,10.0},new[]{Left,10.0}},true);
            } else if(Recipe=="sketch-construction") {
                SketchChain(Document,new[]{new[]{0.0,0.0},new[]{20.0,0.0},new[]{20.0,10.0},new[]{0.0,10.0}},true);
                SketchRelation(Document,"sgFIXED",SketchLine(Document,0,0,20,10,true));
            } else if(Recipe=="three-point-corner-rectangle") {
                SketchChain(Document,new[]{new[]{0.0,0.0},new[]{24.0,18.0},new[]{18.0,26.0},new[]{-6.0,8.0}},true);
            } else if(Recipe=="three-point-center-rectangle") {
                double Cos=Math.Cos(Math.PI/6), Sin=Math.Sin(Math.PI/6);
                SketchChain(Document,new[]{new[]{-15*Cos+5*Sin,-15*Sin-5*Cos},new[]{15*Cos+5*Sin,15*Sin-5*Cos},
                    new[]{15*Cos-5*Sin,15*Sin+5*Cos},new[]{-15*Cos-5*Sin,-15*Sin+5*Cos}},true);
            } else if(Recipe=="parallelogram-width") {
                double Width=Millimetres(Params,"width_mm");
                var A=SketchInterface<ISketchLine>(ExactLine(Document,0,0,Width,0));
                var B=SketchInterface<ISketchLine>(ExactLine(Document,Width,0,Width+.010,.020));
                var C=SketchInterface<ISketchLine>(ExactLine(Document,Width+.010,.020,.010,.020));
                var D=SketchInterface<ISketchLine>(ExactLine(Document,.010,.020,0,0));
                SketchAnchor(Document,A.IGetStartPoint2());
                SketchRelation(Document,"sgFIXED",D.IGetStartPoint2());
                SketchRelation(Document,"sgCOINCIDENT",A.IGetEndPoint2(),B.IGetStartPoint2());
                SketchRelation(Document,"sgCOINCIDENT",B.IGetEndPoint2(),C.IGetStartPoint2());
                SketchRelation(Document,"sgCOINCIDENT",C.IGetEndPoint2(),D.IGetStartPoint2());
                SketchRelation(Document,"sgCOINCIDENT",D.IGetEndPoint2(),A.IGetStartPoint2());
                SketchRelation(Document,"sgHORIZONTAL",(ISketchSegment)A);
                SketchRelation(Document,"sgHORIZONTAL",(ISketchSegment)C);
                SketchRelation(Document,"sgPARALLEL",(ISketchSegment)B,(ISketchSegment)D);
                EdgeDimension(Document,(ISketchSegment)A,"width_mm",Width);
            } else {
                Check(Recipe=="parallelogram","Unbound native sketch recipe");
                SketchChain(Document,new[]{new[]{0.0,0.0},new[]{30.0,0.0},new[]{40.0,20.0},new[]{10.0,20.0}},true);
            }
        } finally { Manager.AddToDB=Previous; }
        var Owner=EndSketch(Document,Sketch,"RecipeProfile");
        if(Recipe=="sk-linear-pattern") {
            var Candidates=Dimensions(Owner).Where(Dimension=>!Dimension.Name.StartsWith(FinalizerDimensionPrefix,StringComparison.Ordinal)
                && Dimension.DrivenState==2 && Math.Abs(Dimension.SystemValue-Millimetres(Params,"spacing_mm"))<1e-8).ToArray();
            Check(Candidates.Length==1,"Linear pattern spacing must have exactly one native driving dimension");
            Candidates[0].Name="spacing_mm";
            Check(Candidates[0].Name=="spacing_mm","Name the native linear pattern spacing driver");
        }
    }
}
