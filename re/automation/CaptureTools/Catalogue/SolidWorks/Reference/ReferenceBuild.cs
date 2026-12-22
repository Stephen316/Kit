using System;
using System.Collections.Generic;
using System.Linq;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public sealed partial class SolidWorksCapture
{
    List<Dictionary<string,object>> referenceCalls;

    IFeature ReferencePlane(IModelDoc2 Document,int First,double FirstValue,int Second,double SecondValue,int Third,double ThirdValue)
    {
        var Manager=(ISelectionMgr)Document.SelectionManager;
        var Indices=Enumerable.Range(1,Manager.GetSelectedObjectCount2(-1)).ToArray();
        var Marks=Indices.Select(Index=>Manager.GetSelectedObjectMark(Index)).ToArray();
        var Selections=Indices.Select(Index=>Row("index",Index,"mark",Marks[Index-1],
            "entity",ReferenceEntity(Document,Manager.GetSelectedObject6(Index,-1)),
            "pick_m",Manager.GetSelectionPoint2(Index,-1))).ToArray();
        var Call=Row("method","IFeatureManager.InsertRefPlane","arguments",new object[]{First,FirstValue,Second,SecondValue,Third,ThirdValue},
            "selections",Selections,"variant","constraint options "+First+","+Second+","+Third);
        referenceCalls.Add(Call);
        string Trace=Json.Serialize(Call);
        Check(Marks.SequenceEqual(Enumerable.Range(0,Third!=0?3:Second!=0?2:1)),"Reference plane selection marks differ: "+Trace);
        var Before=new HashSet<string>(Features(Document).Select(Feature=>Feature.Name));
        var Returned=Document.FeatureManager.InsertRefPlane(First,FirstValue,Second,SecondValue,Third,ThirdValue);
        var Added=Features(Document).Where(Feature=>!Before.Contains(Feature.Name) && Feature.GetTypeName2()=="RefPlane").ToArray();
        Check(Returned!=null && Added.Length==1 && Added[0].GetSpecificFeature2() is IRefPlane,
            "Reference plane returned "+(Returned==null?"null":"an object")+", new plane count "+Added.Length+": "+Trace);
        var Data=Added[0].GetDefinition() as IRefPlaneFeatureData;
        Check(Data!=null && Data.AccessSelections(Document,null),"Access created plane definition: "+Trace);
        try { Check(Data.GetSelectionsCount()==Marks.Length,"Reference plane definition selection count differs: "+Trace); }
        finally { Data.ReleaseSelectionAccess(); }
        return Added[0];
    }

    IFeature ReferencePlaneAtX(IModelDoc2 Document,Action Select,int First,int Second,double X)
    {
        int Flip=(int)swRefPlaneReferenceConstraints_e.swRefPlaneReferenceConstraint_OptionFlip;
        int ReferenceFlip=(int)swRefPlaneReferenceConstraints_e.swRefPlaneReferenceConstraint_OptionReferenceFlip;
        var Options=new[]{0,Flip,ReferenceFlip,Flip|ReferenceFlip};
        foreach(int SecondOption in Options) foreach(int FirstOption in Options) {
            Select();
            var Plane=ReferencePlane(Document,First^FirstOption,0,Second^SecondOption,0,0,0);
            var Frame=ReferenceTransform(((IRefPlane)Plane.GetSpecificFeature2()).Transform);
            var Normal=(double[])Frame["normal"]; var Origin=(double[])Frame["origin_mm"];
            if(Math.Abs(Math.Abs(Normal[0])-1)<1e-8 && Math.Abs(Normal[1])<1e-8 && Math.Abs(Normal[2])<1e-8
                && Math.Abs(Origin[0]-X*1000)<1e-6) return Plane;
            if(FirstOption==Options.Last() && SecondOption==Options.Last()) VerifyReferencePlaneLocation(Plane,X);
            Document.ClearSelection2(true);
            Check(Plane.Select2(false,0) && Document.Extension.DeleteSelection2(0),"Delete incorrect reference plane branch");
            Document.ClearSelection2(true);
        }
        throw new InvalidOperationException("No reference plane branch matched the requested location");
    }

    void VerifyReferencePlaneLocation(IFeature Feature,double X)
    {
        var Frame=ReferenceTransform(((IRefPlane)Feature.GetSpecificFeature2()).Transform);
        var Normal=(double[])Frame["normal"]; var Origin=(double[])Frame["origin_mm"];
        Check(Math.Abs(Math.Abs(Normal[0])-1)<1e-8 && Math.Abs(Normal[1])<1e-8 && Math.Abs(Normal[2])<1e-8
            && Math.Abs(Origin[0]-X*1000)<1e-6,
            "Reference plane is not on the requested X="+X+" m branch, actual "+Json.Serialize(Frame)+": "+Json.Serialize(referenceCalls.Last()));
    }

    static bool ReferenceNear(double[] First,double[] Second)
    {
        return First!=null && Second!=null && First.Length==Second.Length && First.Zip(Second,(A,B)=>Math.Abs(A-B)).All(Value=>Value<1e-8);
    }

    static IBody2 ReferenceBody(IModelDoc2 Document)
    {
        return Array(((IPartDoc)Document).GetBodies2(0,false)).Cast<IBody2>().Single();
    }

    // a face named by its normal is the outermost one along that normal, so cut floors sharing the normal do not compete
    static IFace2 ReferenceFace(IModelDoc2 Document,double[] Normal)
    {
        var Matches=Array(ReferenceBody(Document).GetFaces()).Cast<IFace2>()
            .Where(Face=>Face.Normal is double[] && ReferenceNear((double[])Face.Normal,Normal)).ToArray();
        if(Matches.Length<2) return Matches.Single();
        Func<IFace2,double> Offset=Face=> { var Plane=((ISurface)Face.GetSurface()).PlaneParams as double[]; return Plane==null?double.NaN:Plane[3]*Normal[0]+Plane[4]*Normal[1]+Plane[5]*Normal[2]; };
        double Outer=Matches.Max(Offset);
        return Matches.Single(Face=>Math.Abs(Offset(Face)-Outer)<1e-9);
    }

    static IVertex ReferenceVertex(IModelDoc2 Document,double X,double Y,double Z)
    {
        return Array(ReferenceBody(Document).GetVertices()).Cast<IVertex>()
            .Single(Vertex=>ReferenceNear((double[])Vertex.GetPoint(),new[]{X,Y,Z}));
    }

    static IEdge ReferenceEdge(IModelDoc2 Document,double[] Start,double[] End)
    {
        return Array(ReferenceBody(Document).GetEdges()).Cast<IEdge>().Single(Edge=> {
            var A=(IVertex)Edge.GetStartVertex(); var B=(IVertex)Edge.GetEndVertex();
            return A!=null && B!=null && ((ReferenceNear((double[])A.GetPoint(),Start) && ReferenceNear((double[])B.GetPoint(),End))
                || (ReferenceNear((double[])B.GetPoint(),Start) && ReferenceNear((double[])A.GetPoint(),End)));
        });
    }

    static void ReferenceSelect(IModelDoc2 Document,object Entity,bool Append,int Mark)
    {
        var Selection=(SelectData)((ISelectionMgr)Document.SelectionManager).CreateSelectData(); Selection.Mark=Mark;
        var Native=Entity as IEntity;
        if(Native!=null) Check(Native.Select4(Append,Selection),"Select reference entity");
        else if(Entity is ISketchPoint) Check(((ISketchPoint)Entity).Select4(Append,Selection),"Select reference sketch point");
        else Check(Entity is IFeature && ((IFeature)Entity).Select2(Append,Mark),"Select reference feature");
    }

    static IFeature ReferenceCreated(IModelDoc2 Document,HashSet<string> Before,string Type)
    {
        return Features(Document).Where(Feature=>!Before.Contains(Feature.Name) && Feature.GetTypeName2()==Type).Single();
    }

    IModelDoc2 BuildReference(Dictionary<string,object> Case)
    {
        var Document=(IModelDoc2)app.INewDocument2(template,0,0,0);
        Check(Document!=null,"Create reference corpus part");
        try {
            referenceCalls=new List<Dictionary<string,object>>();
            Units(Document,5);
            string Recipe=TextValue(Case,"recipe"); var Params=MapValue(Case["parameters"]);
            bool Cylinder=Recipe=="plane-tangent" || Recipe=="plane-projected";
            double Width=Cylinder?0:Millimetres(Params,"seed_width_mm");
            double Depth=Cylinder?0:Millimetres(Params,"seed_depth_mm");
            double Height=Millimetres(Params,"seed_height_mm");
            var Profile=Row("kind",Cylinder?"circle":"rectangle","support","plane","origin_mm",new[]{0,0,0});
            if(Cylinder) Profile["diameter_mm"]=NumberValue(Params,"seed_radius_mm")*2;
            else { Profile["width_mm"]=NumberValue(Params,"seed_width_mm"); Profile["height_mm"]=NumberValue(Params,"seed_depth_mm"); }
            var Sketch=ProgramProfile(Document,Profile,"XY","SeedProfile",false);
            var NativeSketch=(ISketch)Sketch.GetSpecificFeature2();
            var NativeStart=Transform(new[]{0.0,0,0},NativeSketch.ModelToSketchTransform);
            var NativeEnd=Transform(new[]{Width,Depth,0},NativeSketch.ModelToSketchTransform);
            referenceCalls.Add(Row("method","ISketchManager."+(Cylinder?"CreateCircleByRadius":"CreateCornerRectangle"),
                "arguments",Cylinder?new object[]{NativeStart[0],NativeStart[1],0,Millimetres(Params,"seed_radius_mm")}:new object[]{NativeStart[0],NativeStart[1],0,NativeEnd[0],NativeEnd[1],0},
                "model_to_sketch_transform",NativeSketch.ModelToSketchTransform.ArrayData));
            foreach(var Dimension in Dimensions(Sketch)) {
                if(Dimension.Name=="width_mm") Dimension.Name="seed_width_mm";
                else if(Dimension.Name=="height_mm") Dimension.Name="seed_depth_mm";
                else if(Dimension.Name=="diameter_mm") Dimension.Name="seed_diameter_mm";
            }
            bool Flip=IsFrameFlip((ISketch)Sketch.GetSpecificFeature2(),"XY");
            referenceCalls.Add(Row("method","IFeatureManager.FeatureExtrusion2","arguments",new object[]{true,false,Flip,0,0,Height,0,false,false,false,false,0,0,false,false,false,false,false,true,true,0,0,false}));
            Extrusion(Document,Sketch,"SeedFeature",Flip,Height,false,false);
            var Seed=Features(Document).Single(Feature=>Feature.Name=="SeedFeature");
            FeatureDimension(Seed,"seed_height_mm",Height);
            Rebuild(Document);
            Document.ClearSelection2(true);
            var Before=new HashSet<string>(Features(Document).Select(Feature=>Feature.Name));
            IFeature Target=null;
            if(Recipe=="ref-axis") {
                ReferenceSelect(Document,ReferenceVertex(Document,Width,0,0),false,0);
                ReferenceSelect(Document,ReferenceVertex(Document,Width,0,Height),true,0);
                referenceCalls.Add(Row("method","IModelDoc2.InsertAxis2","arguments",new object[]{true}));
                Check(Document.InsertAxis2(true),"Create two vertex reference axis");
                Target=ReferenceCreated(Document,Before,"RefAxis");
            } else if(Recipe=="ref-point") {
                ReferenceSelect(Document,ReferenceFace(Document,new[]{0.0,0,1}),false,0);
                referenceCalls.Add(Row("method","IFeatureManager.IInsertReferencePoint","arguments",new object[]{4,0,0,1}));
                Target=Document.FeatureManager.IInsertReferencePoint(4,0,0,1);
            } else if(Recipe=="ref-csys") {
                var XEdge=ReferenceEdge(Document,new[]{Width,0,0},new[]{Width,Depth,0});
                var ZEdge=ReferenceEdge(Document,new[]{Width,0,0},new[]{Width,0,Height});
                bool XFlipped=ReferenceNear((double[])((IVertex)XEdge.GetStartVertex()).GetPoint(),new[]{Width,Depth,0});
                bool ZFlipped=ReferenceNear((double[])((IVertex)ZEdge.GetStartVertex()).GetPoint(),new[]{Width,0,Height});
                ReferenceSelect(Document,ReferenceVertex(Document,Width,0,0),false,1);
                ReferenceSelect(Document,XEdge,true,2);
                ReferenceSelect(Document,ZEdge,true,8);
                referenceCalls.Add(Row("method","IFeatureManager.InsertCoordinateSystem","arguments",new object[]{XFlipped,false,ZFlipped},
                    "x_reference",ReferenceEntity(Document,XEdge),"z_reference",ReferenceEntity(Document,ZEdge)));
                Target=Document.FeatureManager.InsertCoordinateSystem(XFlipped,false,ZFlipped);
            } else if(Recipe=="ref-com") {
                referenceCalls.Add(Row("method","IFeatureManager.InsertCenterOfMassReferencePoint","arguments",new object[0]));
                Target=Document.FeatureManager.InsertCenterOfMassReferencePoint();
            } else if(Recipe=="ref-bounding-box") {
                int Status=0;
                Target=Document.FeatureManager.InsertGlobalBoundingBox(1,false,false,out Status) as IFeature;
                referenceCalls.Add(Row("method","IFeatureManager.InsertGlobalBoundingBox","arguments",new object[]{1,false,false},"out_status",Status));
                Check(Status==0,"Create global bounding box status "+Status);
            } else if(Recipe=="ref-mate-reference") {
                referenceCalls.Add(Row("method","IFeatureManager.InsertMateReference2","arguments",new object[]{"RecipeMateReference",ReferenceEntity(Document,ReferenceFace(Document,new[]{0.0,0,1})),2,0,false,null,0,0,false,null,0,0}));
                Target=Document.FeatureManager.InsertMateReference2("RecipeMateReference",(Entity)ReferenceFace(Document,new[]{0.0,0,1}),2,0,false,null,0,0,false,null,0,0);
            } else {
                if(Recipe=="ref-plane-three-points") {
                    ReferenceSelect(Document,ReferenceVertex(Document,0,0,Height),false,0);
                    ReferenceSelect(Document,ReferenceVertex(Document,Width,0,Height),true,1);
                    ReferenceSelect(Document,ReferenceVertex(Document,0,Depth,Height),true,2);
                    Target=ReferencePlane(Document,4,0,4,0,4,0);
                } else if(Recipe=="plane-coincident") {
                    ReferenceSelect(Document,ReferenceFace(Document,new[]{0.0,0,1}),false,0);
                    Target=ReferencePlane(Document,4,0,0,0,0,0);
                } else if(Recipe=="plane-offset") {
                    Check(Document.Extension.SelectByID2("Front Plane","PLANE",0,0,0,false,0,null,0),"Select native Front plane");
                    double Offset=Millimetres(Params,"offset_mm");
                    Target=ReferencePlane(Document,8|(Offset<0?256:0),Math.Abs(Offset),0,0,0,0);
                } else if(Recipe=="plane-mid") {
                    ReferenceSelect(Document,ReferenceFace(Document,new[]{0.0,0,1}),false,0);
                    ReferenceSelect(Document,ReferenceFace(Document,new[]{0.0,0,-1}),true,1);
                    Target=ReferencePlane(Document,128,0,128,0,0,0);
                } else if(Recipe=="plane-angle") {
                    ReferenceSelect(Document,ReferenceFace(Document,new[]{0.0,0,1}),false,0);
                    ReferenceSelect(Document,ReferenceEdge(Document,new[]{0.0,0,Height},new[]{Width,0,Height}),true,1);
                    Target=ReferencePlane(Document,16|256,NumberValue(Params,"angle_deg")*Math.PI/180,4,0,0,0);
                } else if(Recipe=="plane-parallel") {
                    Check(Document.Extension.SelectByID2("Front Plane","PLANE",0,0,0,false,0,null,0),"Select native Front plane");
                    ReferenceSelect(Document,ReferenceVertex(Document,Width,Depth,Height),true,1);
                    Target=ReferencePlane(Document,1,0,4,0,0,0);
                } else if(Recipe=="plane-perpendicular") {
                    var Edge=ReferenceEdge(Document,new[]{0.0,0,0},new[]{Width,0,0});
                    ReferenceSelect(Document,Edge,false,0);
                    // the centre-of-edge point type serves arcs, so a straight edge midpoint is the point half way along the curve
                    int PointType=(int)swRefPointType_e.swRefPointAlongCurve;
                    int AlongCurveType=(int)swRefPointAlongCurveType_e.swRefPointAlongCurvePercentage;
                    const double MidpointPercent=50;
                    referenceCalls.Add(Row("method","IFeatureManager.IInsertReferencePoint","arguments",new object[]{PointType,AlongCurveType,MidpointPercent,1}));
                    var Midpoint=Document.FeatureManager.IInsertReferencePoint(PointType,AlongCurveType,MidpointPercent,1);
                    var PointFeature=Midpoint==null?null:Midpoint.GetSpecificFeature2() as IRefPoint;
                    Check(Midpoint!=null && Midpoint.GetTypeName2()=="RefPoint" && PointFeature!=null
                        && ReferenceNear((double[])PointFeature.GetRefPoint().ArrayData,new[]{Width/2,0,0}),
                        "Edge reference point is not at the live midpoint: "+Json.Serialize(referenceCalls.Last()));
                    Midpoint.Name="ReferenceMidpoint";
                    Document.ClearSelection2(true);
                    ReferenceSelect(Document,Edge,false,0); ReferenceSelect(Document,Midpoint,true,1);
                    Target=ReferencePlane(Document,(int)swRefPlaneReferenceConstraints_e.swRefPlaneReferenceConstraint_Perpendicular,0,
                        (int)swRefPlaneReferenceConstraints_e.swRefPlaneReferenceConstraint_Coincident,0,0,0);
                } else if(Recipe=="plane-tangent" || Recipe=="plane-projected") {
                    var Side=Array(ReferenceBody(Document).GetFaces()).Cast<IFace2>().Single(Face=>((ISurface)Face.GetSurface()).IsCylinder());
                    if(Recipe=="plane-tangent") {
                        double Radius=Millimetres(Params,"seed_radius_mm");
                        Action Select=()=> {
                            ReferenceSelect(Document,Side,false,0);
                            var Manager=NativeCast<ISelectionMgr>(Document.SelectionManager);
                            referenceCalls.Add(Row("method","ISelectionMgr.SetSelectionPoint2","variant","positive X cylinder pick",
                                "arguments",new object[]{1,0,Radius,0,Height/2}));
                            Check(Manager.SetSelectionPoint2(1,0,Radius,0,Height/2)
                                && ReferenceNear((double[])Manager.GetSelectionPoint2(1,0),new[]{Radius,0,Height/2}),
                                "Set tangent face pick: "+Json.Serialize(referenceCalls.Last()));
                            Check(Document.Extension.SelectByID2("Right Plane","PLANE",0,0,0,true,1,null,0),"Select tangent parallel reference");
                        };
                        int Tangent=(int)swRefPlaneReferenceConstraints_e.swRefPlaneReferenceConstraint_Tangent;
                        int Parallel=(int)swRefPlaneReferenceConstraints_e.swRefPlaneReferenceConstraint_Parallel;
                        Target=ReferencePlaneAtX(Document,Select,Tangent,Parallel,Radius);
                    } else {
                        Document.SketchManager.Insert3DSketch(true);
                        var Active=(ISketch)Document.SketchManager.ActiveSketch;
                        var Point=Document.SketchManager.CreatePoint(Millimetres(Params,"seed_radius_mm")*3,0,Height/2);
                        Check(Point!=null,"Create projection source point");
                        ReferenceSelect(Document,Point,false,0); Document.SketchAddConstraints("sgFIXED");
                        Document.ClearSelection2(true); Document.SketchManager.Insert3DSketch(true);
                        ((IFeature)Active).Name="ProjectionPoint";
                        ReferenceSelect(Document,Point,false,0); ReferenceSelect(Document,Side,true,1);
                        // the coincident bit would pin the plane through the source point and override the projection
                        Target=ReferencePlane(Document,64|1024,0,32,0,0,0);
                    }
                } else if(Recipe=="plane-view") {
                    Document.ShowNamedView2("*Front",1);
                    ReferenceSelect(Document,ReferenceVertex(Document,Width,Depth,Height),false,0);
                    Target=ReferencePlane(Document,4096|4,0,0,0,0,0);
                } else throw new InvalidOperationException("Unbound reference recipe "+Recipe);
                if(Recipe=="plane-perpendicular") VerifyReferencePlaneLocation(Target,Width/2);
                if(Recipe=="plane-tangent") VerifyReferencePlaneLocation(Target,Millimetres(Params,"seed_radius_mm"));
            }
            Check(Target!=null,"Reference API returned no feature for "+Recipe);
            Target.Name="RecipeFeature";
            if(Recipe=="plane-offset") FeatureDimension(Target,"offset_mm",Math.Abs(Millimetres(Params,"offset_mm")));
            if(Recipe=="plane-angle") FeatureDimension(Target,"angle_deg",NumberValue(Params,"angle_deg")*Math.PI/180);
            Document.ClearSelection2(true); Rebuild(Document);
            return Document;
        } catch(Exception failure) { CloseAfterFailure(Document,failure); throw; }
    }
}
